"""Returned stock that goes back on the shelf is inventory, not an expense.

The engine removed a returned order's revenue in full and then charged its
product cost anyway, so one failed sale was paid for twice. Nothing was ever
restocked - on apparel that wrote off about a quarter of all product cost.

A customer return and a refused COD parcel are different events: the first was
opened and handled, the second comes back sealed. They carry separate rates, and
the rates are category-specific because hygiene rules and perishability decide
what can be resold at all.
"""

import pytest

from app.engine.benchmark_sql import RESTOCK_RECOVERY, benchmark_service
from app.engine.calculator import run_full_simulation, simulate_scenario
from app.models.schemas import (
    BusinessDigitalTwin,
    BusinessMode,
    CurrencyCode,
    ParameterValue,
)
from app.questionnaire.mapper import build_twin_from_state

AOV = 1450.0
COGS = 0.33
UNIT_COST = AOV * COGS


def _pv(v: float) -> ParameterValue:
    return ParameterValue(nominal=float(v), min_val=float(v) * 0.7, max_val=float(v) * 1.3)


def _twin(**kw) -> BusinessDigitalTwin:
    base = dict(
        category="Apparel",
        currency=CurrencyCode.INR,
        monthly_visitors=_pv(25000),
        site_conversion_rate=_pv(0.022),
        customer_acquisition_cost=_pv(520),
        daily_packing_limit=_pv(40),
        average_order_value=_pv(AOV),
        cogs_percentage=_pv(COGS),
        return_rate=_pv(0.20),
        fixed_monthly_bills=_pv(45000),
    )
    base.update(kw)
    return BusinessDigitalTwin(**base)


# --- the write-off, and stopping it ---------------------------------------


def test_by_default_returned_stock_is_still_written_off():
    """The defaults must not quietly change an existing forecast."""
    t = _twin()
    assert t.restock_recovery_prepaid == 0.0
    assert t.restock_recovery_rto == 0.0
    s = simulate_scenario(t, "x", "")
    assert s.returned_stock_recovered == 0.0
    assert s.product_costs == pytest.approx(s.orders_shipped * UNIT_COST, rel=1e-6)


def test_recovering_prepaid_returns_credits_exactly_their_product_cost():
    t = _twin(cod_ratio=0.0, restock_recovery_prepaid=0.70)
    s = simulate_scenario(t, "x", "")
    returned = s.orders_shipped * 0.20
    assert s.returned_stock_recovered == pytest.approx(returned * UNIT_COST * 0.70, rel=1e-3)
    assert s.product_costs == pytest.approx(
        s.orders_shipped * UNIT_COST - s.returned_stock_recovered, rel=1e-6
    )


def test_the_two_rates_apply_to_their_own_return_type():
    """A sealed RTO parcel must not be credited at the opened-return rate."""
    prepaid_only = simulate_scenario(
        _twin(cod_ratio=0.0, restock_recovery_prepaid=0.90, restock_recovery_rto=0.0), "x", ""
    )
    rto_only = simulate_scenario(
        _twin(cod_ratio=1.0, restock_recovery_prepaid=0.90, restock_recovery_rto=0.0), "x", ""
    )
    assert prepaid_only.returned_stock_recovered > 0
    assert rto_only.returned_stock_recovered == 0.0


def test_recovery_raises_profit_without_inventing_revenue():
    none = simulate_scenario(_twin(), "x", "")
    some = simulate_scenario(_twin(restock_recovery_prepaid=0.70, restock_recovery_rto=0.92), "x", "")
    assert some.gross_sales == none.gross_sales
    assert some.money_lost_to_returns == none.money_lost_to_returns
    assert some.product_costs < none.product_costs
    assert some.net_monthly_profit > none.net_monthly_profit


def test_full_recovery_still_leaves_the_sale_lost():
    """Restocking recovers the unit, never the order. Revenue stays gone."""
    s = simulate_scenario(_twin(restock_recovery_prepaid=1.0, restock_recovery_rto=1.0), "x", "")
    assert s.money_lost_to_returns > 0
    assert s.actual_sales_kept < s.gross_sales


def test_product_costs_never_go_negative():
    s = simulate_scenario(
        _twin(return_rate=_pv(0.9), cod_ratio=0.0, restock_recovery_prepaid=1.0), "x", ""
    )
    assert s.product_costs >= 0.0


def test_no_returns_means_nothing_to_recover():
    s = simulate_scenario(
        _twin(return_rate=_pv(0.0), cod_ratio=0.0, restock_recovery_prepaid=1.0), "x", ""
    )
    assert s.returned_stock_recovered == 0.0


def test_the_overrides_beat_the_twin_values():
    t = _twin(cod_ratio=0.0, restock_recovery_prepaid=0.0)
    s = simulate_scenario(t, "x", "", restock_prepaid_override=0.70)
    assert s.returned_stock_recovered > 0


# --- the category table ---------------------------------------------------


@pytest.mark.parametrize("category", sorted(RESTOCK_RECOVERY))
def test_a_refused_parcel_always_recovers_at_least_as_much_as_an_opened_return(category):
    rates = RESTOCK_RECOVERY[category]
    assert rates["rto"] >= rates["prepaid"]
    assert 0.0 <= rates["prepaid"] <= 1.0
    assert 0.0 <= rates["rto"] <= 1.0


def test_categories_that_cannot_resell_are_modelled_as_such():
    assert RESTOCK_RECOVERY["Food"]["prepaid"] == 0.0  # perishable
    assert RESTOCK_RECOVERY["Beauty"]["prepaid"] < 0.25  # hygiene
    assert RESTOCK_RECOVERY["Apparel"]["prepaid"] > 0.5


@pytest.mark.parametrize("currency", ("INR", "USD"))
@pytest.mark.parametrize("category", sorted(RESTOCK_RECOVERY))
def test_every_benchmark_carries_both_rates(category, currency):
    b = benchmark_service.get_benchmarks(category, currency)
    assert b["restock_recovery_prepaid"] == RESTOCK_RECOVERY[category]["prepaid"]
    assert b["restock_recovery_rto"] == RESTOCK_RECOVERY[category]["rto"]


# --- how it reaches a real forecast ---------------------------------------


@pytest.mark.parametrize("mode", (BusinessMode.NEW_IDEA, BusinessMode.RUNNING_BUSINESS))
def test_both_modes_inherit_the_category_rates(mode):
    """Restocking is physical: a launch plan restocks just as a running store does."""
    twin, _ = build_twin_from_state(
        answers={}, extracted_text={}, base_twin=None, mode_override=mode
    )
    b = benchmark_service.get_benchmarks(twin.category, twin.currency.value)
    assert twin.restock_recovery_prepaid == pytest.approx(b["restock_recovery_prepaid"])
    assert twin.restock_recovery_rto == pytest.approx(b["restock_recovery_rto"])


def test_the_cash_leaks_line_nets_off_recovered_stock():
    """The founder-facing summary must not call inventory they still own 'drained'."""
    twin, _ = build_twin_from_state(
        answers={}, extracted_text={}, base_twin=None, mode_override=BusinessMode.NEW_IDEA
    )
    result = run_full_simulation(twin)
    assert result.baseline.returned_stock_recovered > 0
    gross_leak = (
        result.baseline.money_lost_to_returns
        + result.baseline.return_handling_total
        + result.baseline.cod_rto_loss_total
    )
    # The summary quotes the net figure, so the gross one must not appear in it.
    assert f"{gross_leak:,.0f}" not in result.plain_summary.cash_leaks_summary
