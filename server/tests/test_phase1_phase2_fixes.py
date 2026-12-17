"""Verification tests for Phase 1 math/UX parity fixes and Phase 2 questionnaire & assumptions ledger."""

from __future__ import annotations

import math

import pytest
from fastapi.testclient import TestClient

from app.engine.calculator import (
    compute_observation_delta,
    run_full_simulation,
    simulate_scenario,
)
from app.main import app
from app.models.schemas import (
    BusinessDigitalTwin,
    BusinessMode,
    ChatMessageInput,
    CurrencyCode,
    ObservationInput,
    ParameterValue,
    ProvenanceSource,
)
from app.questionnaire.mapper import build_twin_from_state, rescale_twin_currency
from app.questionnaire.tracker import _pick_next_question, process_chat_turn

client = TestClient(app)


def _pv(v: float, prov: ProvenanceSource = ProvenanceSource.FOUNDER_ESTIMATE) -> ParameterValue:
    return ParameterValue(
        nominal=float(v),
        min_val=float(v) * 0.8,
        max_val=float(v) * 1.2,
        provenance=prov,
    )


def _base_twin(**kw) -> BusinessDigitalTwin:
    defaults = dict(
        category="Home",
        currency=CurrencyCode.INR,
        geography="India",
        monthly_visitors=_pv(10000),
        site_conversion_rate=_pv(0.01),
        customer_acquisition_cost=_pv(0),
        daily_packing_limit=_pv(20),
        average_order_value=_pv(1000),
        cogs_percentage=_pv(0.50),
        return_rate=_pv(0.0),
        forward_shipping_cost=50.0,
        reverse_shipping_cost=40.0,
        fixed_monthly_bills=_pv(10000),
        payment_gateway_fee_pct=0.0,
        marketplace_take_rate_pct=0.0,
        cod_ratio=0.0,
        cod_rto_rate=0.0,
        cod_handling_fee=0.0,
    )
    defaults.update(kw)
    return BusinessDigitalTwin(**defaults)


# --- Phase 1: Deterministic Math Fixes ------------------------------------


def test_cod_forward_shipping_is_charged_only_once():
    """RTO parcels pay forward shipping once (in forward_shipping_total) and reverse once."""
    twin = _base_twin(
        cod_ratio=1.0,
        cod_rto_rate=0.30,
        cod_handling_fee=0.0,
        forward_shipping_cost=50.0,
        reverse_shipping_cost=40.0,
    )
    s = simulate_scenario(twin, "x", "")
    assert s.orders_shipped == 100
    assert s.forward_shipping_total == pytest.approx(100 * 50.0)
    # 30 refused COD orders * 40 reverse courier = 1200 (not 30 * (50 + 40) = 2700)
    assert s.cod_rto_loss_total == pytest.approx(30 * 40.0)


def test_marketplace_and_gateway_fees_exclude_returned_and_rto_orders():
    no_ret = simulate_scenario(
        _base_twin(
            return_rate=_pv(0.0),
            marketplace_take_rate_pct=0.25,
            payment_gateway_fee_pct=0.029,
        ),
        "x",
        "",
    )
    with_ret = simulate_scenario(
        _base_twin(
            return_rate=_pv(0.20),
            marketplace_take_rate_pct=0.25,
            payment_gateway_fee_pct=0.029,
        ),
        "x",
        "",
    )
    assert no_ret.card_and_platform_fees == pytest.approx(100000.0 * 0.279)
    assert with_ret.card_and_platform_fees == pytest.approx(80000.0 * 0.279)

    cod_only = simulate_scenario(
        _base_twin(
            cod_ratio=1.0,
            cod_rto_rate=0.20,
            marketplace_take_rate_pct=0.25,
            payment_gateway_fee_pct=0.029,
        ),
        "x",
        "",
    )
    # 100% COD pays marketplace fee on delivered COD orders, zero card gateway MDR
    assert cod_only.card_and_platform_fees == pytest.approx(80000.0 * 0.25)


def test_breakeven_orders_rounds_up_so_breakeven_is_never_a_loss():
    # AOV 600, COGS 360 (0.60), forward 20 -> unit_contribution = 220; bills 48000 -> 218.18 -> ceil 219
    twin = _base_twin(
        average_order_value=_pv(600),
        cogs_percentage=_pv(0.60),
        forward_shipping_cost=20.0,
        fixed_monthly_bills=_pv(48000),
    )
    s = simulate_scenario(twin, "x", "")
    assert s.unit_contribution == pytest.approx(220.0)
    assert s.breakeven_orders == math.ceil(48000.0 / 220.0) == 219


def test_return_lever_never_proposes_making_low_returns_worse():
    twin = _base_twin(return_rate=_pv(0.01))
    sim = run_full_simulation(twin)
    ret_lever = next(lv for lv in sim.sensitivity_levers if lv.id == "return_rate")
    assert ret_lever.current_value_display == "1.0%"
    assert ret_lever.improved_value_display == "0.8%"

    zero_ret = run_full_simulation(_base_twin(return_rate=_pv(0.0)))
    zero_lever = next(lv for lv in zero_ret.sensitivity_levers if lv.id == "return_rate")
    assert zero_lever.extra_monthly_cash == 0.0


def test_impact_multiplier_is_never_fabricated_when_second_lever_is_zero():
    # A store where only one lever or negative unit margin causes second lever == 0
    twin = _base_twin(
        average_order_value=_pv(500),
        cogs_percentage=_pv(0.92),
        customer_acquisition_cost=_pv(200),
        return_rate=_pv(0.0),
        fixed_monthly_bills=_pv(5000),
    )
    sim = run_full_simulation(twin)
    if sim.sensitivity_levers[1].extra_monthly_cash == 0.0:
        assert sim.impact_multiplier == 0.0
        assert "1.5x more effective" not in sim.headline_takeaway


def test_observation_delta_reads_actual_orders_shipped():
    twin, _ = build_twin_from_state(
        answers={"s1_stage": "already_selling", "s1_category": ["Home"], "s1_geography": "pan_india"},
        extracted_text={},
    )
    obs = compute_observation_delta(
        twin,
        ObservationInput(actual_orders_shipped=420, note="Synced 30d Shopify orders"),
    )
    assert obs.updated_simulation.baseline.orders_shipped == 420
    assert any(row.metric == "Orders Shipped" and row.actual_results == "420 orders" for row in obs.delta_rows)


def test_worked_example_accounting_and_returns_leak_parity():
    """Pins the worked example (ex-GST exact parity + India GST-inclusive mode)."""
    ex_gst_answers = {
        "s1_stage": "already_selling",
        "s1_category": ["Home"],
        "s1_geography": "pan_india",
        "s1_channel": "own_website",
        "s2_evidence": "actual_sales",
        "s5_aov_range_inr": "1000_2500",
        "s5_margin_range": "20_35",
        "s5_gst_rate": "gst_0",
        "s6_paid_traffic_share": "mostly_paid",
        "s6_starting_capital": 500000,
    }
    twin0, _ = build_twin_from_state(answers=ex_gst_answers, extracted_text={})
    sim0 = run_full_simulation(twin0)
    b0 = sim0.baseline
    assert twin0.average_order_value.nominal == 1650.0
    assert b0.orders_shipped == 324
    assert b0.gross_sales == pytest.approx(534600.0)
    assert b0.actual_sales_kept == pytest.approx(421818.65, abs=0.05)
    assert b0.total_monthly_expenses == pytest.approx(510755.80, abs=0.05)
    assert b0.net_monthly_profit == pytest.approx(-88937.16, abs=0.05)

    # Default India Home run applies 18% GST slab automatically
    india_answers = {k: v for k, v in ex_gst_answers.items() if k != "s5_gst_rate"}
    twin, _ = build_twin_from_state(answers=india_answers, extracted_text={})
    sim = run_full_simulation(twin)
    b = sim.baseline

    assert twin.gst_rate_pct == pytest.approx(0.18)
    assert b.gst_collected > 0
    assert b.actual_sales_kept == pytest.approx(b.net_revenue_ex_gst - b.card_and_platform_fees, abs=0.05)
    expenses_sum = (
        b.ad_spend
        + b.product_costs
        + b.forward_shipping_total
        + b.return_handling_total
        + b.cod_rto_loss_total
        + b.monthly_bills
    )
    assert b.total_monthly_expenses == pytest.approx(expenses_sum, abs=0.05)
    assert b.net_monthly_profit == pytest.approx(b.actual_sales_kept - b.total_monthly_expenses, abs=0.05)
    net_return_leak = (
        b.money_lost_to_returns
        + b.return_handling_total
        + b.cod_rto_loss_total
        - b.returned_stock_recovered
    )
    assert f"₹{round(net_return_leak):,}" in sim.plain_summary.cash_leaks_summary or (
        net_return_leak > 0 and "Returns & RTO drain" in sim.plain_summary.cash_leaks_summary
    )


# --- Phase 1 & 2: Currency Switch & Questionnaire Wiring ------------------


def test_switch_currency_endpoint_preserves_custom_business():
    twin, _ = build_twin_from_state(
        answers={"s1_category": ["Home"], "s1_geography": "pan_india", "s5_exact_aov": 1800},
        extracted_text={},
        mode_override=BusinessMode.NEW_IDEA,
    )
    twin.venture_name = "Terracotta Studio"
    twin.idea_summary = "Handcrafted ceramic planters"

    res = client.post(
        "/api/v1/twin/switch-currency",
        json={"twin": twin.model_dump(), "target_currency": "USD", "answers": twin.questionnaire_answers},
    )
    assert res.status_code == 200, res.text
    usd_twin = res.json()["twin"]
    assert usd_twin["venture_name"] == "Terracotta Studio"
    assert usd_twin["idea_summary"] == "Handcrafted ceramic planters"
    assert usd_twin["category"] == "Home"
    assert usd_twin["currency"] == "USD"
    assert usd_twin["average_order_value"]["nominal"] < 500  # rescaled, not left at 1800
    assert usd_twin["average_order_value"]["provenance"] == "FOUNDER_ESTIMATE"


def test_running_store_is_never_asked_for_pre_launch_setup_spend():
    answers: dict = {}
    asked: list[str] = []
    for _ in range(50):
        q = _pick_next_question(answers, CurrencyCode.INR)
        if q is None:
            break
        asked.append(q.question_id)
        if q.question_id == "s1_stage":
            answers[q.question_id] = "already_selling"
        elif q.question_id == "s1_geography":
            answers[q.question_id] = "pan_india"
        else:
            answers[q.question_id] = q.options[0].id if q.options else 1000
    assert "s6_launch_spend" not in asked


def test_digital_products_skip_physical_questions_and_shipping_costs():
    answers: dict = {
        "s1_stage": "just_idea",
        "s1_category": ["Digital"],
        "s1_geography": "pan_india",
        "s1_business_type": "digital_products",
    }
    asked: list[str] = []
    for _ in range(50):
        q = _pick_next_question(answers, CurrencyCode.INR)
        if q is None:
            break
        asked.append(q.question_id)
        answers[q.question_id] = q.options[0].id if q.options else 1000

    assert "s5_packing_capacity" not in asked
    assert "s1_cod_share" not in asked

    twin, _ = build_twin_from_state(answers=answers, extracted_text={})
    assert twin.is_physical is False
    assert twin.forward_shipping_cost == 0.0
    assert twin.cod_ratio == 0.0
    assert twin.startup_costs.initial_inventory == 0.0

    sim = run_full_simulation(twin)
    assert sim.baseline.forward_shipping_total == 0.0
    assert sim.baseline.cod_rto_loss_total == 0.0
    assert sim.baseline.bottleneck_hit is False


def test_stage1_followups_actually_drive_twin_economics():
    # This used "seller_ships" as the baseline, which worked only while that option
    # did nothing: picking it gave the same twin as not answering at all. It now
    # zeroes the operator's forward shipping, because a marketplace whose sellers
    # ship directly arranges no delivery itself. The comparison below is about
    # warehousing earning a volume rate, so it wants the real baseline - a
    # marketplace that has not said how it fulfils.
    self_ship, _ = build_twin_from_state(
        answers={"s1_category": ["Home"], "s1_business_type": "marketplace"},
        extracted_text={},
    )
    hybrid, _ = build_twin_from_state(
        answers={"s1_category": ["Home"], "s1_business_type": "marketplace", "s1_fu_marketplace": "hybrid_warehouse"},
        extracted_text={},
    )
    assert hybrid.fulfillment_model == "hybrid_warehouse"
    assert hybrid.forward_shipping_cost < self_ship.forward_shipping_cost
    assert hybrid.fixed_monthly_bills.nominal > self_ship.fixed_monthly_bills.nominal

    reselling, _ = build_twin_from_state(
        answers={"s1_category": ["Home"], "s1_business_type": "direct_selling", "s1_fu_direct": "reselling"},
        extracted_text={},
    )
    own_mfg, _ = build_twin_from_state(
        answers={"s1_category": ["Home"], "s1_business_type": "direct_selling", "s1_fu_direct": "own_mfg"},
        extracted_text={},
    )
    assert reselling.startup_costs.initial_inventory < own_mfg.startup_costs.initial_inventory


def test_market_crowding_does_not_multiply_founder_stated_cac():
    crowded_stated, _ = build_twin_from_state(
        answers={"s1_category": ["Home"], "s4_market_crowding": "saturated"},
        extracted_text={"customer_acquisition_cost": 400.0},
    )
    assert crowded_stated.customer_acquisition_cost.nominal == 400.0


def test_launch_marketing_test_respects_paid_traffic_share_and_actual_spend():
    no_ads, _ = build_twin_from_state(
        answers={"s1_category": ["Home"], "s6_paid_traffic_share": "no_ads"},
        extracted_text={},
    )
    assert no_ads.startup_costs.launch_marketing_test == 0.0

    # s2_actual_marketing derives CAC before startup_costs runs
    actual_ad_twin, _ = build_twin_from_state(
        answers={
            "s1_category": ["Home"],
            "s2_actual_orders": 200,
            "s2_actual_marketing": 100000,
            "s6_paid_traffic_share": "all_paid",
        },
        extracted_text={},
    )
    assert actual_ad_twin.startup_costs.launch_marketing_test == pytest.approx(
        actual_ad_twin.customer_acquisition_cost.nominal * 30.0, abs=1.0
    )


def test_assumptions_ledger_exposes_all_parameters_and_sources():
    twin, _ = build_twin_from_state(
        answers={"s1_category": ["Home"], "s1_geography": "pan_india"},
        extracted_text={},
    )
    keys = {entry.key for entry in twin.assumptions_ledger}
    for expected in (
        "average_order_value",
        "cogs_percentage",
        "monthly_visitors",
        "site_conversion_rate",
        "customer_acquisition_cost",
        "return_rate",
        "daily_packing_limit",
        "fixed_monthly_bills",
        "forward_shipping_cost",
        "reverse_shipping_cost",
        "cod_ratio",
        "cod_rto_rate",
        "cod_handling_fee",
        "payment_gateway_fee_pct",
        "marketplace_take_rate_pct",
        "paid_traffic_share",
        "repeat_order_share",
        "restock_recovery_prepaid",
        "starting_cash",
        "startup_costs",
    ):
        assert expected in keys, f"Missing {expected} from assumptions_ledger"
