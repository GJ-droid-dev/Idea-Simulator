"""CAC is paid per customer, not per order.

The engine charged `orders_placed * cac` on every order, so a store with a loyal
base paid full acquisition cost to win customers it already had. The benchmark
loader had carried a UCI repeat-purchase figure since the datasets were built
and nothing ever read it.

That field counts CUSTOMERS who ordered more than once (0.6558), not ORDERS that
are repeat. Feeding it straight into the P&L would have cut ad spend by two
thirds and invented a profit, so it is converted to its order-level floor first.
"""

import pytest

from app.engine.benchmark_sql import (
    benchmark_service,
    repeat_order_share_from_customer_rate,
)
from app.engine.calculator import simulate_scenario
from app.models.schemas import (
    BusinessDigitalTwin,
    BusinessMode,
    CurrencyCode,
    ParameterValue,
)
from app.questionnaire.mapper import build_twin_from_state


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
        average_order_value=_pv(1450),
        cogs_percentage=_pv(0.33),
        return_rate=_pv(0.14),
        fixed_monthly_bills=_pv(45000),
    )
    base.update(kw)
    return BusinessDigitalTwin(**base)


# --- the conversion itself -------------------------------------------------


def test_the_customer_rate_is_converted_not_used_raw():
    """The whole point: 0.6558 of customers is 0.396 of orders, at minimum."""
    assert repeat_order_share_from_customer_rate(0.6558) == pytest.approx(0.3961, abs=1e-4)


@pytest.mark.parametrize("p", [0.0, 0.1, 0.25, 0.5, 0.6558, 0.9, 1.0])
def test_the_converted_share_is_always_below_the_customer_rate(p):
    """p/(1+p) <= p for every p in [0, 1], so the floor can never flatter the forecast."""
    assert repeat_order_share_from_customer_rate(p) <= p
    assert 0.0 <= repeat_order_share_from_customer_rate(p) <= 0.5


def test_the_conversion_is_bounded_against_nonsense_input():
    assert repeat_order_share_from_customer_rate(-1.0) == 0.0
    assert repeat_order_share_from_customer_rate(5.0) == 0.5


def test_no_repeat_customers_means_no_conversion():
    assert repeat_order_share_from_customer_rate(0.0) == 0.0


# --- what it does to the P&L ----------------------------------------------


def test_ad_spend_is_charged_only_on_new_customer_orders():
    t = _twin(repeat_order_share=0.40)
    s = simulate_scenario(t, "x", "")
    assert s.new_customer_orders + s.repeat_orders == s.orders_placed
    assert s.ad_spend == pytest.approx(s.orders_placed * 0.60 * 520, rel=1e-6)


def test_a_zero_share_reproduces_the_old_every_order_charge():
    """The default must leave existing forecasts untouched."""
    t = _twin()
    assert t.repeat_order_share == 0.0
    s = simulate_scenario(t, "x", "")
    assert s.ad_spend == pytest.approx(s.orders_placed * 520, rel=1e-6)
    assert s.repeat_orders == 0


def test_repeat_orders_raise_profit_without_touching_revenue():
    none = simulate_scenario(_twin(), "x", "")
    some = simulate_scenario(_twin(repeat_order_share=0.40), "x", "")
    assert some.gross_sales == none.gross_sales
    assert some.orders_shipped == none.orders_shipped
    assert some.ad_spend < none.ad_spend
    assert some.net_monthly_profit > none.net_monthly_profit


def test_unit_contribution_uses_the_same_mix_as_ad_spend():
    """breakeven_orders is derived from unit contribution; the two must not disagree."""
    none = simulate_scenario(_twin(), "x", "")
    some = simulate_scenario(_twin(repeat_order_share=0.40), "x", "")
    assert some.breakeven_orders > 0
    assert none.breakeven_orders > some.breakeven_orders


def test_ad_spend_wasted_past_the_packing_cap_follows_the_same_mix():
    t = _twin(daily_packing_limit=_pv(5), repeat_order_share=0.40)
    s = simulate_scenario(t, "x", "")
    assert s.bottleneck_hit
    assert s.wasted_ad_spend == pytest.approx(s.unfulfilled_orders * 0.60 * 520, rel=1e-6)


def test_the_override_beats_the_twin_value():
    t = _twin(repeat_order_share=0.0)
    s = simulate_scenario(t, "x", "", repeat_share_override=0.40)
    assert s.ad_spend == pytest.approx(s.orders_placed * 0.60 * 520, rel=1e-6)


def test_the_share_is_clamped_inside_the_engine():
    s = simulate_scenario(_twin(), "x", "", repeat_share_override=0.99)
    # Capped at 0.95, so some acquisition cost always remains.
    assert s.ad_spend > 0


# --- how it reaches a real forecast ---------------------------------------


def test_a_launch_plan_is_not_denied_what_the_market_column_is_given():
    """The founder's own column used to be forced to zero repeat buyers while
    the market column beside it was given the category's rate, so a launch plan
    was judged against a benchmark on terms it was not allowed to have.

    Nobody here has said how often customers buy, so the category's rate stands
    in for both - and, being a figure nobody gave, it is marked as ours.
    """
    twin, _ = build_twin_from_state(
        answers={}, extracted_text={}, base_twin=None, mode_override=BusinessMode.NEW_IDEA
    )
    bench_share = benchmark_service.get_benchmarks(twin.category, twin.currency.value)[
        "repeat_order_share"
    ]
    assert bench_share > 0
    assert twin.repeat_order_share == bench_share
    assert "repeat_order_share" in twin.assumed_fields

    from app.engine.calculator import run_full_simulation

    result = run_full_simulation(twin)
    assert result.baseline.repeat_orders > 0
    assert result.market_average.repeat_orders > 0


def test_a_running_store_inherits_the_category_repeat_share():
    twin, _ = build_twin_from_state(
        answers={},
        extracted_text={},
        base_twin=None,
        mode_override=BusinessMode.RUNNING_BUSINESS,
    )
    expected = benchmark_service.get_benchmarks(twin.category, twin.currency.value)[
        "repeat_order_share"
    ]
    assert twin.repeat_order_share == pytest.approx(expected)
    assert twin.repeat_order_share > 0


def test_the_benchmark_exposes_both_figures_distinctly():
    b = benchmark_service.get_benchmarks("Apparel", "INR")
    assert b["repeat_purchase_rate"] == pytest.approx(0.6558)
    assert b["repeat_order_share"] == pytest.approx(0.3961, abs=1e-4)
    assert b["repeat_order_share"] < b["repeat_purchase_rate"]
