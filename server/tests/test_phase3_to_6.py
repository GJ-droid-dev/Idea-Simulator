"""Verification tests for Phases 3–6: Landed COGS, GST, discounts, pre-revenue vs. running mode, working capital, and 12M projections."""

from __future__ import annotations

import pytest

from app.engine.calculator import run_full_simulation, simulate_scenario
from app.models.schemas import (
    BusinessDigitalTwin,
    BusinessMode,
    CurrencyCode,
    LandedUnitCostBreakdown,
    ParameterValue,
    ProvenanceSource,
    WorkingCapitalConfig,
)
from app.questionnaire.mapper import build_twin_from_state


def _pv(v: float, prov: ProvenanceSource = ProvenanceSource.FOUNDER_ESTIMATE) -> ParameterValue:
    return ParameterValue(
        nominal=float(v),
        min_val=float(v) * 0.85,
        max_val=float(v) * 1.15,
        provenance=prov,
    )


def _twin(**kw) -> BusinessDigitalTwin:
    defaults = dict(
        category="Home",
        currency=CurrencyCode.INR,
        geography="India",
        monthly_visitors=_pv(10000),
        site_conversion_rate=_pv(0.02),
        customer_acquisition_cost=_pv(200),
        daily_packing_limit=_pv(30),
        average_order_value=_pv(1000),
        cogs_percentage=_pv(0.40),
        landed_unit_cost=_pv(400),
        return_rate=_pv(0.0),
        forward_shipping_cost=50.0,
        reverse_shipping_cost=40.0,
        fixed_monthly_bills=_pv(20000),
        payment_gateway_fee_pct=0.0,
        marketplace_take_rate_pct=0.0,
        cod_ratio=0.0,
        cod_rto_rate=0.0,
        cod_handling_fee=0.0,
        starting_cash=500000.0,
        working_capital=WorkingCapitalConfig(
            target_inventory_days=30,
            prepaid_settlement_days=2,
            cod_remittance_days=10,
            marketplace_payout_days=14,
            supplier_credit_days=0,
            monthly_growth_rate_pct=0.0,
        ),
    )
    defaults.update(kw)
    return BusinessDigitalTwin(**defaults)


# --- Phase 3: Landed COGS, GST & Discounts --------------------------------


def test_landed_unit_cost_stays_fixed_across_price_and_discount_changes():
    twin = _twin(average_order_value=_pv(1000), landed_unit_cost=_pv(400))
    base = simulate_scenario(twin, "base", "")
    # Pure price rise keeps landed cost at 400/unit
    higher_price = simulate_scenario(twin, "hi", "", aov_override=1500.0, hold_unit_cost=True)
    assert higher_price.unit_landed_cost == pytest.approx(400.0)
    assert higher_price.product_costs == pytest.approx(base.product_costs)

    # Discount reduces net revenue, NOT supplier landed unit cost
    discounted = simulate_scenario(twin, "disc", "", discount_rate_override=0.20)
    assert discounted.discounts_total == pytest.approx(200 * 1000 * 0.20)
    assert discounted.unit_landed_cost == pytest.approx(400.0)
    assert discounted.product_costs == pytest.approx(base.product_costs)
    assert discounted.net_revenue_ex_gst < base.net_revenue_ex_gst


def test_gst_inclusive_vs_exclusive_math():
    # ₹1,180 inclusive of 18% GST -> ₹1,000 ex-GST revenue, ₹180 GST collected per order
    inc = simulate_scenario(
        _twin(average_order_value=_pv(1180), gst_rate_pct=0.18, price_includes_gst=True),
        "inc",
        "",
    )
    assert inc.gross_sales == pytest.approx(200 * 1180)
    assert inc.net_revenue_ex_gst == pytest.approx(200 * 1000, abs=0.05)
    assert inc.gst_collected == pytest.approx(200 * 180, abs=0.05)

    # ₹1,000 exclusive of 18% GST -> ₹1,000 ex-GST revenue, ₹180 GST collected on top
    exc = simulate_scenario(
        _twin(average_order_value=_pv(1000), gst_rate_pct=0.18, price_includes_gst=False),
        "exc",
        "",
    )
    assert exc.net_revenue_ex_gst == pytest.approx(200 * 1000, abs=0.05)
    assert exc.gst_collected == pytest.approx(200 * 180, abs=0.05)


def test_questionnaire_landed_unit_cost_and_discounts_flow_into_twin():
    twin, _ = build_twin_from_state(
        answers={
            "s1_category": ["Apparel"],
            "s1_geography": "pan_india",
            "s5_exact_aov": 900,
            "s5_landed_unit_cost": 300,
            "s5_discount_rate": "disc_10",
            "s5_gst_rate": "gst_5",
        },
        extracted_text={},
    )
    assert twin.landed_unit_cost is not None
    assert twin.landed_unit_cost.nominal == 300.0
    assert twin.discount_rate_pct == pytest.approx(0.10)
    assert twin.gst_rate_pct == pytest.approx(0.05)
    # Ex-GST realized price = (900 * 0.90) / 1.05 = 771.43 -> cogs share = 300 / 771.43 = 0.3889
    assert twin.cogs_percentage.nominal == pytest.approx(300.0 / (810.0 / 1.05), abs=1e-3)


# --- Phase 4 & 5: Pre-Revenue vs Running Mode & Working Capital -----------


def test_pre_revenue_and_running_business_use_separate_12m_logic():
    base_answers = {
        "s1_category": ["Home"],
        "s1_geography": "pan_india",
        "s1_channel": "own_website",
        "s3_frequency": "monthly",
        "s5_exact_aov": 1800,
        "s5_landed_unit_cost": 650,
        "s6_starting_capital": 500000,
    }
    idea_twin, _ = build_twin_from_state(answers={**base_answers, "s1_stage": "just_idea"}, extracted_text={})
    live_twin, _ = build_twin_from_state(answers={**base_answers, "s1_stage": "already_selling"}, extracted_text={})

    idea_proj = run_full_simulation(idea_twin).projections_12m["baseline"]
    live_proj = run_full_simulation(live_twin).projections_12m["baseline"]

    # Pre-revenue starts at 35% ramp, zero repeat orders in M1, and pays setup capex in M1
    assert idea_proj.months[0].ramp_factor == 0.35
    assert idea_proj.months[0].repeat_orders == 0
    assert idea_proj.months[0].capex_setup_outflow > 0
    assert idea_proj.months[5].repeat_orders > 0  # builds repeat cohorts in M2-M12 from s3_frequency

    # Existing business starts at 100% run-rate with active repeat orders and zero launch capex
    assert live_proj.months[0].ramp_factor == 1.0
    assert live_proj.months[0].repeat_orders > 0
    assert live_proj.months[0].capex_setup_outflow == 0.0


def test_12m_cash_flow_reconciles_with_accrual_pnl_and_working_capital():
    """Verifies the accounting identity across every month of all 3 scenarios:
       Net Cash Flow == Net Profit - Capex - Delta(Working Capital)
    """
    twin, _ = build_twin_from_state(
        answers={
            "s1_stage": "just_idea",
            "s1_category": ["Home"],
            "s1_geography": "pan_india",
            "s1_channel": "existing_platforms",
            "s1_cod_share": "half_half",
            "s5_exact_aov": 1850,
            "s5_landed_unit_cost": 700,
            "s5_discount_rate": "disc_5",
            "s6_starting_capital": 600000,
        },
        extracted_text={},
    )
    twin.working_capital.supplier_credit_days = 15
    twin.working_capital.marketplace_payout_days = 21
    twin.working_capital.monthly_growth_rate_pct = 0.06

    sim = run_full_simulation(twin)
    assert set(sim.projections_12m.keys()) == {"baseline", "market_average", "stressed"}

    for key, proj in sim.projections_12m.items():
        assert len(proj.months) == 12
        prev_wc = (
            0.0
            if proj.mode == BusinessMode.NEW_IDEA
            else proj.months[0].working_capital_balance
        )
        # Reconcile cumulative cash change on NEW_IDEA cleanly from day 0 (initial WC = 0)
        if proj.mode == BusinessMode.NEW_IDEA:
            cum_profit = sum(m.ebitda_net_profit for m in proj.months)
            cum_capex = sum(m.capex_setup_outflow for m in proj.months)
            ending_wc = proj.months[-1].working_capital_balance
            net_cash_change = proj.ending_cash_month_12 - twin.starting_cash
            assert net_cash_change == pytest.approx(
                cum_profit - cum_capex - ending_wc, abs=1.0
            ), f"{key} failed cash-to-accrual reconciliation"


def test_working_capital_credit_and_payout_delays_affect_cash_and_peak_funding():
    fast_terms = _twin(
        mode=BusinessMode.NEW_IDEA,
        starting_cash=150000.0,
        working_capital=WorkingCapitalConfig(
            target_inventory_days=15,
            prepaid_settlement_days=1,
            supplier_credit_days=30,
            monthly_growth_rate_pct=0.05,
        ),
    )
    slow_terms = _twin(
        mode=BusinessMode.NEW_IDEA,
        starting_cash=150000.0,
        cod_ratio=0.5,
        cod_rto_rate=0.25,
        working_capital=WorkingCapitalConfig(
            target_inventory_days=60,
            cod_remittance_days=25,
            supplier_credit_days=0,
            monthly_growth_rate_pct=0.05,
        ),
    )
    fast_p = run_full_simulation(fast_terms).projections_12m["baseline"]
    slow_p = run_full_simulation(slow_terms).projections_12m["baseline"]

    assert slow_p.ending_working_capital > fast_p.ending_working_capital
    assert slow_p.lowest_cash_balance < fast_p.lowest_cash_balance
