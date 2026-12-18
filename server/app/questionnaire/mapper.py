"""Maps natural-language metrics & Dynamic Questionnaire answers into a BusinessDigitalTwin."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple

from app.engine.assumptions import build_assumptions_ledger
from app.engine.benchmark_sql import (
    benchmark_service,
    default_gst_rate_india,
    repeat_order_share_from_frequency,
)
from app.engine.unit_economics import resolve_ex_gst_unit_price
from app.models.schemas import (
    BusinessDigitalTwin,
    BusinessMode,
    CurrencyCode,
    LandedUnitCostBreakdown,
    ParameterValue,
    ProvenanceSource,
    StartupCosts,
    WorkingCapitalConfig,
)


def _safe_float(val: Any, default: float) -> float:
    """Safely coerces messy strings like '25,000' or '₹1,500' to float without raising."""
    if val is None or isinstance(val, bool):
        return default
    if isinstance(val, (int, float)):
        return float(val)
    if isinstance(val, str):
        cleaned = re.sub(r"[^\d.\-]", "", val.replace(",", ""))
        if cleaned:
            try:
                return float(cleaned)
            except ValueError:
                return default
    return default


# How this market writes amounts. "2 lakh" read as 2 is not a near miss - it is a
# figure five orders of magnitude out, recorded silently and wearing the
# founder's own provenance, on a number nothing downstream will question.
#
# Shared with tracker.py, which binds a typed reply to the question on screen.
# Same blind spot, different route in, so one table serves both.
#
# Bare "m" is deliberately absent: too easily metres, or a stray initial.
SCALE_WORDS: Dict[str, float] = {
    "k": 1_000.0,
    "thousand": 1_000.0,
    "thousands": 1_000.0,
    "lakh": 100_000.0,
    "lakhs": 100_000.0,
    "lac": 100_000.0,
    "lacs": 100_000.0,
    "crore": 10_000_000.0,
    "crores": 10_000_000.0,
    "cr": 10_000_000.0,
    "million": 1_000_000.0,
    "mn": 1_000_000.0,
}

# The word boundary is what keeps "25 kg" at 25 and "25 crates" off thirty million.
SCALE_AFTER_NUMBER = re.compile(
    r"\s*(" + "|".join(sorted(SCALE_WORDS, key=len, reverse=True)) + r")\b"
)

# Drop-in for a pattern that has to keep matching when a scale word sits between
# the number and the word identifying it - "25k visitors", "2 lakh orders a day".
# Non-capturing, so group(1) stays the number and _amount still finds the scale.
_SCALE_OPT = r"(?:\s*(?:" + "|".join(sorted(SCALE_WORDS, key=len, reverse=True)) + r")\b)?"


def _amount(text: str, match: "re.Match", group: int = 1) -> float:
    """The captured number, times whatever scale word is written right after it."""
    value = float(match.group(group).replace(",", ""))
    scale = SCALE_AFTER_NUMBER.match(text[match.end(group) : match.end(group) + 12])
    if scale:
        value *= SCALE_WORDS[scale.group(1)]
    return value


def parse_free_text_metrics(text: str) -> Dict[str, Any]:
    """Deterministic NLP/regex extractor for concrete numbers and domain cues in user messages."""
    t = (text or "").lower()
    extracted: Dict[str, Any] = {}

    # Currency & geography hints
    if any(k in t for k in ["₹", "inr", "rs.", "rs ", "rupee", "india", "lakh", "crore", "blinkit", "zepto", "flipkart", "ondc", "cod"]):
        extracted["currency"] = CurrencyCode.INR
        extracted["geography"] = "Pan-India"
    elif "$" in t or "usd" in t or "us " in t:
        extracted["currency"] = CurrencyCode.USD

    # Category hints
    if any(k in t for k in ["activewear", "legging", "apparel", "fashion", "clothing", "shirt", "shoe", "footwear"]):
        extracted["category"] = "Apparel"
    elif any(k in t for k in ["beauty", "skincare", "serum", "cosmetic", "hair"]):
        extracted["category"] = "Beauty"
    elif any(k in t for k in ["coffee", "snack", "food", "pet treat", "treats", "grocery", "tea", "beverage"]):
        extracted["category"] = "Food"
    elif any(k in t for k in ["gadget", "electronic", "tech", "earbud", "watch"]):
        extracted["category"] = "Electronics"
    elif any(
        k in t
        for k in [
            "furniture", "ergonomic", "decor", "home",
            # Kept in step with BenchmarkService._normalize_category. These were
            # missing from both, so kitchen goods fell through to whatever had been
            # guessed earlier.
            "kitchen", "storage", "container", "organiser", "organizer",
            "utensil", "cookware", "crockery", "tableware", "cleaning",
        ]
    ):
        extracted["category"] = "Home"

    # Stage / Mode hints
    # "already sell" rather than "already selling": the plainest way a founder says this
    # is "I already sell X", which the longer phrase missed, so the app asked them what
    # stage they were at immediately after being told. The shorter form still covers
    # "already selling" and "already sells". "i sell " catches the barest version.
    live_signals = ["we do ", "currently doing", "last 30 days", "shopify store", "our store", "already sell", "i sell ", "we sell ", "monthly sales", "orders/day", "orders a day", "existing business", "running a ", "i run a ", "my store", "grow my profits"]
    idea_signals = ["want to launch", "planning to launch", "thinking of starting", "new idea", "just an idea", "planning a ", "going to start", "want to start", "launching "]
    if any(k in t for k in live_signals):
        extracted["mode_hint"] = BusinessMode.RUNNING_BUSINESS
        extracted["stage_hint"] = "already_selling"
    elif any(k in t for k in idea_signals):
        extracted["mode_hint"] = BusinessMode.NEW_IDEA
        extracted["stage_hint"] = "just_idea"

    # Channel hints
    if any(k in t for k in ["tiktok", "instagram", "whatsapp", "social media", "reels", "facebook shop"]):
        extracted["channel_hint"] = "social_media"
    elif any(k in t for k in ["amazon", "flipkart", "myntra", "nykaa", "meesho", "marketplace"]):
        extracted["channel_hint"] = "existing_platforms"
    elif any(k in t for k in ["omnichannel", "multiple channels"]):
        extracted["channel_hint"] = "omnichannel"
    elif any(k in t for k in ["own website", "shopify", "my website", "d2c site", "d2c website"]):
        extracted["channel_hint"] = "own_website"

    # Business type hints
    if "marketplace" in t and "amazon" not in t and "flipkart" not in t:
        extracted["business_type_hint"] = "marketplace"
    elif any(k in t for k in ["subscription", "monthly box", "auto-replenish"]):
        extracted["business_type_hint"] = "subscription"
    elif any(k in t for k in ["digital product", "ebook", "course", "template", "download"]):
        extracted["business_type_hint"] = "digital_products"
    elif any(k in t for k in ["service platform", "online service", "consulting", "agency"]):
        extracted["business_type_hint"] = "online_services"
    elif any(k in t for k in ["d2c", "brand", "selling", "leggings", "skincare", "treats", "products"]):
        extracted["business_type_hint"] = "direct_selling"

    # Visitors
    vis_m = re.search(r"(\d[\d,]*\.?\d*)" + _SCALE_OPT + r"\s*(?:monthly\s*)?(?:store\s*)?visitors", t)
    if vis_m:
        extracted["monthly_visitors"] = _amount(t, vis_m)

    # Packing limit / orders per day
    pack_m = re.search(r"(\d[\d,]*)" + _SCALE_OPT + r"\s*(?:orders|boxes|units)\s*(?:/|per|a)\s*day", t)
    if pack_m:
        extracted["daily_packing_limit"] = _amount(t, pack_m)

    # AOV
    aov_m = re.search(r"(?:aov|order\s*(?:size|value)|price(?:\s*point)?(?:\s*is)?)\s*(?:of\s*|at\s*)?[$₹]?\s*(\d[\d,]*\.?\d*)", t)
    if not aov_m:
        aov_m = re.search(r"(\d[\d,]*\.?\d*)" + _SCALE_OPT + r"\s*[$₹]?\s*aov", t)
    if not aov_m:
        aov_m = re.search(r"[$₹]\s*(\d[\d,]*\.?\d*)" + _SCALE_OPT + r"\s*(?:legging|product|order|aov|set|unit|pack|serum|item|kit|box|bundle|natural)", t)
    if aov_m:
        extracted["average_order_value"] = _amount(t, aov_m)

    # CAC
    cac_m = re.search(r"(?:cac|ad\s*cost(?:\s*per\s*customer)?)\s*(?:of\s*)?[$₹]?\s*(\d[\d,]*\.?\d*)", t)
    if not cac_m:
        cac_m = re.search(r"[$₹]\s*(\d[\d,]*\.?\d*)" + _SCALE_OPT + r"\s*(?:test\s*ads?|cac|per\s*customer)", t)
    if cac_m:
        extracted["customer_acquisition_cost"] = _amount(t, cac_m)

    # Return rate
    ret_m = re.search(r"(\d+\.?\d*)\s*%\s*(?:return|returns|rto)", t)
    if ret_m:
        extracted["return_rate"] = float(ret_m.group(1)) / 100.0

    # Starting cash
    cash_m = re.search(r"(?:starting\s*(?:with|cash)|capital|budget)\s*(?:of\s*)?[$₹]?\s*(\d[\d,]*\.?\d*)", t)
    if cash_m:
        extracted["starting_cash"] = _amount(t, cash_m)

    return extracted


def infer_answers_from_text(text: str, extracted: Dict[str, Any], catalog: Dict[str, Any]) -> Dict[str, Any]:
    """Actively maps natural-language cues and extracted numbers into catalog question answers so answered questions are skipped."""
    t = (text or "").lower()
    inferred: Dict[str, Any] = {}
    if not t.strip():
        return inferred

    if "s1_stage" in catalog and "stage_hint" in extracted:
        inferred["s1_stage"] = extracted["stage_hint"]

    if "s1_category" in catalog and "category" in extracted:
        inferred["s1_category"] = [extracted["category"]]

    if "s1_geography" in catalog and ("geography" in extracted or "currency" in extracted):
        if extracted.get("currency") == CurrencyCode.INR or extracted.get("geography") == "Pan-India":
            inferred["s1_geography"] = "pan_india"
        elif extracted.get("currency") == CurrencyCode.USD:
            inferred["s1_geography"] = "global"

    if "s1_channel" in catalog and "channel_hint" in extracted:
        inferred["s1_channel"] = extracted["channel_hint"]

    if "s1_business_type" in catalog and "business_type_hint" in extracted:
        inferred["s1_business_type"] = extracted["business_type_hint"]

    # Map explicit AOV to Stage 5 AOV range bucket so we don't re-ask AOV
    if "average_order_value" in extracted:
        aov = float(extracted["average_order_value"])
        curr = extracted.get("currency", CurrencyCode.INR)
        if curr == CurrencyCode.INR and "s5_aov_range_inr" in catalog:
            if aov < 500:
                inferred["s5_aov_range_inr"] = "under_500"
            elif aov <= 1000:
                inferred["s5_aov_range_inr"] = "500_1000"
            elif aov <= 2500:
                inferred["s5_aov_range_inr"] = "1000_2500"
            elif aov <= 5000:
                inferred["s5_aov_range_inr"] = "2500_5000"
            else:
                inferred["s5_aov_range_inr"] = "above_5000"
        elif curr != CurrencyCode.INR and "s5_aov_range_usd" in catalog:
            if aov < 30:
                inferred["s5_aov_range_usd"] = "under_30"
            elif aov <= 60:
                inferred["s5_aov_range_usd"] = "30_60"
            elif aov <= 100:
                inferred["s5_aov_range_usd"] = "60_100"
            elif aov <= 200:
                inferred["s5_aov_range_usd"] = "100_200"
            else:
                inferred["s5_aov_range_usd"] = "above_200"

    # Map explicit gross margin % if stated (e.g., "60% margin")
    margin_m = re.search(r"(\d+\.?\d*)\s*%\s*(?:gross\s*)?margin", t)
    if margin_m and "s5_margin_range" in catalog:
        m = float(margin_m.group(1))
        if m < 20:
            inferred["s5_margin_range"] = "under_20"
        elif m < 35:
            inferred["s5_margin_range"] = "20_35"
        elif m < 55:
            inferred["s5_margin_range"] = "35_55"
        elif m <= 75:
            inferred["s5_margin_range"] = "55_75"
        else:
            inferred["s5_margin_range"] = "above_75"

    # Evidence hints
    if "s2_evidence" in catalog:
        if any(k in t for k in ["pre-order", "preorder", "pre order"]):
            inferred["s2_evidence"] = "pre_orders"
        elif any(k in t for k in ["no evidence", "haven't validated", "not validated yet"]):
            inferred["s2_evidence"] = "no_evidence"
        elif any(k in t for k in ["spoke to customers", "customer interview", "survey"]):
            inferred["s2_evidence"] = "customer_discussions"

    return inferred


def build_twin_from_state(
    answers: Dict[str, Any],
    extracted_text: Dict[str, Any],
    base_twin: BusinessDigitalTwin | None = None,
    mode_override: BusinessMode | None = None,
) -> Tuple[BusinessDigitalTwin, List[str]]:
    """Constructs or updates a BusinessDigitalTwin using questionnaire answers, extracted text, and DuckDB benchmarks."""
    # Determine mode
    stage_ans = answers.get("s1_stage")
    if mode_override is not None:
        mode = mode_override
    elif stage_ans in ("already_selling", "existing_expanding"):
        mode = BusinessMode.RUNNING_BUSINESS
    elif extracted_text.get("mode_hint") == BusinessMode.RUNNING_BUSINESS and not stage_ans:
        mode = BusinessMode.RUNNING_BUSINESS
    elif base_twin is not None:
        mode = base_twin.mode
    else:
        mode = BusinessMode.NEW_IDEA

    # Determine geography & currency
    geo_ans = answers.get("s1_geography")
    if geo_ans in ("local_india", "multi_city_india", "pan_india"):
        currency = CurrencyCode.INR
        geography = "India"
    elif geo_ans in ("international", "global"):
        currency = CurrencyCode.USD
        geography = "Global"
    elif "currency" in extracted_text:
        raw_c = extracted_text["currency"]
        currency = raw_c if isinstance(raw_c, CurrencyCode) else CurrencyCode(str(raw_c))
        geography = str(extracted_text.get("geography", "India" if currency == CurrencyCode.INR else "Global"))
    elif base_twin is not None:
        currency = base_twin.currency
        geography = base_twin.geography
    else:
        # Nothing in the answers points either way, so this is the house
        # default rather than a deduction: VentureSim's founders are in India.
        currency = CurrencyCode.INR
        geography = "India"

    # Determine category safely
    category_is_assumed = False
    cat_ans = answers.get("s1_category")
    raw_ext_cat = extracted_text.get("category")
    if isinstance(raw_ext_cat, list) and raw_ext_cat:
        raw_ext_cat = raw_ext_cat[0]
    if isinstance(cat_ans, list) and cat_ans and cat_ans[0] != "Other":
        category = str(cat_ans[0])
    elif isinstance(cat_ans, str) and cat_ans != "Other":
        category = cat_ans
    elif raw_ext_cat:
        category = str(raw_ext_cat)
    elif base_twin is not None:
        category = base_twin.category
    else:
        # "General" is the catch-all the benchmark table is built around. Defaulting to a
        # named category instead silently handed every unclassified product that
        # category's economics - a ₹600 kitchen item was forecast at Apparel's ₹1,450 AOV
        # because nothing had said otherwise. An unknown category must look unknown.
        category = "General"
        category_is_assumed = True

    bench = benchmark_service.get_benchmarks(category, currency.value)

    # A founder's own figures are denominated in the currency they were entered
    # in. When the currency changes mid-conversation (answering "Pan-India"
    # switches USD -> INR), carrying them over untouched would relabel $110 as
    # ₹110 while the benchmark column moves to ₹1,850 — the comparison the whole
    # product rests on then reads ~17x out.
    #
    # Values are rescaled by the ratio between the two currencies' benchmarks
    # for that same parameter, not by an FX rate: the INR figures are
    # purchasing-power presets rather than conversions (see _scale_for_inr), so
    # the benchmark ratio is what keeps a founder in the same position relative
    # to their market ("my AOV is 1.3x the category average") across the switch.
    MONETARY_PARAMS = {"customer_acquisition_cost", "average_order_value", "fixed_monthly_bills"}
    currency_changed = base_twin is not None and base_twin.currency != currency
    prev_bench = (
        benchmark_service.get_benchmarks(base_twin.category, base_twin.currency.value)
        if currency_changed
        else None
    )

    def _rescale(value: float, key: str) -> float:
        before = float(prev_bench[key]) if prev_bench else 0.0
        if before <= 0:
            return value
        return round(value * (float(bench[key]) / before), 2)

    def _param(key: str, default_val: float, note: str = "2024-2025 Market Benchmark", max_cap: float | None = None) -> ParameterValue:
        if key in extracted_text:
            v = _safe_float(extracted_text[key], float(default_val))
            if key == "return_rate" and v > 1.0:
                v = v / 100.0
            if max_cap is not None:
                v = min(max_cap, max(0.0, v))
            elif v <= 0 and key in ("monthly_visitors", "daily_packing_limit", "average_order_value"):
                v = float(default_val)
            return ParameterValue(
                nominal=v,
                min_val=round(v * 0.75, 2),
                max_val=round(v * 1.25, 2),
                provenance=ProvenanceSource.ACTUAL_30D if mode == BusinessMode.RUNNING_BUSINESS else ProvenanceSource.FOUNDER_ESTIMATE,
                source_note="Extracted from your description",
                is_unknown=False,
            )
        if base_twin is not None:
            existing: ParameterValue = getattr(base_twin, key)
            if existing.provenance in (ProvenanceSource.FOUNDER_ESTIMATE, ProvenanceSource.ACTUAL_30D, ProvenanceSource.IMPORTED_CSV):
                if currency_changed and key in MONETARY_PARAMS:
                    return existing.model_copy(
                        update={
                            "nominal": _rescale(existing.nominal, key),
                            "min_val": _rescale(existing.min_val, key),
                            "max_val": _rescale(existing.max_val, key),
                        }
                    )
                return existing
        # Nothing was said about this one, so the value IS the category average and
        # must say so. It used to be stamped ACTUAL_30D for a running business, which
        # told a founder their last 30 days measured a number we had invented: a Home
        # seller who stated a 600 price saw "a typical order is worth 1,850 - your last
        # 30 days". That also hid it from assumed_fields and from the confirm screen,
        # whose whole job is to separate their figures from ours.
        return ParameterValue(
            nominal=float(default_val),
            min_val=round(float(default_val) * 0.7, 2),
            max_val=round(float(default_val) * 1.3, 2),
            provenance=ProvenanceSource.BENCHMARK_AVG,
            source_note=note,
            is_unknown=False,
        )

    visitors = _param("monthly_visitors", bench["monthly_visitors"], bench["sample_size"])
    cvr = _param("site_conversion_rate", bench["site_conversion_rate"], bench["sample_size"], max_cap=0.5)
    cac = _param("customer_acquisition_cost", bench["customer_acquisition_cost"], bench["sample_size"])
    packing = _param("daily_packing_limit", bench["daily_packing_limit"], bench["sample_size"])

    # Competition is bid up in the same ad auction the founder is buying from, so a
    # saturated market costs more per customer than an empty one. The category
    # benchmark is an average across all of them, which makes "competitive but
    # fragmented" the baseline and everything else a step off it. This only moves a
    # benchmark - a founder who told us their real ad spend has a real cost per
    # customer, and the block further down overwrites this with it.
    crowding_cac_multiplier = {
        "saturated": 1.35,
        "few_dominant": 1.15,
        "fragmented": 1.00,
        "emerging": 0.80,
    }
    crowding = answers.get("s4_market_crowding")
    crowd_mult = crowding_cac_multiplier.get(crowding)
    # Apply market crowding only when CAC is still the unadjusted category benchmark;
    # founder-supplied free-text CAC, manual edits, or actual ad spend must not be scaled.
    if crowd_mult and crowd_mult != 1.0 and cac.provenance == ProvenanceSource.BENCHMARK_AVG:
        cac = ParameterValue(
            nominal=cac.nominal * crowd_mult,
            min_val=cac.min_val * crowd_mult,
            max_val=cac.max_val * crowd_mult,
            provenance=cac.provenance,
            source_note=(
                f"{cac.source_note}, raised for a crowded market"
                if crowd_mult > 1
                else f"{cac.source_note}, eased for a market with little competition"
            ),
            is_unknown=cac.is_unknown,
        )
    aov = _param("average_order_value", bench["average_order_value"], bench["sample_size"])
    cogs = _param("cogs_percentage", bench["cogs_percentage"], bench["sample_size"], max_cap=0.95)
    ret_rate = _param("return_rate", bench["return_rate"], bench["sample_size"], max_cap=0.9)
    bills = _param("fixed_monthly_bills", bench["fixed_monthly_bills"], bench["sample_size"])

    # What a founder can physically pack is the one capacity figure they always know,
    # and it was coming from a category average. It gates every order the model ships.
    packing_map = {"under_10": 6.0, "10_25": 17.0, "25_50": 37.0, "50_100": 75.0, "above_100": 150.0}
    stated_packing = packing_map.get(answers.get("s5_packing_capacity"))
    if stated_packing:
        packing = ParameterValue(
            nominal=stated_packing,
            min_val=stated_packing * 0.8,
            max_val=stated_packing * 1.2,
            provenance=ProvenanceSource.FOUNDER_ESTIMATE,
            source_note="What you said you can pack in a day",
            is_unknown=False,
        )

    # Asked of everyone now, launch plans included. Until they were, a plan was
    # handed the category's return rate and 48,000 of bills and shown both as its
    # own - 14% is ruinous for anything made to order, and the bills decide
    # whether month 1 reads as a profit. Both still fall back to a benchmark when
    # the founder says "not sure", so both have to say so on the screen.
    returns_map = {"under_5": 0.03, "5_10": 0.075, "10_20": 0.15, "20_35": 0.275, "above_35": 0.45}
    stated_returns = returns_map.get(answers.get("s2_actual_returns"))
    return_rate_is_assumed = stated_returns is None
    if stated_returns:
        ret_rate = ParameterValue(
            nominal=stated_returns,
            min_val=stated_returns * 0.8,
            max_val=stated_returns * 1.25,
            provenance=ProvenanceSource.ACTUAL_30D,
            source_note="What you told us comes back",
            is_unknown=False,
        )

    # What the founder pays themselves belongs in fixed bills like any other wage.
    # Folding it in keeps one bills term in the engine and one number to edit on
    # the confirm screen; the bills question is worded to exclude it, so the two
    # cannot be counted twice. 0 is a real answer and is kept as one - a business
    # run from home otherwise books the founder's labour at nothing and reports
    # the result as profit.
    founder_pay = max(0.0, _safe_float(answers.get("s6_founder_pay"), 0.0))
    stated_bills = _safe_float(answers.get("s6_monthly_bills"), 0.0)
    bills_are_assumed = stated_bills <= 0
    if stated_bills > 0 or founder_pay > 0:
        total_bills = max(0.0, stated_bills) + founder_pay
        if stated_bills <= 0:
            # Only the wage was given, so the rest of the bills stay a benchmark
            # and the total is still partly ours. Say so.
            total_bills = bills.nominal + founder_pay
            note = "A category average for your bills, plus what you pay yourself"
        elif founder_pay > 0:
            note = "Your own monthly bills, including what you pay yourself"
        else:
            note = "Your own monthly bills, with nothing in them for your own time"
        bills = ParameterValue(
            nominal=total_bills,
            min_val=total_bills * 0.9,
            max_val=total_bills * 1.15,
            provenance=ProvenanceSource.ACTUAL_30D,
            source_note=note,
            is_unknown=False,
        )

    # Orders are what a seller counts; visitors are not. Hold the benchmark
    # conversion rate and back out the traffic that produces the orders they
    # actually get, so the whole P&L is built on their number rather than ours.
    stated_orders = _safe_float(answers.get("s2_actual_orders"), 0.0)
    if stated_orders > 0 and cvr.nominal > 0:
        implied_visitors = stated_orders / cvr.nominal
        visitors = ParameterValue(
            nominal=implied_visitors,
            min_val=implied_visitors * 0.85,
            max_val=implied_visitors * 1.15,
            provenance=ProvenanceSource.ACTUAL_30D,
            source_note=f"Worked back from the {stated_orders:,.0f} orders a month you get",
            is_unknown=False,
        )

    # An exact figure beats a band. A founder who types 600 means 600, not the ₹750
    # midpoint of the ₹500-₹1,000 pill.
    exact_aov = _safe_float(answers.get("s5_exact_aov"), 0.0)
    if exact_aov > 0:
        aov = ParameterValue(
            nominal=exact_aov,
            min_val=round(exact_aov * 0.9, 2),
            max_val=round(exact_aov * 1.1, 2),
            provenance=ProvenanceSource.FOUNDER_ESTIMATE,
            source_note="The price you entered",
        )

    # Apply Stage 5 AOV range if chosen.
    #
    # A band must never overwrite a price the founder actually stated. This guard used
    # to look only at the current turn's message, so a founder who said "my price is
    # 600 rupees" kept their 600 for exactly one turn: the next click, with nothing
    # typed, found no 600 in extracted_text and put the 500-1000 band's 750 back over
    # it. Their figure is already on the twin by then, so that is what has to be asked.
    STATED_PRICE_NOTES = {"The price you entered", "Extracted from your description"}
    aov_already_stated = aov.source_note in STATED_PRICE_NOTES

    aov_range = answers.get("s5_aov_range_inr") or answers.get("s5_aov_range_usd")
    if (
        aov_range
        and exact_aov <= 0
        and "average_order_value" not in extracted_text
        and not aov_already_stated
    ):
        aov_map = {
            "under_500": 400.0, "500_1000": 750.0, "1000_2500": 1650.0, "2500_5000": 3500.0, "above_5000": 6500.0,
            "under_30": 24.0, "30_60": 45.0, "60_100": 80.0, "100_200": 140.0, "above_200": 240.0,
        }
        if aov_range == "not_sure":
            aov.is_unknown = True
            aov.provenance = ProvenanceSource.UNKNOWN
            aov.source_note = "Not sure yet — anchored to 2024-25 industry avg"
        elif aov_range in aov_map:
            v = aov_map[aov_range]
            aov = ParameterValue(nominal=v, min_val=v * 0.75, max_val=v * 1.25, provenance=ProvenanceSource.FOUNDER_ESTIMATE, source_note="Selected AOV range")

    # Apply Stage 5 Margin range -> COGS %
    margin_range = answers.get("s5_margin_range")
    if margin_range:
        margin_to_cogs = {"under_20": 0.85, "20_35": 0.72, "35_55": 0.55, "55_75": 0.35, "above_75": 0.20}
        if margin_range == "not_sure":
            cogs.is_unknown = True
            cogs.provenance = ProvenanceSource.UNKNOWN
            cogs.source_note = "Not sure yet — anchored to 2024-25 industry avg"
        elif margin_range in margin_to_cogs:
            c = margin_to_cogs[margin_range]
            cogs = ParameterValue(nominal=c, min_val=max(0.05, c - 0.1), max_val=min(0.95, c + 0.1), provenance=ProvenanceSource.FOUNDER_ESTIMATE, source_note="Derived from selected gross margin")

    business_type = str(
        answers.get("s1_business_type")
        or extracted_text.get("business_type_hint")
        or (base_twin.business_type if base_twin else "Direct online selling of products")
    )
    is_physical = not (
        business_type in ("digital_products", "online_services") or category == "Digital"
    )
    fulfillment_model = str(
        answers.get("s1_fu_marketplace")
        or answers.get("s1_fu_direct")
        or answers.get("s1_fu_subscription")
        or (base_twin.fulfillment_model if base_twin else "default")
    )

    # An unanswered channel used to default to "own_website", which carries a 0%
    # marketplace commission. A founder selling on Amazon was never charged the 25% take
    # rate unless they happened to answer this question - on a ₹600 item that is ₹150 an
    # order missing from the forecast.
    channel_ans = answers.get("s1_channel")
    channel_is_assumed = channel_ans is None
    channel = channel_ans or (base_twin.primary_channel if base_twin else "own_website")
    mkt_fee = 0.25 if channel == "existing_platforms" else (0.08 if channel == "omnichannel" else 0.0)

    fwd_ship = 0.0 if not is_physical else float(bench["forward_shipping_cost"])
    rev_ship = 0.0 if not is_physical else float(bench["reverse_shipping_cost"])
    if is_physical:
        # A marketplace whose sellers ship directly arranges no delivery itself. Charging
        # the operator full forward shipping put a cost from somebody else's balance
        # sheet into its P&L - this was the one option on that card nothing acted on.
        if fulfillment_model == "seller_ships":
            fwd_ship = 0.0
        elif fulfillment_model == "platform_ships":
            fwd_ship = round(fwd_ship * 0.85, 2)
        elif fulfillment_model == "hybrid_warehouse":
            fwd_ship = round(fwd_ship * 0.80, 2)
            if bills.provenance == ProvenanceSource.BENCHMARK_AVG:
                bills = bills.model_copy(
                    update={
                        "nominal": round(bills.nominal * 1.15, 2),
                        "min_val": round(bills.min_val * 1.15, 2),
                        "max_val": round(bills.max_val * 1.15, 2),
                        "source_note": f"{bills.source_note} + hybrid warehouse fulfillment",
                    }
                )

    cod_share_map = {
        "mostly_prepaid": 0.15,
        "half_half": 0.45,
        "mostly_cod": 0.75,
        "all_cod": 0.95,
    }
    cod_ans = answers.get("s1_cod_share")
    if not is_physical:
        cod_ratio = 0.0
        cod_ratio_is_assumed = False
        cod_rto_rate = 0.0
        cod_fee = 0.0
    else:
        cod_default = 0.40 if geography == "India" else 0.0
        cod_ratio = cod_share_map.get(cod_ans, cod_default)
        cod_ratio_is_assumed = cod_ans not in cod_share_map and geography == "India"
        cod_rto_rate = 0.28 if geography == "India" else 0.15
        cod_fee = 35.0 if geography == "India" else 0.0

    # Acquisition cost is only paid on customers who arrived through an ad. A seller
    # living off marketplace search pays none of it, which the engine had no way to say:
    # every order carried full CAC whatever the founder answered.
    paid_share_map = {
        "no_ads": 0.0,
        "mostly_organic": 0.25,
        "half_half": 0.50,
        "mostly_paid": 0.75,
        "all_paid": 1.0,
    }
    paid_share_ans = answers.get("s6_paid_traffic_share")
    paid_traffic_share_is_assumed = paid_share_ans not in paid_share_map
    paid_traffic_share = paid_share_map.get(paid_share_ans, 1.0)

    # How many customers exist to be won. A single month's P&L has nothing to say
    # about this, so it does not touch the forecast - it is what lets the app notice
    # that the month it just modelled would consume the entire market inside a year.
    market_size_map = {
        "niche_10k": 5_000.0,
        "small_100k": 55_000.0,
        "medium_1m": 550_000.0,
        "large_10m": 5_500_000.0,
        "very_large": 20_000_000.0,
    }
    market_size = market_size_map.get(answers.get("s2_market_size"))

    risk_flags: List[str] = []
    if crowding == "saturated":
        risk_flags.append("SATURATED_MARKET")
    if answers.get("s2_evidence") in ("no_evidence", "personal_exp") or answers.get("s3_customer_understanding") == "no_interaction":
        risk_flags.append("UNVALIDATED_DEMAND")
    if answers.get("s4_differentiation") == "lower_price":
        risk_flags.append("PRICE_ONLY_MOAT")
    if geography == "India" and category in ("Food", "Beauty") and aov.nominal < 800:
        risk_flags.append("QCOMMERCE_SLA_THREAT")
    if channel == "existing_platforms":
        risk_flags.append("MARKETPLACE_TAKE_RATE")

    # How often a customer comes back & actual monthly marketing spend are evaluated
    # BEFORE startup_costs so launch_marketing_test reflects the true CAC and paid share.
    stated_frequency = answers.get("s3_frequency")
    frequency_share = (
        repeat_order_share_from_frequency(
            str(stated_frequency), float(bench.get("repeat_purchase_rate", 0.0))
        )
        if isinstance(stated_frequency, str)
        else None
    )
    # A launch plan used to be forced to 0 here, on the reasoning that a plan on
    # paper has nobody to re-sell to. True of its first month - and the 12-month
    # projection still holds month 1 at zero for exactly that reason - but this
    # field feeds the single steady-state month, which runs at the FULL order
    # rate the founder described, i.e. month 4 and beyond. Forcing it to zero
    # put month 1's behaviour on month 4's volume, so the cash-leak card told a
    # founder who had said customers return that "all 324 orders are first
    # orders, because nobody comes back" while the table beside it showed 64 of
    # those same 324 as repeat buyers. It also handed the market-average column
    # repeat buyers the founder's own column was denied.
    if frequency_share is not None:
        repeat_share = frequency_share
        repeat_share_is_assumed = False
    elif fulfillment_model in ("monthly", "quarterly", "annual"):
        sub_share = repeat_order_share_from_frequency(
            fulfillment_model, float(bench.get("repeat_purchase_rate", 0.0))
        )
        if sub_share is not None:
            repeat_share = sub_share
            repeat_share_is_assumed = False
        else:
            repeat_share = float(bench.get("repeat_order_share", 0.0))
            repeat_share_is_assumed = repeat_share > 0.0
    else:
        repeat_share = float(bench.get("repeat_order_share", 0.0))
        repeat_share_is_assumed = repeat_share > 0.0

    stated_ad_spend = _safe_float(answers.get("s2_actual_marketing"), -1.0)
    if stated_ad_spend >= 0:
        monthly_orders_for_cac = (
            stated_orders if stated_orders > 0 else visitors.nominal * cvr.nominal
        )
        paid_new_customers = (
            monthly_orders_for_cac * (1.0 - min(0.95, max(0.0, repeat_share))) * paid_traffic_share
        )
        if paid_new_customers >= 1.0:
            derived_cac = stated_ad_spend / paid_new_customers
            cac = ParameterValue(
                nominal=derived_cac,
                min_val=derived_cac * 0.8,
                max_val=derived_cac * 1.25,
                provenance=ProvenanceSource.ACTUAL_30D,
                source_note=(
                    f"Your {stated_ad_spend:,.0f} a month of ads, across the "
                    f"{paid_new_customers:,.0f} new customers it wins"
                ),
                is_unknown=False,
            )

    # Discounts, GST, and Landed Unit Cost
    discount_map = {"no_discount": 0.0, "disc_5": 0.05, "disc_10": 0.10, "disc_20": 0.20}
    disc_ans = answers.get("s5_discount_rate")
    if disc_ans in discount_map:
        discount_rate_pct = discount_map[disc_ans]
    elif base_twin is not None:
        discount_rate_pct = base_twin.discount_rate_pct
    else:
        discount_rate_pct = 0.0

    gst_map = {"gst_0": 0.0, "gst_5": 0.05, "gst_12": 0.12, "gst_18": 0.18}
    # Nobody is asked which slab applies - the category and the price decide it.
    # Whether we worked it out or the founder set it has to be recorded, or the
    # confirm screen shows a tax rate with nothing to say where it came from, and
    # a figure that drives every line below it looks like something they chose.
    gst_ans = answers.get("s5_gst_rate")
    if gst_ans in gst_map:
        gst_rate_pct = gst_map[gst_ans]
        gst_is_assumed = False
    elif (
        base_twin is not None
        and not currency_changed
        and gst_ans != "not_sure"
        # Only a slab the founder settled on is carried forward. One we worked out
        # has to be worked out again, because what it was worked out *from* can
        # change underneath it: a category guessed as Apparel at a 1,750 order
        # gives 12%, and correcting it to home decor has to give 18%. Carrying the
        # old figure left the confirm screen saying "we worked this out" beside a
        # rate that no longer followed from anything on the page.
        and "gst_rate_pct" not in (base_twin.assumed_fields or [])
    ):
        gst_rate_pct = base_twin.gst_rate_pct
        gst_is_assumed = False
    elif geography == "India":
        gst_rate_pct = default_gst_rate_india(category, aov.nominal)
        gst_is_assumed = True
    else:
        # Outside India there is no GST to assume; zero is a fact, not a guess.
        gst_rate_pct = 0.0
        gst_is_assumed = False
    price_includes_gst = base_twin.price_includes_gst if base_twin is not None else (geography == "India")

    ex_gst_price = max(
        1.0,
        resolve_ex_gst_unit_price(aov.nominal, discount_rate_pct, gst_rate_pct, price_includes_gst),
    )

    stated_landed = _safe_float(answers.get("s5_landed_unit_cost"), -1.0)
    if stated_landed < 0 and "landed_unit_cost" in extracted_text:
        stated_landed = _safe_float(extracted_text.get("landed_unit_cost"), -1.0)

    if stated_landed >= 0:
        landed_param = ParameterValue(
            nominal=round(stated_landed, 2),
            min_val=round(stated_landed * 0.85, 2),
            max_val=round(stated_landed * 1.15, 2),
            provenance=ProvenanceSource.ACTUAL_30D if mode == BusinessMode.RUNNING_BUSINESS else ProvenanceSource.FOUNDER_ESTIMATE,
            source_note="Landed unit cost you entered",
            is_unknown=False,
        )
        share = max(0.01, min(0.95, stated_landed / ex_gst_price))
        cogs = ParameterValue(
            nominal=round(share, 4),
            min_val=max(0.01, round(share * 0.85, 4)),
            max_val=min(0.95, round(share * 1.15, 4)),
            provenance=landed_param.provenance,
            source_note="Computed from landed unit cost and ex-GST price",
            is_unknown=False,
        )
        landed_breakdown = LandedUnitCostBreakdown(base_product_cost=round(stated_landed, 2))
    elif (
        base_twin is not None
        and base_twin.landed_unit_cost is not None
        and base_twin.landed_unit_cost.provenance in (ProvenanceSource.FOUNDER_ESTIMATE, ProvenanceSource.ACTUAL_30D, ProvenanceSource.IMPORTED_CSV)
        and margin_range is None
    ):
        existing_lc = base_twin.landed_unit_cost
        if currency_changed:
            prev_aov = float(prev_bench["average_order_value"]) if prev_bench else 1.0
            ratio = float(bench["average_order_value"]) / max(1.0, prev_aov)
            lc_val = round(existing_lc.nominal * ratio, 2)
            landed_param = existing_lc.model_copy(
                update={"nominal": lc_val, "min_val": round(lc_val * 0.85, 2), "max_val": round(lc_val * 1.15, 2)}
            )
            landed_breakdown = (
                LandedUnitCostBreakdown(base_product_cost=lc_val)
                if base_twin.landed_cost_breakdown is None
                else LandedUnitCostBreakdown(
                    base_product_cost=round(base_twin.landed_cost_breakdown.base_product_cost * ratio, 2),
                    inbound_freight_per_unit=round(base_twin.landed_cost_breakdown.inbound_freight_per_unit * ratio, 2),
                    customs_duty_per_unit=round(base_twin.landed_cost_breakdown.customs_duty_per_unit * ratio, 2),
                    packaging_kitting_per_unit=round(base_twin.landed_cost_breakdown.packaging_kitting_per_unit * ratio, 2),
                )
            )
        else:
            landed_param = existing_lc
            landed_breakdown = base_twin.landed_cost_breakdown or LandedUnitCostBreakdown(
                base_product_cost=round(existing_lc.nominal, 2)
            )
        share = max(0.01, min(0.95, landed_param.nominal / ex_gst_price))
        cogs = cogs.model_copy(update={"nominal": round(share, 4)})
    else:
        lc_val = round(ex_gst_price * cogs.nominal, 2)
        landed_param = ParameterValue(
            nominal=lc_val,
            min_val=round(lc_val * 0.85, 2),
            max_val=round(lc_val * 1.15, 2),
            provenance=cogs.provenance,
            source_note=f"Derived from {cogs.source_note}",
            is_unknown=cogs.is_unknown,
        )
        landed_breakdown = (
            LandedUnitCostBreakdown(
                base_product_cost=round(lc_val * 0.85, 2),
                inbound_freight_per_unit=round(lc_val * 0.08, 2),
                packaging_kitting_per_unit=round(lc_val - round(lc_val * 0.85, 2) - round(lc_val * 0.08, 2), 2),
            )
            if is_physical
            else LandedUnitCostBreakdown(base_product_cost=lc_val)
        )

    wc_defaults = bench.get("working_capital_defaults") or {}
    if base_twin is not None:
        wc_cfg = base_twin.working_capital
    else:
        inv_days = 0 if (not is_physical or fulfillment_model == "reselling") else int(wc_defaults.get("target_inventory_days", 30))
        lead_days = 0 if not is_physical else int(wc_defaults.get("supplier_lead_time_days", 14))
        cred_days = 0 if not is_physical else int(wc_defaults.get("supplier_credit_days", 0))
        wc_cfg = WorkingCapitalConfig(
            target_inventory_days=inv_days,
            supplier_lead_time_days=lead_days,
            supplier_credit_days=cred_days,
            prepaid_settlement_days=2,
            cod_remittance_days=10 if geography == "India" else 5,
            marketplace_payout_days=14 if channel == "existing_platforms" else 7,
            monthly_growth_rate_pct=0.05,
        )

    # Setup cost, worked out from business type, fulfillment model, CAC & paid mix.
    monthly_orders = max(1.0, visitors.nominal * cvr.nominal)
    unit_cost = landed_param.nominal

    platform_setup = {
        "existing_platforms": 0.08,
        "own_website": 0.35,
        "omnichannel": 0.30,
        "social_media": 0.05,
    }.get(channel, 0.20)
    month_of_bills = bills.nominal
    # How goods are obtained decides how much cash sits in stock before a sale. Buying
    # to resell as orders arrive is the shortest cycle; a contract manufacturer imposes
    # minimum order quantities, so stock arrives in batches larger than a month's sales.
    # third_party was the last option on these cards that nothing read.
    inv_months_by_sourcing = {"reselling": 0.25, "third_party": 1.25}
    inv_months = (
        0.0 if not is_physical else inv_months_by_sourcing.get(fulfillment_model, 1.0)
    )
    creative_mult = 1.2 if fulfillment_model == "own_mfg" else 1.0

    startup_costs = StartupCosts(
        initial_inventory=round(monthly_orders * unit_cost * inv_months, 2),
        store_and_tech_setup=round(month_of_bills * platform_setup, 2),
        creative_and_samples=round((unit_cost * 6 + month_of_bills * 0.15) * creative_mult, 2),
        launch_marketing_test=round(cac.nominal * 30 * max(0.0, paid_traffic_share), 2),
    )
    stated_launch_spend = _safe_float(answers.get("s6_launch_spend"), -1.0)
    startup_costs_are_assumed = stated_launch_spend < 0
    if not startup_costs_are_assumed:
        estimated_total = startup_costs.total or 1.0
        scale = stated_launch_spend / estimated_total
        startup_costs = StartupCosts(
            initial_inventory=round(startup_costs.initial_inventory * scale, 2),
            store_and_tech_setup=round(startup_costs.store_and_tech_setup * scale, 2),
            creative_and_samples=round(startup_costs.creative_and_samples * scale, 2),
            launch_marketing_test=round(startup_costs.launch_marketing_test * scale, 2),
        )

    # Opening cash was assumed at ₹5,00,000 and never asked.
    stated_capital = _safe_float(answers.get("s6_starting_capital"), -1.0)
    starting_cash_is_assumed = stated_capital < 0

    default_cash = 500000.0 if currency == CurrencyCode.INR else 30000.0
    if not starting_cash_is_assumed:
        carried_cash = stated_capital
    elif base_twin is None:
        carried_cash = default_cash
    elif currency_changed:
        prev_default_cash = 500000.0 if base_twin.currency == CurrencyCode.INR else 30000.0
        carried_cash = round(base_twin.starting_cash * (default_cash / prev_default_cash), 2)
    else:
        carried_cash = base_twin.starting_cash
    starting_cash = _safe_float(extracted_text.get("starting_cash"), carried_cash)

    # The name slot used to be filled with the benchmark key - "Home Launch Plan"
    # for a candle maker - which reads like a product nobody got round to naming.
    # Nothing here is a name a founder gave us, so it should stop pretending to
    # be one: the description underneath says what the business is, and the field
    # stays editable for whoever wants to name it properly.
    def _auto_name(m: BusinessMode) -> str:
        return "Your launch plan" if m == BusinessMode.NEW_IDEA else "Your store"

    def _is_auto_name(name: str, cat: str, m: BusinessMode) -> bool:
        """True when nobody typed this name.

        Twins saved before the wording changed carry the old category-keyed form.
        A founder did not type those either, so they have to keep following the
        category and the mode rather than freezing as if they were chosen.
        """
        legacy = f"{cat} {'Launch Plan' if m == BusinessMode.NEW_IDEA else 'Store'}"
        return name in (_auto_name(m), legacy)

    if base_twin is None:
        venture_name = _auto_name(mode)
    elif _is_auto_name(base_twin.venture_name, base_twin.category, base_twin.mode):
        venture_name = _auto_name(mode)
    else:
        venture_name = base_twin.venture_name

    twin = BusinessDigitalTwin(
        venture_name=venture_name,
        idea_summary=base_twin.idea_summary if base_twin else "",
        mode=mode,
        currency=currency,
        geography=geography,
        category=category,
        business_type=business_type,
        primary_channel=str(channel),
        is_physical=is_physical,
        fulfillment_model=fulfillment_model,
        monthly_visitors=visitors,
        site_conversion_rate=cvr,
        customer_acquisition_cost=cac,
        daily_packing_limit=packing,
        average_order_value=aov,
        cogs_percentage=cogs,
        landed_unit_cost=landed_param,
        landed_cost_breakdown=landed_breakdown,
        discount_rate_pct=discount_rate_pct,
        prepaid_discount_pct=base_twin.prepaid_discount_pct if base_twin is not None else 0.0,
        gst_rate_pct=gst_rate_pct,
        price_includes_gst=price_includes_gst,
        return_rate=ret_rate,
        forward_shipping_cost=fwd_ship,
        reverse_shipping_cost=rev_ship,
        fixed_monthly_bills=bills,
        founder_monthly_pay=founder_pay,
        marketplace_take_rate_pct=mkt_fee,
        paid_traffic_share=paid_traffic_share,
        assumed_fields=[
            name
            for name, assumed in (
                ("category", category_is_assumed),
                ("primary_channel", channel_is_assumed),
                ("starting_cash", starting_cash_is_assumed),
                ("startup_costs", startup_costs_are_assumed),
                ("paid_traffic_share", paid_traffic_share_is_assumed),
                ("repeat_order_share", repeat_share_is_assumed),
                ("cod_ratio", cod_ratio_is_assumed),
                ("gst_rate_pct", gst_is_assumed),
                ("return_rate", return_rate_is_assumed),
                ("fixed_monthly_bills", bills_are_assumed),
            )
            if assumed
        ],
        restock_recovery_prepaid=0.0 if not is_physical else float(bench.get("restock_recovery_prepaid", 0.0)),
        restock_recovery_rto=0.0 if not is_physical else float(bench.get("restock_recovery_rto", 0.0)),
        repeat_order_share=repeat_share,
        cod_ratio=cod_ratio,
        cod_rto_rate=cod_rto_rate,
        cod_handling_fee=cod_fee,
        starting_cash=max(0.0, starting_cash),
        startup_costs=startup_costs,
        working_capital=wc_cfg,
        market_size_estimate=market_size,
        qualitative_risk_flags=risk_flags,
        questionnaire_answers=answers,
        version=base_twin.version if base_twin else "v1.0",
    )
    twin.assumptions_ledger = build_assumptions_ledger(twin, bench)

    summary = [
        "Existing Business" if mode == BusinessMode.RUNNING_BUSINESS else "New Idea",
        f"{category} ({currency.value})",
    ]
    if "average_order_value" in extracted_text:
        summary.append(f"AOV: {aov.nominal:g}")
    if "customer_acquisition_cost" in extracted_text:
        summary.append(f"CAC: {cac.nominal:g}")
    if "daily_packing_limit" in extracted_text:
        summary.append(f"Packing Cap: {int(packing.nominal)}/day")

    return twin, summary


def rescale_twin_currency(
    twin: BusinessDigitalTwin, target_currency: CurrencyCode
) -> BusinessDigitalTwin:
    """Preserves a founder's active twin across a currency toggle while rescaling monetary amounts."""
    bench = benchmark_service.get_benchmarks(twin.category, target_currency.value)
    if twin.currency == target_currency:
        updated = twin.model_copy(deep=True)
        updated.assumptions_ledger = build_assumptions_ledger(updated, bench)
        return updated

    prev_bench = benchmark_service.get_benchmarks(twin.category, twin.currency.value)
    updated = twin.model_copy(deep=True)
    updated.currency = target_currency
    updated.geography = "India" if target_currency == CurrencyCode.INR else "Global"

    for key in ("customer_acquisition_cost", "average_order_value", "fixed_monthly_bills"):
        before = float(prev_bench.get(key, 0.0))
        after = float(bench.get(key, 0.0))
        if before > 0 and after > 0:
            ratio = after / before
            pv: ParameterValue = getattr(updated, key)
            setattr(
                updated,
                key,
                pv.model_copy(
                    update={
                        "nominal": round(pv.nominal * ratio, 2),
                        "min_val": round(pv.min_val * ratio, 2),
                        "max_val": round(pv.max_val * ratio, 2),
                    }
                ),
            )

    prev_cash = 500000.0 if twin.currency == CurrencyCode.INR else 30000.0
    next_cash = 500000.0 if target_currency == CurrencyCode.INR else 30000.0
    cash_ratio = next_cash / prev_cash
    updated.starting_cash = round(updated.starting_cash * cash_ratio, 2)
    if updated.landed_unit_cost is not None:
        prev_aov = float(prev_bench.get("average_order_value", 1.0))
        next_aov = float(bench.get("average_order_value", 1.0))
        aov_ratio = next_aov / max(1.0, prev_aov)
        lc_val = round(updated.landed_unit_cost.nominal * aov_ratio, 2)
        updated.landed_unit_cost = updated.landed_unit_cost.model_copy(
            update={"nominal": lc_val, "min_val": round(lc_val * 0.85, 2), "max_val": round(lc_val * 1.15, 2)}
        )
        if updated.landed_cost_breakdown is not None:
            b = updated.landed_cost_breakdown
            updated.landed_cost_breakdown = LandedUnitCostBreakdown(
                base_product_cost=round(b.base_product_cost * aov_ratio, 2),
                inbound_freight_per_unit=round(b.inbound_freight_per_unit * aov_ratio, 2),
                customs_duty_per_unit=round(b.customs_duty_per_unit * aov_ratio, 2),
                packaging_kitting_per_unit=round(b.packaging_kitting_per_unit * aov_ratio, 2),
            )
    updated.gst_rate_pct = (
        default_gst_rate_india(updated.category, updated.average_order_value.nominal)
        if target_currency == CurrencyCode.INR
        else 0.0
    )
    updated.price_includes_gst = target_currency == CurrencyCode.INR
    updated.startup_costs = StartupCosts(
        initial_inventory=round(updated.startup_costs.initial_inventory * cash_ratio, 2),
        store_and_tech_setup=round(updated.startup_costs.store_and_tech_setup * cash_ratio, 2),
        creative_and_samples=round(updated.startup_costs.creative_and_samples * cash_ratio, 2),
        launch_marketing_test=round(updated.startup_costs.launch_marketing_test * cash_ratio, 2),
    )

    if updated.is_physical:
        updated.forward_shipping_cost = float(bench["forward_shipping_cost"])
        updated.reverse_shipping_cost = float(bench["reverse_shipping_cost"])
        updated.cod_handling_fee = 35.0 if target_currency == CurrencyCode.INR else 0.0
        updated.cod_rto_rate = 0.28 if target_currency == CurrencyCode.INR else 0.15
        if "cod_ratio" in updated.assumed_fields or (
            target_currency == CurrencyCode.INR and updated.cod_ratio == 0.0
        ):
            if target_currency == CurrencyCode.INR:
                updated.cod_ratio = 0.40
                if "cod_ratio" not in updated.assumed_fields:
                    updated.assumed_fields.append("cod_ratio")
            else:
                updated.cod_ratio = 0.0
                updated.assumed_fields = [f for f in updated.assumed_fields if f != "cod_ratio"]
    else:
        updated.forward_shipping_cost = 0.0
        updated.reverse_shipping_cost = 0.0
        updated.cod_handling_fee = 0.0
        updated.cod_rto_rate = 0.0
        updated.cod_ratio = 0.0

    updated.assumptions_ledger = build_assumptions_ledger(updated, bench)
    return updated
