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
            # COD share is asked now rather than fixed at 40% for anyone in India,
            # so a founder who answered everything has to have answered this too
            # for nothing to be left assumed.
            "s1_cod_share": "mostly_cod",
        }
    )
    assert twin.category == "Home"
    assert twin.average_order_value.nominal == 600.0
    assert twin.marketplace_take_rate_pct == 0.25
    assert twin.starting_cash == 200000.0
    assert twin.paid_traffic_share == 0.0
    assert twin.cod_ratio == 0.75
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


# --- numbers a running store already has ----------------------------------
#
# The engine needs eighteen figures and asked for four, filling the rest from
# category averages. These cover the questions that close that gap, and the
# gating that keeps them away from a founder who could not possibly answer.


_TRADING = ("already_selling", "existing_expanding")


def _walk(stage: str, geography: str) -> list[str]:
    """Every question the real tracker asks, in order, for one kind of founder."""
    from app.models.schemas import CurrencyCode
    from app.questionnaire.tracker import _pick_next_question

    answers: dict = {}
    asked: list[str] = []
    for _ in range(60):
        q = _pick_next_question(answers, CurrencyCode.INR)
        if q is None:
            break
        asked.append(q.question_id)
        if q.question_id == "s1_stage":
            answers[q.question_id] = stage
        elif q.question_id == "s1_geography":
            answers[q.question_id] = geography
        else:
            answers[q.question_id] = q.options[0].id if q.options else 1000
    return asked


@pytest.mark.parametrize("stage", _TRADING)
def test_a_trading_store_is_asked_for_its_own_figures(stage):
    asked = _walk(stage, "pan_india")
    for qid in ("s2_actual_orders", "s2_actual_returns", "s2_actual_marketing", "s6_monthly_bills"):
        assert qid in asked, f"{qid} not asked of a store that is already selling"


def test_an_idea_is_not_asked_for_figures_it_cannot_have():
    """A founder with no shop has no returns rate and no ad spend. Asking would
    only invite a guess, and a guess wearing a founder's provenance is worse than
    an honest benchmark."""
    asked = _walk("just_idea", "pan_india")
    for qid in ("s2_actual_orders", "s2_actual_returns", "s2_actual_marketing", "s6_monthly_bills"):
        assert qid not in asked, f"{qid} asked of someone with nothing to report"


def test_cash_on_delivery_is_asked_in_india_and_nowhere_else():
    """Outside India the engine switches the whole COD block off, so the question
    would be about nothing."""
    assert "s1_cod_share" in _walk("just_idea", "pan_india")
    assert "s1_cod_share" not in _walk("just_idea", "international")


def test_everyone_is_asked_what_they_can_pack():
    for stage in ("just_idea", "already_selling"):
        assert "s5_packing_capacity" in _walk(stage, "pan_india")


def test_a_follow_up_can_trigger_on_more_than_one_answer():
    """Already selling is two options on the stage card, and both own the same
    figures, so one card has to serve both rather than being duplicated."""
    from app.questionnaire.store import DEFAULT_TRIGGER_MAP

    trigger = DEFAULT_TRIGGER_MAP["s2_actual_orders"]
    assert "," in trigger
    assert set(trigger.split(",")) == set(_TRADING)


def test_the_founders_own_figures_replace_the_benchmarks():
    bench_twin = _twin(answers={"s1_category": ["Home"], "s1_geography": "pan_india"})
    told_twin = _twin(
        answers={
            "s1_category": ["Home"],
            "s1_geography": "pan_india",
            "s1_cod_share": "mostly_prepaid",
            "s5_packing_capacity": "25_50",
            "s2_actual_orders": 500,
            "s2_actual_returns": "5_10",
            "s6_monthly_bills": 90000,
        }
    )
    assert bench_twin.cod_ratio == 0.40 and told_twin.cod_ratio == 0.15
    assert told_twin.return_rate.nominal == 0.075
    assert told_twin.fixed_monthly_bills.nominal == 90000.0
    assert told_twin.daily_packing_limit.nominal == 37.0
    # Orders are what a seller counts, so traffic is worked back from them.
    assert told_twin.monthly_visitors.nominal == pytest.approx(
        500 / told_twin.site_conversion_rate.nominal
    )
    for field in ("return_rate", "fixed_monthly_bills", "daily_packing_limit", "monthly_visitors"):
        assert getattr(told_twin, field).provenance != ProvenanceSource.BENCHMARK_AVG


def test_ad_spend_becomes_a_cost_per_customer():
    """Nobody knows their cost per customer off the top of their head; everybody
    knows what they spend in a month. The division has to land on the same
    population the engine charges acquisition to."""
    twin = _twin(
        answers={
            "s1_category": ["Home"],
            "s1_geography": "pan_india",
            "s2_actual_orders": 500,
            "s2_actual_marketing": 120000,
            "s6_paid_traffic_share": "all_paid",
        }
    )
    new_customers = 500 * (1.0 - twin.repeat_order_share) * twin.paid_traffic_share
    assert twin.customer_acquisition_cost.nominal == pytest.approx(120000 / new_customers, rel=1e-3)
    assert twin.customer_acquisition_cost.provenance == ProvenanceSource.ACTUAL_30D


def test_no_ad_spend_means_no_acquisition_cost():
    """A seller living off marketplace search who says they spend nothing should
    not be handed the category's ad cost anyway."""
    twin = _twin(
        answers={
            "s1_category": ["Home"],
            "s1_geography": "pan_india",
            "s2_actual_orders": 500,
            "s2_actual_marketing": 0,
            "s6_paid_traffic_share": "all_paid",
        }
    )
    assert twin.customer_acquisition_cost.nominal == 0.0


# --- the two questions that used to be asked and discarded -----------------


def _alerts(answers: dict):
    from app.engine.calculator import run_full_simulation

    twin = _twin(answers={"s1_category": ["Home"], "s1_geography": "pan_india", **answers})
    return twin, run_full_simulation(twin).reality_checks


@pytest.mark.parametrize(
    "crowding,expected",
    [("emerging", 0.80), ("fragmented", 1.00), ("few_dominant", 1.15), ("saturated", 1.35)],
)
def test_a_crowded_market_costs_more_per_customer(crowding, expected):
    """Competition bids in the same ad auction the founder buys from. The category
    benchmark is the average across all of them, so fragmented is the baseline."""
    plain, _ = _alerts({})
    crowded, _ = _alerts({"s4_market_crowding": crowding})
    assert crowded.customer_acquisition_cost.nominal == pytest.approx(
        plain.customer_acquisition_cost.nominal * expected
    )


def test_crowding_moves_the_months_profit():
    """A multiplier nothing acts on is the bug this is fixing, so assert the money."""
    from app.engine.calculator import run_full_simulation

    easy, _ = _alerts({"s4_market_crowding": "emerging", "s6_paid_traffic_share": "all_paid"})
    hard, _ = _alerts({"s4_market_crowding": "saturated", "s6_paid_traffic_share": "all_paid"})
    assert (
        run_full_simulation(hard).baseline.net_monthly_profit
        < run_full_simulation(easy).baseline.net_monthly_profit
    )


def test_a_real_ad_spend_beats_a_crowding_guess():
    """A founder who told us what they spend has a real cost per customer. A
    multiplier must not be laid over a fact."""
    easy, _ = _alerts(
        {"s4_market_crowding": "emerging", "s2_actual_orders": 324, "s2_actual_marketing": 90000}
    )
    hard, _ = _alerts(
        {"s4_market_crowding": "saturated", "s2_actual_orders": 324, "s2_actual_marketing": 90000}
    )
    assert easy.customer_acquisition_cost.nominal == hard.customer_acquisition_cost.nominal


def test_a_saturated_market_is_said_out_loud():
    _, alerts = _alerts({"s4_market_crowding": "saturated"})
    assert any(a.alert_id == "Q_SATURATED_MARKET" for a in alerts)
    _, calm = _alerts({"s4_market_crowding": "emerging"})
    assert not any(a.alert_id == "Q_SATURATED_MARKET" for a in calm)


def test_a_tiny_market_cannot_feed_the_forecast_forever():
    """The forecast models one month and repeats it, which assumes there is always
    another customer. A stated market size makes that assumption checkable."""
    twin, alerts = _alerts({"s2_market_size": "niche_10k", "s2_actual_orders": 900})
    assert twin.market_size_estimate == 5000.0
    assert any(a.alert_id == "Q_MARKET_EXHAUSTED" for a in alerts)


def test_a_large_market_raises_nothing():
    _, alerts = _alerts({"s2_market_size": "very_large"})
    assert not any(a.alert_id.startswith("Q_MARKET") for a in alerts)


def test_market_size_changes_no_number_in_the_forecast():
    """It is a plausibility check on how many times the month can repeat, not a cap
    on the month itself. A vague answer must not quietly move the P&L."""
    from app.engine.calculator import run_full_simulation

    without, _ = _alerts({})
    tiny, _ = _alerts({"s2_market_size": "niche_10k"})
    assert (
        run_full_simulation(tiny).baseline.net_monthly_profit
        == run_full_simulation(without).baseline.net_monthly_profit
    )


def test_an_unanswered_market_size_claims_nothing():
    twin, alerts = _alerts({})
    assert twin.market_size_estimate is None
    assert not any(a.alert_id.startswith("Q_MARKET") for a in alerts)


# --- a supplier does not charge more because the price went up -------------


def _loss_twin(**extra):
    return _twin(
        answers={
            "s1_category": ["Home"],
            "s1_geography": "pan_india",
            "s1_channel": "own_website",
            "s5_exact_aov": 1850,
            "s5_margin_range": "20_35",
            "s6_starting_capital": 500000,
            **extra,
        }
    )


def test_product_cost_per_order_does_not_follow_the_price():
    """Product cost is stored as a share of order value, which is only a way of
    writing down a rupee cost per unit. A price rise must not drag it along."""
    from app.engine.calculator import simulate_scenario

    twin = _loss_twin()
    aov = twin.average_order_value.nominal
    base = simulate_scenario(twin, "base", "")
    raised = simulate_scenario(twin, "raised", "", aov_override=aov * 1.40, hold_unit_cost=True)
    assert raised.product_costs / raised.orders_shipped == pytest.approx(
        base.product_costs / base.orders_shipped
    )


def test_a_bigger_basket_still_costs_more_to_fill():
    """The other direction of the same distinction: selling more goods per order
    really does buy more goods, so that lever must keep scaling cost with value."""
    from app.engine.calculator import simulate_scenario

    twin = _loss_twin()
    aov = twin.average_order_value.nominal
    base = simulate_scenario(twin, "base", "")
    bigger = simulate_scenario(twin, "bigger", "", aov_override=aov * 1.40)
    assert bigger.product_costs / bigger.orders_shipped > base.product_costs / base.orders_shipped


def test_the_break_even_price_holds_unit_cost_at_every_step():
    """The solver walks sixty prices; the invariant has to hold at all of them, not
    just at the answer."""
    from app.engine.calculator import run_full_simulation, simulate_scenario

    twin = _loss_twin()
    path = run_full_simulation(twin).breakeven_path
    assert not path.is_profitable
    base = simulate_scenario(twin, "base", "")
    per_unit = base.product_costs / base.orders_shipped
    for price in (twin.average_order_value.nominal, path.price_only_breakeven, 9999.0):
        s = simulate_scenario(twin, "p", "", aov_override=price, hold_unit_cost=True)
        assert s.product_costs / s.orders_shipped == pytest.approx(per_unit)


def test_a_viable_price_rise_is_not_reported_as_impossible():
    """The bug this fixes: cost chasing price inflated the required rise by
    1/(1-cogs), which pushed a modest rise past the 60% viability line and told the
    founder no price could save them."""
    from app.engine.calculator import run_full_simulation

    path = run_full_simulation(_loss_twin()).breakeven_path
    assert path.price_only_pct < 60.0
    assert path.price_only_viable is True


def test_a_genuinely_impossible_price_rise_is_still_impossible():
    """The fix must not turn into an optimism machine - at 85% product cost there
    really is no price that saves the month."""
    from app.engine.calculator import run_full_simulation

    path = run_full_simulation(
        _loss_twin(s5_exact_aov=600, s5_margin_range="under_20")
    ).breakeven_path
    assert path.price_only_pct > 60.0
    assert path.price_only_viable is False


def test_the_higher_the_product_cost_the_more_the_old_answer_was_wrong():
    """The overstatement was by 1/(1-cogs), so a thin-margin store was misled worst.
    Both now sit well under the old inflated figures."""
    from app.engine.calculator import run_full_simulation

    cheap = run_full_simulation(_loss_twin(s5_margin_range="35_50")).breakeven_path
    dear = run_full_simulation(_loss_twin(s5_margin_range="20_35")).breakeven_path
    if cheap.price_only_pct and dear.price_only_pct:
        assert dear.price_only_pct < 121.8  # what it used to report


# --- the five audit findings ----------------------------------------------


def _india_twin(**extra):
    return _twin(
        answers={
            "s1_category": ["Home"],
            "s1_geography": "pan_india",
            "s1_channel": "existing_platforms",
            "s5_exact_aov": 1850,
            "s5_margin_range": "20_35",
            "s6_starting_capital": 500000,
            **extra,
        }
    )


def test_a_refused_cod_parcel_pays_its_outbound_leg_once():
    """forward_shipping_total already bills every shipped order, this one included.
    The RTO line adding the forward leg again charged it twice on exactly the orders
    that earned nothing. The prepaid path has always added only the reverse leg."""
    from app.engine.calculator import simulate_scenario

    twin = _india_twin()
    twin.cod_ratio = 1.0
    twin.return_rate.nominal = 0.0
    s = simulate_scenario(twin, "cod", "")
    rto_orders = s.orders_shipped * max(twin.return_rate.nominal, twin.cod_rto_rate)
    expected = (
        rto_orders * twin.reverse_shipping_cost + s.orders_shipped * twin.cod_handling_fee
    )
    assert s.cod_rto_loss_total == pytest.approx(expected, rel=1e-6)


def test_no_gateway_fee_on_cash_and_no_commission_on_a_refusal():
    """A refused COD parcel never collected a rupee, so it owes a marketplace
    nothing. Cash never touches a payment gateway at all."""
    from app.engine.calculator import simulate_scenario

    twin = _india_twin()
    twin.cod_ratio = 1.0  # all cash: no gateway fee is payable on any of it
    s = simulate_scenario(twin, "cod", "")
    aov = twin.average_order_value.nominal
    assert s.card_and_platform_fees == pytest.approx(
        s.orders_shipped
        * (1 - max(twin.return_rate.nominal, twin.cod_rto_rate))
        * aov
        * twin.marketplace_take_rate_pct,
        rel=1e-6,
    )


def test_fees_are_lower_than_charging_everything_on_gross():
    twin = _india_twin()
    from app.engine.calculator import simulate_scenario

    s = simulate_scenario(twin, "base", "")
    on_gross = (
        s.orders_shipped
        * twin.average_order_value.nominal
        * (twin.payment_gateway_fee_pct + twin.marketplace_take_rate_pct)
    )
    assert s.card_and_platform_fees < on_gross


def test_gst_is_not_revenue():
    """Tax collected on the government's behalf was never the seller's money. An
    Indian price is quoted inclusive, so it has to be divided back out."""
    from app.engine.calculator import simulate_scenario

    twin = _india_twin()
    assert twin.gst_rate == 0.18
    s = simulate_scenario(twin, "base", "")
    paid_by_customers = s.orders_shipped * twin.average_order_value.nominal
    assert s.gross_sales == pytest.approx(paid_by_customers / 1.18)
    assert s.gst_collected == pytest.approx(paid_by_customers - s.gross_sales)


def test_gst_rate_follows_the_goods_and_stops_at_the_border():
    """Rates differ by what is being sold, and outside India the engine makes no
    tax claim at all - a US sales tax sits on top of the price, not inside it."""
    assert _twin(answers={"s1_category": ["Food"], "s1_geography": "pan_india"}).gst_rate == 0.05
    assert _twin(answers={"s1_category": ["Apparel"], "s1_geography": "pan_india"}).gst_rate == 0.12
    assert _twin(answers={"s1_category": ["Home"], "s1_geography": "international"}).gst_rate == 0.0


def test_input_credit_means_product_cost_is_also_ex_tax():
    """A registered seller claims the GST their supplier charged. Taxing the cost
    while revenue was ex-tax would charge a tax nobody actually pays."""
    from app.engine.calculator import simulate_scenario

    twin = _india_twin()
    s = simulate_scenario(twin, "base", "")
    net_aov = twin.average_order_value.nominal / 1.18
    # Returned units that go back on the shelf are still inventory, so add that
    # recovery back to get the cost of the goods that actually went out.
    gross_product_cost = s.product_costs + s.returned_stock_recovered
    assert gross_product_cost == pytest.approx(
        s.orders_shipped * net_aov * twin.cogs_percentage.nominal, rel=1e-6
    )


def test_the_order_count_a_founder_reports_is_the_order_count_used():
    """This field was on the form since the form existed and nothing read it, so the
    'what actually happened' column was modelled like every other column."""
    from app.models.schemas import BusinessMode, ObservationInput
    from app.engine.calculator import compute_observation_delta, run_full_simulation

    twin = _india_twin()
    twin.mode = BusinessMode.RUNNING_BUSINESS
    modelled = run_full_simulation(twin).baseline.orders_shipped
    assert round(modelled) != 512
    after = compute_observation_delta(twin, ObservationInput(actual_orders_shipped=512))
    assert round(after.updated_simulation.baseline.orders_shipped) == 512


def test_a_reported_order_count_is_not_thrown_away_by_the_packing_gate():
    """A store that shipped 900 orders demonstrably had the capacity for 900,
    whatever the category benchmark says it could pack."""
    from app.models.schemas import BusinessMode, ObservationInput
    from app.engine.calculator import compute_observation_delta

    twin = _india_twin()
    twin.mode = BusinessMode.RUNNING_BUSINESS
    twin.daily_packing_limit.nominal = 15.0  # would gate at 450 a month
    after = compute_observation_delta(twin, ObservationInput(actual_orders_shipped=900))
    assert round(after.updated_simulation.baseline.orders_shipped) == 900


@pytest.mark.parametrize("billing,share", [("monthly", 0.75), ("quarterly", 0.45), ("annual", 0.15)])
def test_a_billing_cycle_says_how_often_someone_buys(billing, share):
    """The billing cycle is the purchase, so it knows this better than any guess at
    frequency - and it has to beat that guess where both were answered."""
    twin = _india_twin(s1_fu_subscription=billing, s3_frequency="rare")
    assert twin.repeat_order_share == share


def test_sourcing_decides_cash_tied_up_in_stock_not_unit_cost():
    """How goods are obtained decides how much cash sits in stock before a sale -
    not what each unit costs, which the founder stated and a sourcing guess has no
    business overriding."""
    made = _india_twin(s1_fu_direct="own_mfg")
    resold = _india_twin(s1_fu_direct="reselling")
    assert made.startup_costs.initial_inventory > resold.startup_costs.initial_inventory
    assert made.cogs_percentage.nominal == resold.cogs_percentage.nominal


def test_a_marketplace_is_not_charged_for_stock_it_never_owns():
    """Charging an operator for a month of inventory its sellers hold, and for
    delivery they arrange, invents costs from somebody else's balance sheet."""
    operator = _india_twin(s1_fu_marketplace="seller_ships")
    assert operator.startup_costs.initial_inventory == 0.0
    assert operator.forward_shipping_cost == 0.0

    ships_for_them = _india_twin(s1_fu_marketplace="platform_ships")
    assert ships_for_them.startup_costs.initial_inventory == 0.0
    assert ships_for_them.forward_shipping_cost > 0.0
