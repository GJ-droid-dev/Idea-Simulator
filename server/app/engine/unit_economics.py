"""Pure deterministic unit economics and single-month P&L computation."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional

from app.models.schemas import (
    BusinessDigitalTwin,
    BusinessMode,
    ScenarioMetrics,
)


@dataclass(frozen=True)
class MonthEconomicsResult:
    """Intermediate + final single-month metrics used by both ScenarioMetrics and 12M projections."""

    metrics: ScenarioMetrics
    returned_prepaid_units: float
    rto_cod_units: float
    delivered_prepaid_units: float
    delivered_cod_units: float
    delivered_invoiced_sales: float
    prepaid_collected_cash: float
    cod_collected_cash: float
    net_selling_price: float
    unit_landed_cost: float
    stockout_unfulfilled_orders: float
    gross_cogs: float
    cod_rto_logistics_cost: float
    return_handling_cost: float


def resolve_ex_gst_unit_price(
    shelf_price: float,
    blended_discount_pct: float,
    gst_rate_pct: float,
    price_includes_gst: bool,
) -> float:
    """Net ex-GST realized selling price per unit after discounts."""
    discounted = max(0.0, shelf_price * (1.0 - max(0.0, min(0.80, blended_discount_pct))))
    if gst_rate_pct > 0 and price_includes_gst:
        return discounted / (1.0 + gst_rate_pct)
    return discounted


def resolve_unit_landed_cost(
    twin: BusinessDigitalTwin,
    aov: float,
    aov_override: Optional[float],
    hold_unit_cost: bool,
    cogs_pct_override: Optional[float],
    cost_stress_mult: float,
) -> float:
    """Determines per-unit landed product cost in currency units.

    - Market benchmarks & cost-cut scenarios pass `cogs_pct_override`.
    - Basket expansion (`aov_override` without `hold_unit_cost`) scales physical goods
      proportionally with basket value.
    - Pure price changes (`hold_unit_cost=True`) and direct price edits keep landed cost
      constant per unit so supplier cost never chases retail shelf price.
    """
    stress_cogs_mult = 1.0 + (cost_stress_mult - 1.0) * 0.25
    base_aov = max(0.01, twin.average_order_value.nominal)

    if cogs_pct_override is not None:
        return max(0.0, aov * cogs_pct_override * stress_cogs_mult)

    if twin.landed_unit_cost is not None:
        base_landed = max(0.0, twin.landed_unit_cost.nominal)
        if aov_override is not None and not hold_unit_cost:
            return base_landed * (aov / base_aov) * stress_cogs_mult
        return base_landed * stress_cogs_mult

    # Legacy twins without an explicit landed_unit_cost field
    cogs_pct = twin.cogs_percentage.nominal * stress_cogs_mult
    if hold_unit_cost and aov_override is not None and aov > 0:
        cogs_pct = cogs_pct * (base_aov / aov)
    return max(0.0, aov * cogs_pct)


def compute_month_economics(
    twin: BusinessDigitalTwin,
    scenario_name: str,
    subtitle: str,
    visitors_override: float | None = None,
    cvr_override: float | None = None,
    cac_override: float | None = None,
    return_rate_override: float | None = None,
    aov_override: float | None = None,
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
    stock_cap_units: float | None = None,
) -> MonthEconomicsResult:
    """Computes pure deterministic P&L, capacity/stock gate, GST, discounts & COD-RTO."""
    visitors = max(0.0, visitors_override if visitors_override is not None else twin.monthly_visitors.nominal)
    cvr = max(0.0, cvr_override if cvr_override is not None else twin.site_conversion_rate.nominal)
    cac = max(0.0, (cac_override if cac_override is not None else twin.customer_acquisition_cost.nominal) * cost_stress_mult)
    return_rate = max(0.0, min(0.95, return_rate_override if return_rate_override is not None else twin.return_rate.nominal))
    aov = max(0.0, aov_override if aov_override is not None else twin.average_order_value.nominal)
    daily_pack = packing_limit_override if packing_limit_override is not None else twin.daily_packing_limit.nominal
    bills = max(0.0, bills_override if bills_override is not None else twin.fixed_monthly_bills.nominal)

    unit_product_cost = resolve_unit_landed_cost(
        twin=twin,
        aov=aov,
        aov_override=aov_override,
        hold_unit_cost=hold_unit_cost,
        cogs_pct_override=cogs_pct_override,
        cost_stress_mult=cost_stress_mult,
    )

    # 1. Information Flow -> Demand
    orders_placed = visitors * cvr

    # 2. Material Flow -> Packing Cap & Stockout Gate (skipped for non-physical products)
    if twin.is_physical:
        packing_cap_monthly = max(1, int(round(daily_pack * 30)))
        packable_orders = min(orders_placed, packing_cap_monthly)
        unfulfilled_orders = max(0.0, orders_placed - packing_cap_monthly)
        bottleneck_hit = orders_placed > packing_cap_monthly
        if stock_cap_units is not None:
            orders_shipped = min(packable_orders, max(0.0, float(stock_cap_units)))
            stockout_unfulfilled = max(0.0, packable_orders - orders_shipped)
        else:
            orders_shipped = packable_orders
            stockout_unfulfilled = 0.0
    else:
        packing_cap_monthly = max(1, int(round(orders_placed))) if orders_placed > 0 else 1
        orders_shipped = orders_placed
        unfulfilled_orders = 0.0
        stockout_unfulfilled = 0.0
        bottleneck_hit = False

    # 3. Payment Split, Discounts, Returns / RTO & GST
    cod_ratio = twin.cod_ratio if twin.is_physical else 0.0
    prepaid_share = 1.0 - cod_ratio

    disc_rate = discount_rate_override if discount_rate_override is not None else twin.discount_rate_pct
    prepaid_disc = prepaid_discount_override if prepaid_discount_override is not None else twin.prepaid_discount_pct
    blended_discount_pct = min(0.80, max(0.0, disc_rate + prepaid_share * prepaid_disc))

    gross_sales = orders_shipped * aov
    discounts_total = gross_sales * blended_discount_pct
    net_selling_price = aov * (1.0 - blended_discount_pct)

    prepaid_orders = orders_shipped * prepaid_share
    cod_orders = orders_shipped * cod_ratio

    effective_cod_rto = max(return_rate, twin.cod_rto_rate) if cod_ratio > 0 else 0.0
    returned_prepaid = prepaid_orders * return_rate
    rto_cod_orders = cod_orders * effective_cod_rto

    total_lost_orders = returned_prepaid + rto_cod_orders
    successful_prepaid = max(0.0, prepaid_orders - returned_prepaid)
    successful_cod = max(0.0, cod_orders - rto_cod_orders)
    successful_orders = max(0.0, orders_shipped - total_lost_orders)

    money_lost_to_returns = total_lost_orders * net_selling_price
    delivered_invoiced_sales = max(0.0, gross_sales - discounts_total - money_lost_to_returns)

    gst_rate = max(0.0, gst_rate_override if gst_rate_override is not None else twin.gst_rate_pct)
    if gst_rate > 0:
        if twin.price_includes_gst:
            net_revenue_ex_gst = delivered_invoiced_sales / (1.0 + gst_rate)
            gst_collected = delivered_invoiced_sales - net_revenue_ex_gst
            prepaid_cash = successful_prepaid * net_selling_price
            cod_cash = successful_cod * net_selling_price
        else:
            net_revenue_ex_gst = delivered_invoiced_sales
            gst_collected = delivered_invoiced_sales * gst_rate
            prepaid_cash = successful_prepaid * net_selling_price * (1.0 + gst_rate)
            cod_cash = successful_cod * net_selling_price * (1.0 + gst_rate)
    else:
        net_revenue_ex_gst = delivered_invoiced_sales
        gst_collected = 0.0
        prepaid_cash = successful_prepaid * net_selling_price
        cod_cash = successful_cod * net_selling_price

    # Gateway MDR applies to collected prepaid value; marketplace take applies to ex-GST delivered revenue.
    card_and_platform_fees = (
        prepaid_cash * twin.payment_gateway_fee_pct
        + net_revenue_ex_gst * twin.marketplace_take_rate_pct
    )
    actual_sales_kept = net_revenue_ex_gst - card_and_platform_fees

    # 4. Expenses
    repeat_share = repeat_share_override if repeat_share_override is not None else twin.repeat_order_share
    new_customer_share = 1.0 - max(0.0, min(0.95, repeat_share))
    new_customer_orders = orders_placed * new_customer_share
    repeat_orders = orders_placed - new_customer_orders

    paid_share = max(0.0, min(1.0, twin.paid_traffic_share))
    paid_new_customer_orders = new_customer_orders * paid_share

    ad_spend = paid_new_customer_orders * cac
    wasted_ad_spend = (unfulfilled_orders + stockout_unfulfilled) * new_customer_share * paid_share * cac

    restock_prepaid = (
        restock_prepaid_override if restock_prepaid_override is not None else twin.restock_recovery_prepaid
    )
    restock_rto = (
        restock_rto_override if restock_rto_override is not None else twin.restock_recovery_rto
    )
    gross_cogs = orders_shipped * unit_product_cost
    returned_stock_recovered = unit_product_cost * (
        returned_prepaid * max(0.0, min(1.0, restock_prepaid))
        + rto_cod_orders * max(0.0, min(1.0, restock_rto))
    )
    product_costs = max(0.0, gross_cogs - returned_stock_recovered)

    fwd_ship = twin.forward_shipping_cost if twin.is_physical else 0.0
    rev_ship = twin.reverse_shipping_cost if twin.is_physical else 0.0
    cod_fee = twin.cod_handling_fee if twin.is_physical else 0.0

    forward_shipping_total = orders_shipped * fwd_ship * cost_stress_mult
    return_handling_total = returned_prepaid * rev_ship * cost_stress_mult
    cod_rto_loss_total = rto_cod_orders * rev_ship * cost_stress_mult + cod_orders * cod_fee

    total_monthly_expenses = (
        ad_spend
        + product_costs
        + forward_shipping_total
        + return_handling_total
        + cod_rto_loss_total
        + bills
    )

    net_monthly_profit = actual_sales_kept - total_monthly_expenses
    profit_per_order = net_monthly_profit / orders_shipped if orders_shipped > 0 else 0.0

    # Unit contribution excluding fixed bills & unfulfilled ad waste
    unit_rev_kept = actual_sales_kept / orders_shipped if orders_shipped > 0 else 0.0
    variable_cost_per_order = (
        (
            product_costs
            + forward_shipping_total
            + return_handling_total
            + cod_rto_loss_total
            + (orders_shipped * new_customer_share * paid_share * cac)
        )
        / orders_shipped
        if orders_shipped > 0
        else 0.0
    )
    unit_contribution = unit_rev_kept - variable_cost_per_order
    breakeven_orders = int(math.ceil(bills / unit_contribution)) if unit_contribution > 0 else -1

    startup_total = twin.startup_costs.total if twin.mode == BusinessMode.NEW_IDEA else 0.0
    available_cash = max(0.0, twin.starting_cash - startup_total)
    startup_payback_months = (
        round(startup_total / net_monthly_profit, 1)
        if (twin.mode == BusinessMode.NEW_IDEA and net_monthly_profit > 0 and startup_total > 0)
        else None
    )
    cash_runway_months = (
        round(available_cash / abs(net_monthly_profit), 1)
        if net_monthly_profit < 0
        else 999.0
    )

    metrics = ScenarioMetrics(
        scenario_name=scenario_name,
        subtitle=subtitle,
        visitors=int(round(visitors)),
        orders_placed=int(round(orders_placed)),
        packing_cap_monthly=packing_cap_monthly,
        orders_shipped=int(round(orders_shipped)),
        unfulfilled_orders=int(round(unfulfilled_orders)),
        new_customer_orders=int(round(new_customer_orders)),
        repeat_orders=int(round(repeat_orders)),
        wasted_ad_spend=round(wasted_ad_spend, 2),
        gross_sales=round(gross_sales, 2),
        discounts_total=round(discounts_total, 2),
        gst_collected=round(gst_collected, 2),
        net_revenue_ex_gst=round(net_revenue_ex_gst, 2),
        money_lost_to_returns=round(money_lost_to_returns, 2),
        unit_landed_cost=round(unit_product_cost, 2),
        returned_stock_recovered=round(returned_stock_recovered, 2),
        card_and_platform_fees=round(card_and_platform_fees, 2),
        actual_sales_kept=round(actual_sales_kept, 2),
        ad_spend=round(ad_spend, 2),
        product_costs=round(product_costs, 2),
        forward_shipping_total=round(forward_shipping_total, 2),
        return_handling_total=round(return_handling_total, 2),
        cod_rto_loss_total=round(cod_rto_loss_total, 2),
        monthly_bills=round(bills, 2),
        total_monthly_expenses=round(total_monthly_expenses, 2),
        net_monthly_profit=round(net_monthly_profit, 2),
        profit_per_order=round(profit_per_order, 2),
        unit_contribution=round(unit_contribution, 2),
        breakeven_orders=breakeven_orders,
        starting_cash=round(twin.starting_cash, 2),
        startup_costs_total=round(startup_total, 2),
        available_cash=round(available_cash, 2),
        startup_payback_months=startup_payback_months,
        cash_runway_months=cash_runway_months,
        bottleneck_hit=bottleneck_hit,
        is_profitable=net_monthly_profit > 0,
    )

    return MonthEconomicsResult(
        metrics=metrics,
        returned_prepaid_units=returned_prepaid,
        rto_cod_units=rto_cod_orders,
        delivered_prepaid_units=successful_prepaid,
        delivered_cod_units=successful_cod,
        delivered_invoiced_sales=delivered_invoiced_sales,
        prepaid_collected_cash=prepaid_cash,
        cod_collected_cash=cod_cash,
        net_selling_price=net_selling_price,
        unit_landed_cost=unit_product_cost,
        stockout_unfulfilled_orders=stockout_unfulfilled,
        gross_cogs=gross_cogs,
        cod_rto_logistics_cost=cod_rto_loss_total,
        return_handling_cost=return_handling_total,
    )
