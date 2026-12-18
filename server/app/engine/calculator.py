"""Deterministic zero-hallucination simulation, sensitivity, reality-check, and delta engine."""

from __future__ import annotations

import copy
import math
from typing import Any, Dict, List

from app.engine.assumptions import build_assumptions_ledger
from app.engine.benchmark_sql import benchmark_service
from app.engine.projections import project_all_scenarios_12m
from app.engine.unit_economics import compute_month_economics
from app.questionnaire.catalog import category_label
from app.models.schemas import (
    BreakevenPath,
    BusinessDigitalTwin,
    BusinessMode,
    CurrencyCode,
    ObservationDeltaRow,
    ObservationInput,
    ObservationResponse,
    ProvenanceSource,
    RealityCheckAlert,
    ScenarioMetrics,
    SensitivityLever,
    SimpleFindingsSummary,
    SimulationResponse,
    ValidationExperiment,
)


def _group_indian(whole: str) -> str:
    """Groups digits the Indian way: last three, then pairs. 500000 -> 5,00,000."""
    if len(whole) <= 3:
        return whole
    head, tail = whole[:-3], whole[-3:]
    parts: list[str] = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    if head:
        parts.insert(0, head)
    return ",".join(parts) + "," + tail


def _fmt_money(amount: float, currency: CurrencyCode) -> str:
    is_inr = currency == CurrencyCode.INR
    symbol = "₹" if is_inr else "$"
    sign = "-" if amount < 0 else ""
    abs_val = abs(amount)
    if abs_val >= 1000:
        if is_inr:
            return f"{sign}{symbol}{_group_indian(f'{abs_val:.0f}')}"
        return f"{sign}{symbol}{abs_val:,.0f}"
    return f"{sign}{symbol}{abs_val:,.2f}"


def simulate_scenario(
    twin: BusinessDigitalTwin,
    scenario_name: str,
    subtitle: str,
    visitors_override: float | None = None,
    cvr_override: float | None = None,
    cac_override: float | None = None,
    return_rate_override: float | None = None,
    aov_override: float | None = None,
    # Whether a changed order value is a price rise on the same goods (unit cost does
    # not move) or a bigger basket (it does). See the note where cogs_pct is set.
    hold_unit_cost: bool = False,
    cogs_pct_override: float | None = None,
    packing_limit_override: float | None = None,
    bills_override: float | None = None,
    repeat_share_override: float | None = None,
    restock_prepaid_override: float | None = None,
    restock_rto_override: float | None = None,
    cost_stress_mult: float = 1.0,
    gst_rate_override: float | None = None,
    discount_rate_override: float | None = None,
    prepaid_discount_override: float | None = None,
) -> ScenarioMetrics:
    """Runs pure deterministic multiplicative P&L, capacity gate, and COD-RTO losses."""
    return compute_month_economics(
        twin=twin,
        scenario_name=scenario_name,
        subtitle=subtitle,
        visitors_override=visitors_override,
        cvr_override=cvr_override,
        cac_override=cac_override,
        return_rate_override=return_rate_override,
        aov_override=aov_override,
        hold_unit_cost=hold_unit_cost,
        cogs_pct_override=cogs_pct_override,
        packing_limit_override=packing_limit_override,
        bills_override=bills_override,
        repeat_share_override=repeat_share_override,
        restock_prepaid_override=restock_prepaid_override,
        restock_rto_override=restock_rto_override,
        cost_stress_mult=cost_stress_mult,
        gst_rate_override=gst_rate_override,
        discount_rate_override=discount_rate_override,
        prepaid_discount_override=prepaid_discount_override,
    ).metrics


def compute_sensitivity_levers(twin: BusinessDigitalTwin, base: ScenarioMetrics) -> List[SensitivityLever]:
    """Computes +10% improvement impact across the 4 primary e-commerce profit levers."""
    curr = twin.currency
    levers_raw = []

    # 1. Cut Returns by 20% relative (never clamp upward when rate is already <= 2.5%)
    ret_curr = max(0.0, twin.return_rate.nominal)
    ret_new = round(ret_curr * 0.80, 4)
    s_ret = simulate_scenario(twin, "ret", "", return_rate_override=ret_new)
    levers_raw.append(
        SensitivityLever(
            id="return_rate",
            label="Cut Returns by 20%",
            description="Saves return shipping & keeps inventory sellable",
            extra_monthly_cash=round(max(0.0, s_ret.net_monthly_profit - base.net_monthly_profit), 2),
            profit_boost_pct=0.0,
            current_value_display=f"{ret_curr * 100:.1f}%",
            improved_value_display=f"{ret_new * 100:.1f}%",
        )
    )

    # 2. Lower Ad Cost (CAC) by 10%
    cac_new = twin.customer_acquisition_cost.nominal * 0.90
    s_cac = simulate_scenario(twin, "cac", "", cac_override=cac_new)
    levers_raw.append(
        SensitivityLever(
            id="cac",
            label="Lower Marketing Costs by 10%",
            description="Better ad creative & lower cost per click",
            extra_monthly_cash=round(max(0.0, s_cac.net_monthly_profit - base.net_monthly_profit), 2),
            profit_boost_pct=0.0,
            current_value_display=_fmt_money(twin.customer_acquisition_cost.nominal, curr),
            improved_value_display=_fmt_money(cac_new, curr),
        )
    )

    # 3. Improve Conversion Rate by +10%
    cvr_new = twin.site_conversion_rate.nominal * 1.10
    s_cvr = simulate_scenario(twin, "cvr", "", cvr_override=cvr_new)
    levers_raw.append(
        SensitivityLever(
            id="cvr",
            label="Get More Visitors to Buy (+10%)",
            description="Clearer product pages & faster checkout",
            extra_monthly_cash=round(max(0.0, s_cvr.net_monthly_profit - base.net_monthly_profit), 2),
            profit_boost_pct=0.0,
            current_value_display=f"{twin.site_conversion_rate.nominal * 100:.2f}%",
            improved_value_display=f"{cvr_new * 100:.2f}%",
        )
    )

    # 4. Increase Average Order Size (AOV) by +10%
    aov_new = twin.average_order_value.nominal * 1.10
    s_aov = simulate_scenario(twin, "aov", "", aov_override=aov_new)
    levers_raw.append(
        SensitivityLever(
            id="aov",
            label="Increase Order Size by 10%",
            description="Product bundles & checkout upsells",
            extra_monthly_cash=round(max(0.0, s_aov.net_monthly_profit - base.net_monthly_profit), 2),
            profit_boost_pct=0.0,
            current_value_display=_fmt_money(twin.average_order_value.nominal, curr),
            improved_value_display=_fmt_money(aov_new, curr),
        )
    )

    levers_raw.sort(key=lambda x: x.extra_monthly_cash, reverse=True)
    top_cash = levers_raw[0].extra_monthly_cash if levers_raw and levers_raw[0].extra_monthly_cash > 0 else 1.0
    for lv in levers_raw:
        lv.profit_boost_pct = round((lv.extra_monthly_cash / top_cash) * 100.0, 1)
    return levers_raw


def build_reality_checks(
    twin: BusinessDigitalTwin, bench: Dict[str, Any], baseline: ScenarioMetrics
) -> List[RealityCheckAlert]:
    """Generates benchmark sanity checks, packing bottleneck warnings, and questionnaire risk flags."""
    alerts: List[RealityCheckAlert] = []
    curr = twin.currency

    # 1. CAC vs Benchmark
    bench_cac = bench["customer_acquisition_cost"]
    if twin.customer_acquisition_cost.nominal < bench_cac * 0.55:
        alerts.append(
            RealityCheckAlert(
                alert_id="CAC_TOO_LOW",
                severity="CRITICAL_CONTRADICTION",
                title="Your Marketing Cost Looks Too Low",
                message=(
                    f"You entered {_fmt_money(twin.customer_acquisition_cost.nominal, curr)} to get a customer, "
                    f"but real {category_label(twin.category)} stores pay {_fmt_money(bench_cac, curr)} on average "
                    f"(typically {_fmt_money(bench['cac_min'], curr)}–{_fmt_money(bench['cac_max'], curr)})."
                ),
                your_value=_fmt_money(twin.customer_acquisition_cost.nominal, curr),
                market_average=_fmt_money(bench_cac, curr),
                recommended_action_label=f"Use Real Market Average ({_fmt_money(bench_cac, curr)})",
                suggested_field="customer_acquisition_cost",
                suggested_value=bench_cac,
                citation=bench.get("sample_size"),
            )
        )

    # 2. Return Rate vs Benchmark (and India COD/RTO)
    bench_ret = bench["return_rate"]
    if twin.cod_ratio >= 0.30 and twin.return_rate.nominal < 0.15:
        alerts.append(
            RealityCheckAlert(
                alert_id="IND_LOG_001",
                severity="CRITICAL_CONTRADICTION",
                title="COD Return-to-Origin (RTO) Risk Ignored",
                message=(
                    f"With {int(twin.cod_ratio * 100)}% Cash-on-Delivery orders in India, "
                    "Bain 2025 benchmarks show 22%–38% COD RTO cancellations—not under 15%."
                ),
                your_value=f"{twin.return_rate.nominal * 100:.1f}%",
                market_average=f"{bench_ret * 100:.1f}% + 28% COD RTO",
                recommended_action_label=f"Use Category Average ({bench_ret * 100:.1f}%)",
                suggested_field="return_rate",
                suggested_value=bench_ret,
                citation="Bain & Company: How India Shops Online 2025",
            )
        )
    elif twin.return_rate.nominal < bench_ret * 0.65:
        alerts.append(
            RealityCheckAlert(
                alert_id="RETURN_RATE_OPTIMISTIC",
                severity="PLAUSIBILITY_WARNING",
                title="Return Rate May Be Optimistic",
                message=(
                    f"Your return rate ({twin.return_rate.nominal * 100:.1f}%) is well below the "
                    f"{category_label(twin.category)} market average of {bench_ret * 100:.1f}%."
                ),
                your_value=f"{twin.return_rate.nominal * 100:.1f}%",
                market_average=f"{bench_ret * 100:.1f}%",
                recommended_action_label=f"Use Market Average ({bench_ret * 100:.1f}%)",
                suggested_field="return_rate",
                suggested_value=bench_ret,
                citation=bench.get("sample_size"),
            )
        )

    # 3. Packing Cap Bottleneck
    if baseline.bottleneck_hit:
        alerts.append(
            RealityCheckAlert(
                alert_id="PACKING_CAP_BOTTLENECK",
                severity="OPERATIONAL_FRICTION",
                title="Warehouse Packing Limit Reached",
                message=(
                    f"Demand is {baseline.orders_placed} orders/mo, but your team can only pack "
                    f"{baseline.packing_cap_monthly} boxes/mo. Spending on ads past capacity wastes "
                    f"{_fmt_money(baseline.wasted_ad_spend, curr)}/mo."
                ),
                your_value=f"{baseline.packing_cap_monthly} boxes/mo",
                market_average=f"{baseline.orders_placed} demand",
                recommended_action_label=f"Scale Packing Cap to {max(30, int(baseline.orders_placed / 28))}/day",
                suggested_field="daily_packing_limit",
                suggested_value=float(max(30, int(baseline.orders_placed / 28))),
            )
        )

    # 4b. How long the market lasts at the rate this month acquires customers.
    # The forecast models one month and repeats it, which quietly assumes there is
    # always another customer to win. When a founder has told us roughly how many
    # exist, that assumption is checkable: a niche of 10,000 cannot feed 300 new
    # customers a month for long, and a founder should hear that from us before the
    # eleventh month tells them instead. This changes no number in the forecast -
    # a month that works still works - it says how many times the month can repeat.
    if twin.market_size_estimate and twin.market_size_estimate > 0:
        new_per_month = (
            twin.monthly_visitors.nominal
            * twin.site_conversion_rate.nominal
            * (1.0 - min(0.95, max(0.0, twin.repeat_order_share)))
        )
        if new_per_month >= 1.0:
            months_of_market = twin.market_size_estimate / new_per_month
            if months_of_market < 12:
                alerts.append(
                    RealityCheckAlert(
                        alert_id="Q_MARKET_EXHAUSTED",
                        severity="PLAUSIBILITY_WARNING",
                        title="This Forecast Runs Out of Customers",
                        message=(
                            f"At {new_per_month:,.0f} new customers a month you would have reached "
                            f"everyone in a market of {twin.market_size_estimate:,.0f} in about "
                            f"{months_of_market:.0f} months. The forecast repeats this month "
                            "indefinitely, so treat anything past that as needing a second market "
                            "or more repeat business."
                        ),
                    )
                )
            elif months_of_market < 30:
                alerts.append(
                    RealityCheckAlert(
                        alert_id="Q_MARKET_FINITE",
                        severity="INFO",
                        title="Your Market Is About Two Years Deep",
                        message=(
                            f"{new_per_month:,.0f} new customers a month against a market of "
                            f"{twin.market_size_estimate:,.0f} is roughly {months_of_market:.0f} "
                            "months of growth before repeat business has to carry the business."
                        ),
                    )
                )

    # 4. Qualitative risk flags from Dynamic Questionnaire
    for flag in twin.qualitative_risk_flags:
        if flag == "UNVALIDATED_DEMAND":
            alerts.append(
                RealityCheckAlert(
                    alert_id="Q_UNVALIDATED_DEMAND",
                    severity="PLAUSIBILITY_WARNING",
                    title="Market Demand Not Yet Validated",
                    message="You indicated no customer interviews or pre-orders yet. Validate willingness-to-pay before buying bulk inventory.",
                )
            )
        elif flag == "PRICE_ONLY_MOAT":
            alerts.append(
                RealityCheckAlert(
                    alert_id="Q_PRICE_ONLY",
                    severity="PLAUSIBILITY_WARNING",
                    title="Price-Only Differentiation Risk",
                    message="Competing solely on lower price compresses gross margins when marketing costs rise.",
                )
            )
        elif flag == "QCOMMERCE_SLA_THREAT":
            alerts.append(
                RealityCheckAlert(
                    alert_id="IND_MKT_002",
                    severity="OPERATIONAL_FRICTION",
                    title="Quick Commerce 10-Min Delivery Friction",
                    message="Low-AOV impulse items in Indian metros face 25%–35% cannibalization from Blinkit/Zepto unless bundled.",
                    citation="MerchantSpring 2025 India E-Commerce Report",
                )
            )
        elif flag == "SATURATED_MARKET":
            alerts.append(
                RealityCheckAlert(
                    alert_id="Q_SATURATED_MARKET",
                    severity="PLAUSIBILITY_WARNING",
                    title="A Crowded Market Costs More Per Customer",
                    message=(
                        "You are bidding for attention against established players in the same "
                        f"ad auction, so the forecast charges about {twin.customer_acquisition_cost.nominal:,.0f} "
                        "per customer rather than the category average. Winning on something "
                        "other than ads matters more here than anywhere else."
                    ),
                )
            )
        elif flag == "MARKETPLACE_TAKE_RATE":
            alerts.append(
                RealityCheckAlert(
                    alert_id="IND_CHL_004",
                    severity="INFO",
                    title="Marketplace Commission Factored In",
                    message="25% Amazon/Flipkart take-rate is included in fees. Consider ONDC (8%) or Own Website (2.9%) to protect margin.",
                    citation="IBEF / IJSERM E-Commerce Report",
                )
            )

    if not alerts:
        alerts.append(
            RealityCheckAlert(
                alert_id="ALL_ALIGNED",
                severity="INFO",
                title="Assumptions Align With 2024–2025 Benchmarks",
                message=f"Your numbers sit within normal {category_label(twin.category)} ranges ({bench.get('sample_size')}).",
            )
        )

    return alerts


def build_experiments(
    twin: BusinessDigitalTwin, levers: List[SensitivityLever], baseline: ScenarioMetrics
) -> tuple[ValidationExperiment, List[ValidationExperiment]]:
    """Builds prioritized validation experiments adapted to New Idea vs. Running Business."""
    curr = twin.currency
    is_new = twin.mode == BusinessMode.NEW_IDEA
    top_lever = levers[0]

    # Pre-launch prioritizes validating unverified demand or top risk before spending capital
    if is_new:
        if "UNVALIDATED_DEMAND" in twin.qualitative_risk_flags:
            primary = ValidationExperiment(
                priority=1,
                title="Take pre-orders before you buy any stock",
                badge="TEST THIS FIRST",
                assumption_tested="Will people actually pay your price?",
                method="Put up a one-page site with a refundable ₹199 / $10 pre-order, and spend a little on ads pointing at it.",
                test_cost=50.0 if curr == CurrencyCode.USD else 3000.0,
                expected_monthly_savings=round(twin.startup_costs.initial_inventory, 2),
                pass_fail_threshold="At least 2 in every 100 visitors try to buy, and each one costs no more than most sellers pay.",
                time_to_payback="A week — before you spend on stock",
            )
        elif twin.cod_ratio >= 0.30:
            primary = ValidationExperiment(
                priority=1,
                title="Confirm orders on WhatsApp, and reward paying upfront",
                badge="TEST THIS FIRST",
                assumption_tested="Can you keep cash-on-delivery orders from coming back?",
                method="Confirm every order on WhatsApp, and give 5% off for paying by UPI. Do it for your first 50 orders.",
                test_cost=25.0 if curr == CurrencyCode.USD else 1500.0,
                expected_monthly_savings=round(top_lever.extra_monthly_cash, 2),
                pass_fail_threshold="At least 65 in every 100 orders paid upfront, or under 14 in 100 coming back.",
                time_to_payback="Your first 50 orders",
            )
        else:
            primary = ValidationExperiment(
                priority=1,
                title="Sell a small batch before you make a big one",
                badge="TEST THIS FIRST",
                assumption_tested=f"Can you hold {top_lever.label.lower()} at {top_lever.improved_value_display} from day one?",
                method="Sell 50 units first, with a three-question quiz at checkout, before you spend on marketing.",
                test_cost=99.0 if curr == CurrencyCode.USD else 2500.0,
                expected_monthly_savings=round(top_lever.extra_monthly_cash, 2),
                pass_fail_threshold=f"{top_lever.label} reaches {top_lever.improved_value_display}.",
                time_to_payback="Two weeks",
            )
    else:
        # Running Business -> Quick Win turnaround test
        if top_lever.id == "return_rate":
            primary = ValidationExperiment(
                priority=1,
                title="Add a Sizing & Fit Quiz",
                badge="START HERE",
                assumption_tested=f"Will asking about size before they buy bring returns down from {top_lever.current_value_display} to {top_lever.improved_value_display}?",
                method="Put a three-question size helper on your product pages, and leave it there for 200 orders.",
                test_cost=99.0 if curr == CurrencyCode.USD else 2999.0,
                expected_monthly_savings=round(top_lever.extra_monthly_cash, 2),
                pass_fail_threshold=f"Returns fall to {top_lever.improved_value_display} or lower across those 200 orders.",
                time_to_payback="Under a day of trading",
            )
        else:
            primary = ValidationExperiment(
                priority=1,
                title=f"2-Week Sprint: {top_lever.label}",
                badge="START HERE",
                assumption_tested=f"Can you move {top_lever.label.lower()} from {top_lever.current_value_display} to {top_lever.improved_value_display}?",
                method=f"Change one thing for two weeks and watch what happens: {top_lever.description}.",
                test_cost=150.0 if curr == CurrencyCode.USD else 5000.0,
                expected_monthly_savings=round(top_lever.extra_monthly_cash, 2),
                pass_fail_threshold=f"{top_lever.label} reaches {top_lever.improved_value_display}.",
                time_to_payback="Five days",
            )

    secondary = [
        ValidationExperiment(
            priority=2,
            title="Shoot four new ads and keep the one that works",
            badge="MARKETING",
            assumption_tested="Will fresh creator-style videos cut what you pay to win a customer by a tenth?",
            method="Run four short videos against each other on a small daily budget, then put everything behind the winner.",
            test_cost=250.0 if curr == CurrencyCode.USD else 8000.0,
            expected_monthly_savings=round(levers[1].extra_monthly_cash if len(levers) > 1 else 1200.0, 2),
            pass_fail_threshold="What you pay to win a customer falls at least 10% inside a week.",
            time_to_payback="A week",
        )
    ]
    return primary, secondary


def build_plain_summary(
    twin: BusinessDigitalTwin,
    baseline: ScenarioMetrics,
    market_average: ScenarioMetrics,
    levers: List[SensitivityLever],
    primary_exp: ValidationExperiment,
    bench: Dict[str, Any] | None = None,
) -> SimpleFindingsSummary:
    """Builds plain-English 3-page findings, improvement suggestions, and next steps tailored to business state."""
    curr = twin.currency
    is_new = twin.mode == BusinessMode.NEW_IDEA

    # Business state label
    if is_new:
        if baseline.is_profitable and market_average.is_profitable:
            state_label = "New Idea · Strong Launch Economics"
        elif baseline.is_profitable and not market_average.is_profitable:
            state_label = "New Idea · Risky vs. Market Averages"
        else:
            state_label = "New Idea · Needs Margin & Cost Tuning"
    else:
        if baseline.is_profitable and not baseline.bottleneck_hit:
            state_label = "Existing Business · Profitable & Ready to Scale"
        elif baseline.is_profitable and baseline.bottleneck_hit:
            state_label = "Existing Business · Profitable but Capacity-Capped"
        else:
            state_label = "Existing Business · Losing Cash (Turnaround Needed)"

    # 1. Profit Forecast summary
    runway_str = "self-funded" if market_average.cash_runway_months >= 999 else f"{market_average.cash_runway_months} months runway"
    if is_new:
        be_str = f"needs {baseline.breakeven_orders} orders/mo to break even" if baseline.breakeven_orders > 0 else "currently has negative unit margin"
        pf_summary = (
            f"Your launch plan projects {_fmt_money(baseline.net_monthly_profit, curr)}/mo ({be_str}). "
            f"At real 2024–25 market averages, profit is {_fmt_money(market_average.net_monthly_profit, curr)}/mo ({runway_str})."
        )
    else:
        pf_summary = (
            f"Your store currently nets {_fmt_money(baseline.net_monthly_profit, curr)}/mo across {baseline.orders_shipped} shipped orders. "
            f"Peer market averages sit at {_fmt_money(market_average.net_monthly_profit, curr)}/mo ({runway_str})."
        )

    # 2. Cash Leaks summary
    # Net of stock that came back saleable, so the figure matches the P&L rather than
    # counting inventory the business still owns as money gone.
    return_leak = max(
        0.0,
        baseline.money_lost_to_returns
        + baseline.return_handling_total
        + baseline.cod_rto_loss_total
        - baseline.returned_stock_recovered,
    )
    leaks_parts = [
        f"Returns & RTO drain {_fmt_money(return_leak, curr)}/mo",
        f"ads cost {_fmt_money(baseline.ad_spend, curr)}/mo",
    ]
    if baseline.bottleneck_hit:
        leaks_parts.append(f"and your {baseline.packing_cap_monthly}-box packing limit wastes {_fmt_money(baseline.wasted_ad_spend, curr)}/mo on unshippable orders")
    cl_summary = f"Out of {_fmt_money(baseline.gross_sales, curr)} in monthly sales, " + ", ".join(leaks_parts) + "."

    # 3. What to Fix summary
    top_lever = levers[0]
    wtf_summary = (
        f"Biggest lever: {top_lever.label} (saves +{_fmt_money(top_lever.extra_monthly_cash, curr)}/mo). "
        f"First test: {primary_exp.title} (cost: {_fmt_money(primary_exp.test_cost, curr)})."
    )

    # Tailored Improvement Suggestions
    suggestions: List[str] = []
    if twin.return_rate.nominal >= 0.15:
        suggestions.append(
            f"Lower your {twin.return_rate.nominal * 100:.1f}% return rate with sizing guides, clearer product photos, or quality checks."
        )
    if twin.cod_ratio >= 0.30:
        suggestions.append(
            "Give 5% off for paying by UPI, and confirm every cash-on-delivery order on WhatsApp, so fewer parcels come back."
        )
    if baseline.bottleneck_hit:
        suggestions.append(
            f"Pause extra marketing spend or expand daily packing capacity above {int(twin.daily_packing_limit.nominal)} boxes/day before scaling traffic."
        )
    bench_cac = float(bench["customer_acquisition_cost"]) if bench else (
        market_average.ad_spend / max(1, market_average.new_customer_orders or market_average.orders_placed)
    )
    if twin.customer_acquisition_cost.nominal > bench_cac:
        suggestions.append("Shoot fresh ads, or sell in two-packs so each order is worth more, so that marketing pays for itself.")
    if not suggestions:
        suggestions.append(f"Focus on {top_lever.label.lower()} ({top_lever.current_value_display} → {top_lever.improved_value_display}) to add +{_fmt_money(top_lever.extra_monthly_cash, curr)}/mo.")

    # Tailored Next Action Steps
    if is_new:
        next_steps = [
            f"Start with one test: {primary_exp.title.lower()}.",
            "Check what you keep on one order against the market average, on Profit Forecast, before you buy stock in bulk.",
            "Save the report below, so you have today's numbers to compare against later.",
        ]
    else:
        next_steps = [
            f"Start with one change: {primary_exp.title.lower()} (worth about +{_fmt_money(primary_exp.expected_monthly_savings, curr)} a month).",
            "If you cannot pack what you already sell, stop paying for more traffic until you can.",
            "Come back in two weeks with your real numbers, and see what actually moved.",
        ]

    return SimpleFindingsSummary(
        business_state_label=state_label,
        profit_forecast_summary=pf_summary,
        cash_leaks_summary=cl_summary,
        what_to_fix_summary=wtf_summary,
        improvement_suggestions=suggestions[:3],
        next_action_steps=next_steps,
    )


def _solve_breakeven_price(twin: BusinessDigitalTwin, **overrides) -> float | None:
    """Smallest order value that makes net monthly profit >= 0, or None if no price does.

    Solved against the engine rather than algebraically, because returns, COD refusals
    and the packing gate all sit between price and profit. Unit cost is held fixed: a
    supplier charges the same whatever price goes on the shelf.
    """
    base_aov = twin.average_order_value.nominal
    if base_aov <= 0:
        return None

    def net(price: float) -> float:
        return simulate_scenario(
            twin, "be", "", aov_override=price, hold_unit_cost=True, **overrides
        ).net_monthly_profit

    lo, hi = base_aov, base_aov * 60.0
    if net(hi) < 0:
        return None
    if net(lo) >= 0:
        return base_aov
    for _ in range(60):
        mid = (lo + hi) / 2.0
        if net(mid) < 0:
            lo = mid
        else:
            hi = mid
    return round(hi, 2)


def compute_breakeven_path(twin: BusinessDigitalTwin, baseline: ScenarioMetrics) -> BreakevenPath:
    """Works out what would actually close the gap, instead of assuming a price rise can."""
    base_net = baseline.net_monthly_profit
    if base_net >= 0:
        return BreakevenPath(is_profitable=True)

    gap = abs(base_net)
    aov = twin.average_order_value.nominal
    cac = twin.customer_acquisition_cost.nominal
    cogs = twin.cogs_percentage.nominal
    ret = twin.return_rate.nominal
    cvr = twin.site_conversion_rate.nominal

    def net(**kw) -> float:
        return simulate_scenario(twin, "x", "", **kw).net_monthly_profit

    # Price on its own. A rise past ~60% is not a real option for most stores.
    price_be = _solve_breakeven_price(twin)
    price_pct = round((price_be / aov - 1.0) * 100.0, 1) if (price_be and aov > 0) else None

    # Selling more while each order loses money makes the month worse, not better.
    growth_delta = round(net(cvr_override=cvr * 1.30) - base_net, 2)

    # Best single lever, and what it leaves behind.
    singles = [
        ("Cut marketing cost per customer by 20%", net(cac_override=cac * 0.80)),
        ("Halve returns", net(return_rate_override=max(0.02, ret * 0.50))),
        ("Cut product cost by 8 points", net(cogs_pct_override=max(0.10, cogs - 0.08))),
        ("Raise the price 20%", net(aov_override=aov * 1.20, hold_unit_cost=True)),
    ]
    best_label, best_net = max(singles, key=lambda t: t[1])

    # A combination, then whatever price rise is still needed on top of it.
    combo = dict(
        cac_override=cac * 0.80,
        return_rate_override=max(0.02, ret * 0.50),
        cogs_pct_override=max(0.10, cogs - 0.08),
    )
    combo_net = net(**combo)
    combo_price = _solve_breakeven_price(twin, **combo)
    combo_pct = round((combo_price / aov - 1.0) * 100.0, 1) if (combo_price and aov > 0) else None

    return BreakevenPath(
        is_profitable=False,
        monthly_gap=round(gap, 2),
        price_only_breakeven=price_be,
        price_only_pct=price_pct,
        price_only_viable=bool(price_pct is not None and price_pct <= 60.0),
        growth_delta=growth_delta,
        growth_is_harmful=growth_delta < 0,
        best_single_label=best_label,
        best_single_recovers=round(best_net - base_net, 2),
        best_single_remaining_gap=round(abs(min(0.0, best_net)), 2),
        combo_steps=[
            "Cut marketing cost per customer by 20%",
            "Halve returns",
            "Cut product cost by 8 points",
        ],
        combo_net=round(combo_net, 2),
        combo_recovers=round(combo_net - base_net, 2),
        combo_price_breakeven=combo_price,
        combo_price_pct=combo_pct,
    )


def run_full_simulation(twin: BusinessDigitalTwin) -> SimulationResponse:
    """Executes all 3 scenarios, reality checks, sensitivity levers, and mode-aware experiments."""
    bench = benchmark_service.get_benchmarks(twin.category, twin.currency.value)

    baseline_label = "Your Launch Plan" if twin.mode == BusinessMode.NEW_IDEA else "Your Current Store"
    baseline_sub = "Your estimated assumptions" if twin.mode == BusinessMode.NEW_IDEA else "Your last 30-day numbers"

    baseline = simulate_scenario(twin, baseline_label, baseline_sub)

    market_average = simulate_scenario(
        twin,
        "Real Market Average",
        bench.get("sample_size", "2024-2025 Market Benchmarks"),
        visitors_override=float(bench["monthly_visitors"]),
        cvr_override=float(bench["site_conversion_rate"]),
        cac_override=float(bench["customer_acquisition_cost"]),
        return_rate_override=float(bench["return_rate"]),
        aov_override=float(bench["average_order_value"]),
        cogs_pct_override=float(bench["cogs_percentage"]),
        packing_limit_override=float(bench["daily_packing_limit"]),
        bills_override=float(bench["fixed_monthly_bills"]),
        # An established store in this category has a repeat base. A founder still
        # planning their launch does not, which is a large part of why this column and
        # the launch plan differ.
        repeat_share_override=float(bench.get("repeat_order_share", 0.0)),
    )

    stressed = simulate_scenario(
        twin,
        "If Costs Rise 20%",
        "Higher ad & return costs (+20%)",
        return_rate_override=min(0.65, twin.return_rate.nominal * 1.20),
        cost_stress_mult=1.20,
    )

    reality_checks = build_reality_checks(twin, bench, baseline)
    levers = compute_sensitivity_levers(twin, baseline)
    primary_exp, secondary_exps = build_experiments(twin, levers, baseline)

    top = levers[0]
    second = levers[1] if len(levers) > 1 else levers[0]
    mult = round(top.extra_monthly_cash / second.extra_monthly_cash, 2) if second.extra_monthly_cash > 0 else 0.0
    curr = twin.currency
    # The takeaway is the loudest line on What to Fix. Comparing two levers against each
    # other is only the right headline when the levers can get there. A store losing
    # 1,95,016 a month was told its best fix was "4.16x more effective" than the next -
    # true, and beside the point, when both together move 17,091. If the levers do not
    # close the gap, say so first; the ranking still follows underneath.
    every_lever = sum(lv.extra_monthly_cash for lv in levers)
    if baseline.net_monthly_profit < 0 and every_lever < abs(baseline.net_monthly_profit):
        still_short = abs(baseline.net_monthly_profit) - every_lever
        headline = (
            f"Every fix here together is worth +{_fmt_money(every_lever, curr)}/mo, "
            f"and you lose {_fmt_money(abs(baseline.net_monthly_profit), curr)}/mo — "
            f"still {_fmt_money(still_short, curr)} short. "
            f"{top.label} is the biggest of them, but the price, the product cost or "
            f"the channel is what has to change."
        )
    elif top.extra_monthly_cash <= 0:
        headline = "No small tweak adds profit on these numbers — check unit cost, pricing, or channel fees first."
    elif mult > 0:
        headline = f"{top.label} saves +{_fmt_money(top.extra_monthly_cash, curr)}/mo — {mult}x more effective than {second.label.lower()}."
    else:
        headline = f"{top.label} saves +{_fmt_money(top.extra_monthly_cash, curr)}/mo — other volume levers don't add cash until unit margin is positive."
    plain_summary = build_plain_summary(twin, baseline, market_average, levers, primary_exp, bench=bench)
    projections_12m = project_all_scenarios_12m(twin, bench)
    enriched_twin = twin.model_copy(
        update={"assumptions_ledger": build_assumptions_ledger(twin, bench)}
    )

    return SimulationResponse(
        twin=enriched_twin,
        baseline=baseline,
        market_average=market_average,
        stressed=stressed,
        reality_checks=reality_checks,
        sensitivity_levers=levers,
        recommended_experiment=primary_exp,
        secondary_experiments=secondary_exps,
        headline_takeaway=headline,
        impact_multiplier=mult,
        plain_summary=plain_summary,
        breakeven_path=compute_breakeven_path(twin, baseline),
        category_benchmark=bench,
        projections_12m=projections_12m,
    )


def compute_observation_delta(twin: BusinessDigitalTwin, obs: ObservationInput) -> ObservationResponse:
    """Applies real-world 30-day / 14-day observations for Running Business turnaround tracking."""
    prev_version = twin.version
    before_sim = run_full_simulation(twin)
    before = before_sim.baseline

    updated_twin = copy.deepcopy(twin)
    try:
        v_num = float(prev_version.lstrip("v"))
        updated_twin.version = f"v{v_num + 0.1:.1f}"
    except ValueError:
        updated_twin.version = "v1.1"

    if obs.actual_visitors is not None:
        updated_twin.monthly_visitors.nominal = float(obs.actual_visitors)
        updated_twin.monthly_visitors.provenance = ProvenanceSource.ACTUAL_30D
    if obs.actual_orders_shipped is not None and obs.actual_orders_shipped >= 0:
        shipped_obs = float(obs.actual_orders_shipped)
        if obs.actual_visitors is not None and obs.actual_visitors > 0:
            updated_twin.site_conversion_rate.nominal = min(0.5, shipped_obs / float(obs.actual_visitors))
            updated_twin.site_conversion_rate.provenance = ProvenanceSource.ACTUAL_30D
        elif updated_twin.site_conversion_rate.nominal > 0:
            updated_twin.monthly_visitors.nominal = shipped_obs / updated_twin.site_conversion_rate.nominal
            updated_twin.monthly_visitors.provenance = ProvenanceSource.ACTUAL_30D
        if updated_twin.is_physical and shipped_obs > updated_twin.daily_packing_limit.nominal * 30:
            updated_twin.daily_packing_limit.nominal = float(math.ceil(shipped_obs / 30.0))
            updated_twin.daily_packing_limit.provenance = ProvenanceSource.ACTUAL_30D
    if obs.actual_cac is not None:
        updated_twin.customer_acquisition_cost.nominal = float(obs.actual_cac)
        updated_twin.customer_acquisition_cost.provenance = ProvenanceSource.ACTUAL_30D
    if obs.actual_return_rate is not None:
        updated_twin.return_rate.nominal = float(obs.actual_return_rate)
        updated_twin.return_rate.provenance = ProvenanceSource.ACTUAL_30D
    if obs.actual_aov is not None:
        updated_twin.average_order_value.nominal = float(obs.actual_aov)
        updated_twin.average_order_value.provenance = ProvenanceSource.ACTUAL_30D
    if obs.actual_fixed_bills is not None:
        updated_twin.fixed_monthly_bills.nominal = float(obs.actual_fixed_bills)
        updated_twin.fixed_monthly_bills.provenance = ProvenanceSource.ACTUAL_30D

    after_sim = run_full_simulation(updated_twin)
    after = after_sim.baseline
    curr = updated_twin.currency

    def _lost_orders(t: BusinessDigitalTwin, s: ScenarioMetrics) -> int:
        if not t.is_physical or s.orders_shipped <= 0:
            return 0
        if t.average_order_value.nominal <= 0:
            return 0
        return int(round(s.money_lost_to_returns / t.average_order_value.nominal))

    ret_orders_before = _lost_orders(twin, before)
    ret_orders_after = _lost_orders(updated_twin, after)
    ret_order_diff = ret_orders_after - ret_orders_before
    ship_cost_before = before.return_handling_total + before.cod_rto_loss_total
    ship_cost_after = after.return_handling_total + after.cod_rto_loss_total
    profit_diff = after.net_monthly_profit - before.net_monthly_profit

    delta_rows: List[ObservationDeltaRow] = []
    if obs.actual_orders_shipped is not None:
        shipped_diff = after.orders_shipped - before.orders_shipped
        delta_rows.append(
            ObservationDeltaRow(
                metric="Orders Shipped",
                original_forecast=f"{before.orders_shipped} orders",
                actual_results=f"{after.orders_shipped} orders",
                difference=f"{shipped_diff:+d} orders",
                monthly_savings=_fmt_money(after.actual_sales_kept - before.actual_sales_kept, curr) + "/mo",
                status="better" if shipped_diff > 0 else ("worse" if shipped_diff < 0 else "neutral"),
                why_it_happened=obs.note or "Updated shipped order volume from live store data.",
            )
        )

    delta_rows.extend(
        [
            ObservationDeltaRow(
                metric="Returned & RTO Orders",
                original_forecast=f"{ret_orders_before} orders",
                actual_results=f"{ret_orders_after} orders",
                difference=f"{ret_order_diff:+d} orders",
                monthly_savings=_fmt_money(before.money_lost_to_returns - after.money_lost_to_returns, curr) + "/mo",
                status="better" if ret_order_diff < 0 else ("worse" if ret_order_diff > 0 else "neutral"),
                why_it_happened=obs.note or "Updated store return rate from live data.",
            ),
            ObservationDeltaRow(
                metric="Return & RTO Shipping Costs",
                original_forecast=_fmt_money(ship_cost_before, curr),
                actual_results=_fmt_money(ship_cost_after, curr),
                difference=_fmt_money(ship_cost_after - ship_cost_before, curr),
                monthly_savings=_fmt_money(ship_cost_before - ship_cost_after, curr) + "/mo",
                status="better" if ship_cost_after < ship_cost_before else ("worse" if ship_cost_after > ship_cost_before else "neutral"),
                why_it_happened="Fewer return labels, reverse RTO legs, and warehouse sorting.",
            ),
            ObservationDeltaRow(
                metric="Monthly Marketing Spend",
                original_forecast=_fmt_money(before.ad_spend, curr),
                actual_results=_fmt_money(after.ad_spend, curr),
                difference=_fmt_money(after.ad_spend - before.ad_spend, curr),
                monthly_savings=_fmt_money(before.ad_spend - after.ad_spend, curr) + "/mo",
                status="better" if after.ad_spend < before.ad_spend else ("worse" if after.ad_spend > before.ad_spend else "neutral"),
                why_it_happened="Live marketing cost per customer synced from store data.",
            ),
            ObservationDeltaRow(
                metric="Monthly Cash Left Over",
                original_forecast=_fmt_money(before.net_monthly_profit, curr),
                actual_results=_fmt_money(after.net_monthly_profit, curr),
                difference=_fmt_money(profit_diff, curr),
                monthly_savings=_fmt_money(profit_diff, curr) + "/mo",
                status="better" if profit_diff > 0 else ("worse" if profit_diff < 0 else "neutral"),
                why_it_happened="Net impact on cash runway and store profitability.",
            ),
        ]
    )

    summary_cards = {
        "cac_before": twin.customer_acquisition_cost.nominal,
        "cac_after": updated_twin.customer_acquisition_cost.nominal,
        "return_before_pct": round(twin.return_rate.nominal * 100, 1),
        "return_after_pct": round(updated_twin.return_rate.nominal * 100, 1),
        "profit_before": before.net_monthly_profit,
        "profit_after": after.net_monthly_profit,
        "monthly_gain": round(profit_diff, 2),
        "runway_before": before.cash_runway_months,
        "runway_after": after.cash_runway_months,
    }

    return ObservationResponse(
        previous_version=prev_version,
        new_version=updated_twin.version,
        updated_simulation=after_sim,
        delta_rows=delta_rows,
        summary_cards=summary_cards,
    )
