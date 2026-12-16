"""Figures the forecast used to invent, and now asks for.

Reported from real use: a ₹600 kitchen storage product for Amazon India came back
classified as Apparel at ₹1,450 an order, with no marketplace commission, and a
runway headline resting on ₹5,00,000 of opening cash the founder never entered.

Four separate defaults produced that:
  - category fell back to "Apparel" rather than the catch-all "General"
  - price could only be a range pill, so ₹600 became the ₹750 midpoint
  - an unanswered sales channel meant a 0% marketplace take rate
  - opening cash (₹5,00,000) and launch costs (₹1,20,000) were both assumed,
    and the launch deduction was applied to the runway without being shown

Each is now either asked or marked as an assumption.
"""

import pytest

from app.engine.benchmark_sql import benchmark_service
from app.engine.calculator import run_full_simulation, simulate_scenario
from app.models.schemas import (
    BusinessDigitalTwin,
    BusinessMode,
    CurrencyCode,
    ParameterValue,
    ProvenanceSource,
)
from app.questionnaire.catalog import CORE_SEQUENCE, QUESTION_CATALOG
from app.questionnaire.mapper import build_twin_from_state
from fastapi.testclient import TestClient

from app.main import app

_client = TestClient(app)


def _twin(answers=None, mode=BusinessMode.NEW_IDEA, base=None):
    twin, _ = build_twin_from_state(
        answers=answers or {}, extracted_text={}, base_twin=base, mode_override=mode
    )
    return twin


def _pv(v: float) -> ParameterValue:
    return ParameterValue(nominal=float(v), min_val=float(v) * 0.7, max_val=float(v) * 1.3)


# --- 1. category -----------------------------------------------------------


def test_an_unknown_category_is_general_not_apparel():
    t = _twin()
    assert t.category == "General"
    assert "category" in t.assumed_fields


def test_answering_the_category_clears_the_assumption():
    t = _twin(answers={"s1_category": ["Home"]})
    assert t.category == "Home"
    assert "category" not in t.assumed_fields


@pytest.mark.parametrize(
    "described",
    ["kitchen storage", "storage containers", "kitchenware", "cookware set", "home organizer"],
)
def test_kitchen_and_storage_goods_classify_as_home(described):
    assert benchmark_service._normalize_category(described) == "Home"


# --- 2. the stated price ---------------------------------------------------


def test_a_typed_price_is_kept_exactly():
    t = _twin(answers={"s5_exact_aov": 600})
    assert t.average_order_value.nominal == 600.0
    assert t.average_order_value.source_note == "The price you entered"


def test_a_typed_price_beats_the_range_pill():
    """₹600 used to land in the ₹500-₹1,000 pill and come back as ₹750."""
    pill_only = _twin(answers={"s5_aov_range_inr": "500_1000"})
    assert pill_only.average_order_value.nominal == 750.0

    exact = _twin(answers={"s5_aov_range_inr": "500_1000", "s5_exact_aov": 600})
    assert exact.average_order_value.nominal == 600.0


def test_the_price_question_accepts_a_number():
    q = QUESTION_CATALOG["s5_exact_aov"]
    assert q.selection_type == "numeric"
    assert q.numeric_unit == "currency"
    assert q.numeric_min == 1


# --- 3. the sales channel --------------------------------------------------


def test_an_unanswered_channel_is_flagged_rather_than_assumed_free():
    t = _twin()
    assert "primary_channel" in t.assumed_fields


def test_selling_on_a_marketplace_charges_commission():
    t = _twin(answers={"s1_channel": "existing_platforms"})
    assert t.marketplace_take_rate_pct == 0.25
    assert "primary_channel" not in t.assumed_fields
    assert "MARKETPLACE_TAKE_RATE" in t.qualitative_risk_flags


def test_the_commission_actually_reaches_the_p_and_l():
    own = simulate_scenario(_twin(answers={"s1_channel": "own_website"}), "x", "")
    amazon = simulate_scenario(_twin(answers={"s1_channel": "existing_platforms"}), "x", "")
    assert amazon.card_and_platform_fees > own.card_and_platform_fees
    assert amazon.net_monthly_profit < own.net_monthly_profit


# --- 4. cash, launch costs, and showing the deduction ----------------------


def test_opening_cash_is_asked_for():
    t = _twin(answers={"s6_starting_capital": 200000})
    assert t.starting_cash == 200000.0
    assert "starting_cash" not in t.assumed_fields


def test_unasked_opening_cash_is_marked_as_an_assumption():
    t = _twin()
    assert t.starting_cash == 500000.0
    assert "starting_cash" in t.assumed_fields


def test_a_stated_launch_budget_replaces_the_category_estimate():
    t = _twin(answers={"s6_launch_spend": 50000})
    assert t.startup_costs.total == pytest.approx(50000.0, abs=1.0)
    assert "startup_costs" not in t.assumed_fields


def test_the_launch_breakdown_still_adds_up_to_what_was_stated():
    c = _twin(answers={"s6_launch_spend": 50000}).startup_costs
    parts = (
        c.initial_inventory
        + c.store_and_tech_setup
        + c.creative_and_samples
        + c.launch_marketing_test
    )
    assert parts == pytest.approx(50000.0, abs=1.0)


def test_the_runway_shows_its_working():
    """cash - launch costs = available, and all three travel with the result."""
    t = _twin(answers={"s6_starting_capital": 500000, "s6_launch_spend": 120000})
    s = simulate_scenario(t, "x", "")
    assert s.starting_cash == 500000.0
    assert s.startup_costs_total == pytest.approx(120000.0, abs=1.0)
    assert s.available_cash == pytest.approx(380000.0, abs=1.0)
    if s.net_monthly_profit < 0:
        assert s.cash_runway_months == pytest.approx(
            round(s.available_cash / abs(s.net_monthly_profit), 1)
        )


def test_a_running_business_deducts_no_launch_costs():
    t = _twin(answers={"s6_starting_capital": 500000}, mode=BusinessMode.RUNNING_BUSINESS)
    s = simulate_scenario(t, "x", "")
    assert s.startup_costs_total == 0.0
    assert s.available_cash == s.starting_cash


# --- 5. ad spend is a choice ----------------------------------------------


def test_a_seller_who_runs_no_ads_pays_no_acquisition_cost():
    t = _twin(answers={"s6_paid_traffic_share": "no_ads"})
    assert t.paid_traffic_share == 0.0
    s = simulate_scenario(t, "x", "")
    assert s.ad_spend == 0.0
    assert s.wasted_ad_spend == 0.0


@pytest.mark.parametrize(
    "answer,share",
    [("no_ads", 0.0), ("mostly_organic", 0.25), ("half_half", 0.5), ("mostly_paid", 0.75), ("all_paid", 1.0)],
)
def test_each_traffic_answer_maps_to_its_share(answer, share):
    assert _twin(answers={"s6_paid_traffic_share": answer}).paid_traffic_share == share


def test_ad_spend_falls_with_the_paid_share():
    spends = [
        simulate_scenario(_twin(answers={"s6_paid_traffic_share": a}), "x", "").ad_spend
        for a in ("all_paid", "mostly_paid", "half_half", "mostly_organic", "no_ads")
    ]
    assert spends == sorted(spends, reverse=True)
    assert spends[-1] == 0.0


def test_the_default_still_charges_every_order():
    """An unanswered traffic question must not quietly make the forecast cheaper."""
    t = _twin()
    assert t.paid_traffic_share == 1.0
    assert "paid_traffic_share" in t.assumed_fields


def test_unit_contribution_follows_the_same_paid_mix():
    paid = simulate_scenario(_twin(answers={"s6_paid_traffic_share": "all_paid"}), "x", "")
    organic = simulate_scenario(_twin(answers={"s6_paid_traffic_share": "no_ads"}), "x", "")
    assert organic.breakeven_orders > 0
    assert paid.breakeven_orders != organic.breakeven_orders


# --- the questions are actually asked -------------------------------------


@pytest.mark.parametrize(
    "qid", ["s5_exact_aov", "s6_starting_capital", "s6_launch_spend", "s6_paid_traffic_share"]
)
def test_the_new_questions_exist_and_are_reachable(qid):
    assert qid in QUESTION_CATALOG
    # s5_exact_aov is a follow-up rather than a step of its own. s6_launch_spend is no
    # longer asked at all: setup cost is derived from what they sell, how they sell it
    # and what a customer costs. The card survives so an admin can put the question back
    # and so a stated figure still overrides the estimate.
    if qid not in ("s5_exact_aov", "s6_launch_spend"):
        assert qid in CORE_SEQUENCE


def test_every_catalog_question_declares_a_supported_input_type():
    allowed = {"single_choice", "multi_choice", "range_pills", "numeric"}
    for qid, q in QUESTION_CATALOG.items():
        assert q.selection_type in allowed, qid
        if q.selection_type == "numeric":
            assert q.numeric_unit, qid


# --- the reported case, end to end ----------------------------------------


def test_the_reported_kitchen_storage_case():
    """₹600 kitchen storage sold on Amazon India, with stated capital."""
    twin = _twin(
        answers={
            "s1_category": ["Home"],
            "s1_channel": "existing_platforms",
            "s1_geography": "pan_india",
            "s5_exact_aov": 600,
            "s6_starting_capital": 200000,
            "s6_launch_spend": 50000,
            "s6_paid_traffic_share": "no_ads",
        }
    )
    assert twin.category == "Home"
    assert twin.average_order_value.nominal == 600.0
    assert twin.marketplace_take_rate_pct == 0.25
    assert twin.starting_cash == 200000.0
    assert twin.paid_traffic_share == 0.0
    assert twin.assumed_fields == []

    result = run_full_simulation(twin)
    assert result.baseline.ad_spend == 0.0
    assert result.baseline.starting_cash == 200000.0
    assert result.baseline.startup_costs_total == pytest.approx(50000.0, abs=1.0)
    assert result.baseline.available_cash == pytest.approx(150000.0, abs=1.0)


# --- a typed answer survives the chat turn --------------------------------


def _chat(question_id, value, answers=None):
    return _client.post(
        "/api/v1/chat/intake",
        json={
            "message": "",
            "selected_question_id": question_id,
            "selected_option_ids": [str(value)],
            "answers": answers or {},
        },
    )


def test_a_typed_figure_is_stored_as_a_number():
    res = _chat("s5_exact_aov", "600")
    assert res.status_code == 200, res.text
    assert res.json()["answers"]["s5_exact_aov"] == 600.0


def test_a_typed_figure_tolerates_grouping_separators():
    res = _chat("s6_starting_capital", "2,00,000")
    assert res.status_code == 200, res.text
    assert res.json()["answers"]["s6_starting_capital"] == 200000.0


def test_junk_in_a_numeric_question_is_not_recorded():
    res = _chat("s6_starting_capital", "lots")
    assert res.status_code == 200, res.text
    assert "s6_starting_capital" not in res.json()["answers"]


def test_a_figure_below_the_minimum_is_not_recorded():
    res = _chat("s5_exact_aov", "0")
    assert res.status_code == 200, res.text
    assert "s5_exact_aov" not in res.json()["answers"]


def test_not_sure_is_kept_as_an_explicit_opt_out():
    res = _chat("s6_launch_spend", "not_sure")
    assert res.status_code == 200, res.text
    assert res.json()["answers"]["s6_launch_spend"] == "not_sure"


# --- a category average must never claim to be the founder's own data ---------


def test_an_untouched_benchmark_is_never_stamped_as_the_founders_own_30_days():
    """A running business used to have every benchmark labelled ACTUAL_30D.

    The fall-through branch of _param returns the category average - the founder
    said nothing about it. Stamping that ACTUAL_30D told them their own last 30
    days had measured a figure we invented, and hid it from assumed_fields and from
    the confirm screen, whose entire job is to separate their numbers from ours.
    """
    twin, _ = build_twin_from_state(
        answers={
            "s1_stage": "already_selling",   # -> RUNNING_BUSINESS
            "s1_category": ["Home"],
            "s1_geography": "pan_india",
        },
        extracted_text={},
    )
    assert twin.mode == BusinessMode.RUNNING_BUSINESS

    for field in (
        "average_order_value",
        "monthly_visitors",
        "customer_acquisition_cost",
        "site_conversion_rate",
        "return_rate",
        "fixed_monthly_bills",
        "daily_packing_limit",
    ):
        param = getattr(twin, field)
        assert param.provenance == ProvenanceSource.BENCHMARK_AVG, (
            f"{field} came from the category benchmark but claims {param.provenance}"
        )


def test_a_figure_the_founder_states_is_still_their_own():
    """The fix must not strip provenance from what a founder actually told us."""
    twin, _ = build_twin_from_state(
        answers={"s1_stage": "already_selling", "s1_category": ["Home"]},
        extracted_text={"average_order_value": 600.0},
    )
    assert twin.average_order_value.nominal == 600.0
    assert twin.average_order_value.provenance == ProvenanceSource.ACTUAL_30D


# --- a stated price must survive the next click ------------------------------


def test_a_stated_price_is_not_overwritten_by_the_band_on_a_later_turn():
    """The founder says 600; the next click used to put the band's 750 back.

    The guard looked only at the current turn's message. On turn one the 600 was in
    extracted_text and won. On turn two - a chip click, nothing typed - there was no
    600 to find, the s5_aov_range_inr answer was still set, and the 500-1000 band
    overwrote their own figure. This is the "keep the stated price" case.
    """
    turn_one, _ = build_twin_from_state(
        answers={"s1_stage": "already_selling", "s1_category": ["Home"]},
        extracted_text={"average_order_value": 600.0},
    )
    assert turn_one.average_order_value.nominal == 600.0

    turn_two, _ = build_twin_from_state(
        answers={
            "s1_stage": "already_selling",
            "s1_category": ["Home"],
            "s5_aov_range_inr": "500_1000",   # the band the chat inferred
            "s1_business_type": "direct_selling",  # the chip just clicked
        },
        extracted_text={},                      # nothing typed this turn
        base_twin=turn_one,
    )
    assert turn_two.average_order_value.nominal == 600.0, (
        "the band put its midpoint back over a price the founder stated"
    )


def test_the_band_still_applies_when_no_price_was_ever_stated():
    twin, _ = build_twin_from_state(
        answers={
            "s1_stage": "already_selling",
            "s1_category": ["Home"],
            "s5_aov_range_inr": "500_1000",
        },
        extracted_text={},
    )
    assert twin.average_order_value.nominal == 750.0


def test_an_exact_figure_still_beats_the_band():
    twin, _ = build_twin_from_state(
        answers={
            "s1_category": ["Home"],
            "s5_aov_range_inr": "500_1000",
            "s5_exact_aov": 600.0,
        },
        extracted_text={},
    )
    assert twin.average_order_value.nominal == 600.0


# --- setup cost is worked out, not asked ------------------------------------


def test_setup_cost_follows_the_business_rather_than_a_flat_figure():
    """It was 1,20,000 for every Indian business, whatever they sold or how.

    The same number covered a 600-rupee container seller on Amazon and a furniture
    brand on its own Shopify. It is also a question founders answer badly - "how
    much went on one-off setup" invites a round number - while the app already
    knows what they sell, how they sell it, what it costs them and what they pay
    for a customer.
    """
    amazon, _ = build_twin_from_state(
        answers={"s1_geography": "pan_india", "s1_category": ["Home"],
                 "s1_channel": "existing_platforms", "s5_exact_aov": 600.0},
        extracted_text={},
    )
    shopify, _ = build_twin_from_state(
        answers={"s1_geography": "pan_india", "s1_category": ["Electronics"],
                 "s1_channel": "own_website"},
        extracted_text={},
    )
    assert amazon.startup_costs.total != shopify.startup_costs.total
    assert shopify.startup_costs.total > amazon.startup_costs.total


def test_opening_a_marketplace_listing_costs_less_than_a_hosted_store():
    base = {"s1_geography": "pan_india", "s1_category": ["Home"]}
    market, _ = build_twin_from_state(answers={**base, "s1_channel": "existing_platforms"}, extracted_text={})
    own, _ = build_twin_from_state(answers={**base, "s1_channel": "own_website"}, extracted_text={})
    assert market.startup_costs.store_and_tech_setup < own.startup_costs.store_and_tech_setup


def test_stock_tracks_what_the_product_costs():
    cheap, _ = build_twin_from_state(
        answers={"s1_category": ["Home"], "s5_exact_aov": 300.0}, extracted_text={})
    dear, _ = build_twin_from_state(
        answers={"s1_category": ["Home"], "s5_exact_aov": 3000.0}, extracted_text={})
    assert dear.startup_costs.initial_inventory > cheap.startup_costs.initial_inventory


def test_a_derived_setup_cost_is_still_marked_as_not_theirs():
    twin, _ = build_twin_from_state(answers={"s1_category": ["Home"]}, extracted_text={})
    assert "startup_costs" in twin.assumed_fields


def test_a_stated_figure_still_overrides_the_estimate():
    twin, _ = build_twin_from_state(
        answers={"s1_category": ["Home"], "s6_launch_spend": 40000.0}, extracted_text={})
    assert round(twin.startup_costs.total) == 40000
    assert "startup_costs" not in twin.assumed_fields


# --- What to Fix does not oversell levers that cannot close the gap ----------


def _sim(**answers):
    from app.engine.calculator import run_full_simulation
    twin, _ = build_twin_from_state(
        answers={"s1_geography": "pan_india", **answers}, extracted_text={})
    return run_full_simulation(twin)


def test_a_losing_store_is_told_the_fixes_fall_short_before_it_is_told_which_is_best():
    """Four levers worth 17,091 between them were headed "Biggest Profit Boosters"
    over a 1,95,016 monthly loss, and the takeaway said the top one was "4.16x more
    effective" than the next. Both true, both beside the point.
    """
    res = _sim(s1_category=["Home"], s1_channel="existing_platforms",
               s5_exact_aov=600.0, s1_stage="already_selling", s2_evidence="actual_sales")
    assert res.baseline.net_monthly_profit < 0
    every_lever = sum(lv.extra_monthly_cash for lv in res.sensitivity_levers)
    if every_lever < abs(res.baseline.net_monthly_profit):
        assert "short" in res.headline_takeaway
        assert "more effective than" not in res.headline_takeaway


def test_a_profitable_store_still_gets_the_ranking():
    res = _sim(s1_category=["Home"], s1_channel="own_website", s3_frequency="monthly",
               s1_stage="already_selling", s2_evidence="actual_sales")
    assert res.baseline.net_monthly_profit > 0
    assert "more effective than" in res.headline_takeaway


# --- retired wording reaches environments that already have a questions.json ---


def _store_with_channel_label(tmp_path, label):
    """A questions.json holding the real s1_channel card, with one option relabelled.

    Built from the catalog so it parses: a hand-written stub is rejected, quarantined
    and replaced from the catalog, which would make these tests pass without the
    migration ever running.
    """
    import json
    from app.questionnaire.catalog import QUESTION_CATALOG
    from app.questionnaire.store import QuestionStore

    card = QUESTION_CATALOG["s1_channel"].model_copy(deep=True)
    for option in card.options:
        if option.id == "own_website":
            option.label = label
    path = tmp_path / "questions.json"
    path.write_text(
        json.dumps({"questions": [card.model_dump()], "removed": []}), encoding="utf-8"
    )
    store = QuestionStore(path)
    store.load()
    return store, path


def test_a_retired_option_label_is_rewritten_on_load(tmp_path):
    """Reconcile only ever added questions, so a label written before a copy change
    stayed on screen for good - and the live file sits on a mounted volume the
    repo's copy never reaches. Naming one storefront in a question about channel
    read as a recommendation, so it had to be able to change after shipping.
    """
    store, path = _store_with_channel_label(tmp_path, "Own website (Shopify / D2C)")
    labels = [o.label for o in store.get("s1_channel").options]
    assert "Own website (D2C)" in labels
    assert not any("Shopify" in lbl for lbl in labels)
    # written back, so the next boot has nothing left to do
    assert "Shopify" not in path.read_text(encoding="utf-8")


def test_an_admins_own_wording_is_left_alone(tmp_path):
    store, _ = _store_with_channel_label(tmp_path, "My own site, built however")
    labels = [o.label for o in store.get("s1_channel").options]
    assert "My own site, built however" in labels


def test_the_rewrite_does_not_quarantine_the_file(tmp_path):
    """If the fixture stopped parsing these tests would pass on a reset instead."""
    _, path = _store_with_channel_label(tmp_path, "Own website (Shopify / D2C)")
    assert not list(path.parent.glob("*.corrupt-*")), "the fixture no longer parses"


@pytest.mark.parametrize("name", ["shopify", "tiktok"])
def test_no_question_offers_a_platform_this_market_cannot_use(name):
    """Naming one storefront reads as a recommendation; TikTok has been banned in
    India since 2020, so offering it to these sellers offers them nothing.
    """
    from app.questionnaire.catalog import QUESTION_CATALOG

    for card in QUESTION_CATALOG.values():
        haystack = " ".join([card.prompt or ""] + [o.label for o in (card.options or [])])
        assert name not in haystack.lower(), card.question_id


def test_a_retired_social_label_is_rewritten_too(tmp_path):
    import json
    from app.questionnaire.catalog import QUESTION_CATALOG
    from app.questionnaire.store import QuestionStore

    card = QUESTION_CATALOG["s1_channel"].model_copy(deep=True)
    for option in card.options:
        if option.id == "social_media":
            option.label = "Instagram / WhatsApp / TikTok Shop"
    path = tmp_path / "questions.json"
    path.write_text(json.dumps({"questions": [card.model_dump()], "removed": []}), encoding="utf-8")

    store = QuestionStore(path)
    store.load()
    labels = [o.label for o in store.get("s1_channel").options]
    assert "Instagram / WhatsApp" in labels
    assert not any("TikTok" in lbl for lbl in labels)
    assert not list(path.parent.glob("*.corrupt-*")), "the fixture no longer parses"
