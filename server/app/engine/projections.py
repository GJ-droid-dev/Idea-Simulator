"""12-month accrual P&L, cash flow, working capital, and peak funding projection engine."""

from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional

from app.engine.pre_revenue import pre_revenue_month_inputs, resolve_target_repeat_share
from app.engine.running_business import running_business_month_inputs
from app.engine.unit_economics import compute_month_economics
from app.engine.working_capital import (
    effective_receivable_days,
    outstanding_after,
    schedule_delayed_flow,
)
from app.models.schemas import (
    BusinessDigitalTwin,
    BusinessMode,
    MonthlyProjectionRow,
    ScenarioProjection12M,
)


def project_scenario_12m(
    twin: BusinessDigitalTwin,
    bench: Dict[str, Any],
    scenario_key: Literal["baseline", "market_average", "stressed"],
    scenario_name: str,
    mode_override: Optional[BusinessMode] = None,
    visitors_override: Optional[float] = None,
    cvr_override: Optional[float] = None,
    cac_override: Optional[float] = None,
    return_rate_override: Optional[float] = None,
    aov_override: Optional[float] = None,
    cogs_pct_override: Optional[float] = None,
    packing_limit_override: Optional[float] = None,
    bills_override: Optional[float] = None,
    repeat_share_override: Optional[float] = None,
    cost_stress_mult: float = 1.0,
    growth_rate_override: Optional[float] = None,
) -> ScenarioProjection12M:
    """Projects 12 monthly P&L and cash-flow rows with inventory, AR/AP, and GST lags."""
    effective_mode = mode_override or twin.mode
    wc = twin.working_capital
    base_visitors = visitors_override if visitors_override is not None else twin.monthly_visitors.nominal
    growth_rate = growth_rate_override if growth_rate_override is not None else wc.monthly_growth_rate_pct
    target_repeat = resolve_target_repeat_share(twin, bench)
    prepaid_days, cod_days = effective_receivable_days(twin)

    # First-month economics preview for steady-state working capital seeding in RUNNING_BUSINESS
    m1_eco = compute_month_economics(
        twin,
        scenario_name,
        "",
        visitors_override=base_visitors,
        cvr_override=cvr_override,
        cac_override=cac_override,
        return_rate_override=return_rate_override,
        aov_override=aov_override,
        cogs_pct_override=cogs_pct_override,
        packing_limit_override=packing_limit_override,
        bills_override=bills_override,
        repeat_share_override=repeat_share_override,
        cost_stress_mult=cost_stress_mult,
    )

    recv_schedule: List[float] = [0.0] * 18
    pay_schedule: List[float] = [0.0] * 18

    if not twin.is_physical:
        inv_value = 0.0
    elif wc.opening_inventory_units is not None:
        inv_value = float(wc.opening_inventory_units) * m1_eco.unit_landed_cost
    elif effective_mode == BusinessMode.RUNNING_BUSINESS:
        steady_units = m1_eco.metrics.orders_shipped * (wc.target_inventory_days / 30.0)
        inv_value = round(steady_units * m1_eco.unit_landed_cost, 2)
    else:
        inv_value = 0.0

    # Seed steady-state prior-month AR, AP & GST for an already-trading business
    if effective_mode == BusinessMode.RUNNING_BUSINESS:
        # Simulate prior month at idx=-1 so any lagged collections/payables land in month 1+
        pre_recv: List[float] = [0.0] * 18
        schedule_delayed_flow(pre_recv, 0, m1_eco.prepaid_collected_cash, prepaid_days)
        schedule_delayed_flow(pre_recv, 0, m1_eco.cod_collected_cash, cod_days)
        for i in range(1, len(pre_recv)):
            if pre_recv[i] > 0:
                recv_schedule[i - 1] += pre_recv[i]

        if twin.is_physical and wc.supplier_credit_days > 0:
            pre_pay: List[float] = [0.0] * 18
            schedule_delayed_flow(pre_pay, 0, m1_eco.metrics.product_costs, float(wc.supplier_credit_days))
            for i in range(1, len(pre_pay)):
                if pre_pay[i] > 0:
                    pay_schedule[i - 1] += pre_pay[i]

        gst_payable = m1_eco.metrics.gst_collected
    else:
        gst_payable = 0.0

    cash = float(twin.starting_cash)
    rows: List[MonthlyProjectionRow] = []

    for m in range(1, 13):
        idx = m - 1
        if effective_mode == BusinessMode.NEW_IDEA:
            ramp, m_visitors, m_repeat, capex_out = pre_revenue_month_inputs(
                twin, m, base_visitors, growth_rate, target_repeat
            )
            # Only baseline/stressed apply launch capex; market_average models an established peer
            if scenario_key == "market_average":
                capex_out = 0.0
        else:
            ramp, m_visitors, m_repeat, capex_out = running_business_month_inputs(
                twin, m, base_visitors, growth_rate, repeat_share_override=repeat_share_override
            )

        eco = compute_month_economics(
            twin,
            scenario_name,
            "",
            visitors_override=m_visitors,
            cvr_override=cvr_override,
            cac_override=cac_override,
            return_rate_override=return_rate_override,
            aov_override=aov_override,
            cogs_pct_override=cogs_pct_override,
            packing_limit_override=packing_limit_override,
            bills_override=bills_override,
            repeat_share_override=m_repeat,
            cost_stress_mult=cost_stress_mult,
        )
        sm = eco.metrics
        unit_cost = max(0.0, eco.unit_landed_cost)

        # Inventory roll-forward (exact currency & rounded unit display)
        open_inv_val = inv_value
        open_inv_units = int(round(open_inv_val / unit_cost)) if unit_cost > 0 else 0

        if twin.is_physical:
            desired_end_inv_val = max(
                0.0,
                sm.orders_shipped * (wc.target_inventory_days / 30.0) * unit_cost,
            )
            purchased_val = max(0.0, sm.product_costs + desired_end_inv_val - open_inv_val)
            end_inv_val = open_inv_val + purchased_val - sm.product_costs
            units_purchased = int(round(purchased_val / unit_cost)) if unit_cost > 0 else 0
            end_inv_units = int(round(end_inv_val / unit_cost)) if unit_cost > 0 else 0
        else:
            purchased_val = 0.0
            end_inv_val = 0.0
            units_purchased = 0
            end_inv_units = 0
        inv_value = end_inv_val

        # Customer collections (with channel & COD lag)
        schedule_delayed_flow(recv_schedule, idx, eco.prepaid_collected_cash, prepaid_days)
        schedule_delayed_flow(recv_schedule, idx, eco.cod_collected_cash, cod_days)
        cash_collections = recv_schedule[idx]
        ending_ar = outstanding_after(recv_schedule, idx)

        # Supplier payables (with supplier credit terms)
        if twin.is_physical and purchased_val > 0:
            schedule_delayed_flow(pay_schedule, idx, purchased_val, float(wc.supplier_credit_days))
        inventory_cash_out = pay_schedule[idx]
        ending_ap = outstanding_after(pay_schedule, idx)

        # GST collected this month is remitted the following month
        gst_cash_out = gst_payable
        ending_gst_payable = sm.gst_collected
        gst_payable = ending_gst_payable

        logistics_cost = sm.forward_shipping_total + sm.return_handling_total + sm.cod_rto_loss_total
        operating_cash_out = (
            sm.ad_spend
            + logistics_cost
            + sm.card_and_platform_fees
            + sm.monthly_bills
        )
        total_opex = sm.ad_spend + logistics_cost + sm.card_and_platform_fees + sm.monthly_bills
        gross_profit = sm.net_revenue_ex_gst - sm.product_costs

        net_cash_flow = (
            cash_collections
            - inventory_cash_out
            - capex_out
            - operating_cash_out
            - gst_cash_out
        )
        opening_cash = cash
        ending_cash = opening_cash + net_cash_flow
        cash = ending_cash

        wc_balance = end_inv_val + ending_ar - ending_ap - ending_gst_payable
        delivered_orders = int(round(eco.delivered_prepaid_units + eco.delivered_cod_units))

        rows.append(
            MonthlyProjectionRow(
                month=m,
                label=f"M{m}",
                ramp_factor=round(ramp, 2),
                visitors=sm.visitors,
                orders_placed=sm.orders_placed,
                orders_shipped=sm.orders_shipped,
                unfulfilled_orders=sm.unfulfilled_orders,
                stockout_unfulfilled_orders=int(round(eco.stockout_unfulfilled_orders)),
                delivered_orders=delivered_orders,
                new_customer_orders=sm.new_customer_orders,
                repeat_orders=sm.repeat_orders,
                repeat_order_share_effective=round(m_repeat, 4),
                gross_mrp_sales=sm.gross_sales,
                discounts_total=sm.discounts_total,
                returns_and_rto_revenue_loss=sm.money_lost_to_returns,
                gst_output_collected=sm.gst_collected,
                net_revenue_ex_gst=sm.net_revenue_ex_gst,
                landed_cogs_sold=sm.product_costs,
                returned_stock_recovered=sm.returned_stock_recovered,
                gross_profit=round(gross_profit, 2),
                ad_spend=sm.ad_spend,
                fulfillment_and_rto_logistics=round(logistics_cost, 2),
                channel_and_gateway_fees=sm.card_and_platform_fees,
                fixed_bills=sm.monthly_bills,
                total_operating_expenses=round(total_opex, 2),
                ebitda_net_profit=sm.net_monthly_profit,
                opening_inventory_units=open_inv_units,
                units_purchased=units_purchased,
                ending_inventory_units=end_inv_units,
                ending_inventory_value=round(end_inv_val, 2),
                accounts_receivable=round(ending_ar, 2),
                accounts_payable=round(ending_ap, 2),
                gst_payable=round(ending_gst_payable, 2),
                working_capital_balance=round(wc_balance, 2),
                opening_cash=round(opening_cash, 2),
                cash_collections_inflow=round(cash_collections, 2),
                inventory_cash_outflow=round(inventory_cash_out, 2),
                capex_setup_outflow=round(capex_out, 2),
                operating_cash_outflow=round(operating_cash_out, 2),
                gst_cash_outflow=round(gst_cash_out, 2),
                net_cash_flow=round(net_cash_flow, 2),
                ending_cash=round(ending_cash, 2),
            )
        )

    # Summary KPIs over the 12 months
    lowest_row = min(rows, key=lambda r: r.ending_cash)
    lowest_cash_balance = lowest_row.ending_cash
    lowest_cash_month = lowest_row.month
    peak_funding_need = round(max(0.0, -lowest_cash_balance), 2)

    runway = 999.0
    for r in rows:
        if r.ending_cash < 0:
            if r.opening_cash <= 0:
                runway = 0.0
            else:
                burn = max(1e-9, r.opening_cash - r.ending_cash)
                runway = round((r.month - 1) + r.opening_cash / burn, 1)
            break
    else:
        last = rows[-1]
        if last.net_cash_flow < 0:
            runway = round(12.0 + last.ending_cash / abs(last.net_cash_flow), 1)

    breakeven_month = next((r.month for r in rows if r.ebitda_net_profit >= 0), None)
    cash_positive_month = next((r.month for r in rows if r.net_cash_flow >= 0), None)

    return ScenarioProjection12M(
        scenario_key=scenario_key,
        scenario_name=scenario_name,
        mode=effective_mode,
        months=rows,
        total_12m_gross_sales=round(sum(r.gross_mrp_sales for r in rows), 2),
        total_12m_discounts=round(sum(r.discounts_total for r in rows), 2),
        total_12m_gst=round(sum(r.gst_output_collected for r in rows), 2),
        total_12m_net_revenue=round(sum(r.net_revenue_ex_gst for r in rows), 2),
        total_12m_cogs=round(sum(r.landed_cogs_sold for r in rows), 2),
        total_12m_net_profit=round(sum(r.ebitda_net_profit for r in rows), 2),
        total_12m_cash_flow=round(sum(r.net_cash_flow for r in rows), 2),
        ending_cash_month_12=rows[-1].ending_cash,
        peak_funding_need=peak_funding_need,
        lowest_cash_balance=lowest_cash_balance,
        lowest_cash_month=lowest_cash_month,
        cash_runway_months=runway,
        breakeven_month=breakeven_month,
        cash_positive_month=cash_positive_month,
        ending_working_capital=rows[-1].working_capital_balance,
    )


def project_all_scenarios_12m(
    twin: BusinessDigitalTwin, bench: Dict[str, Any]
) -> Dict[str, ScenarioProjection12M]:
    """Generates 12-month projections for Baseline, Market Average, and Stress Test."""
    baseline_label = "Your Launch Plan" if twin.mode == BusinessMode.NEW_IDEA else "Your Current Store"
    stress_growth = min(0.0, twin.working_capital.monthly_growth_rate_pct)

    baseline = project_scenario_12m(
        twin=twin,
        bench=bench,
        scenario_key="baseline",
        scenario_name=baseline_label,
    )
    market_average = project_scenario_12m(
        twin=twin,
        bench=bench,
        scenario_key="market_average",
        scenario_name="Real Market Average",
        mode_override=BusinessMode.RUNNING_BUSINESS,
        visitors_override=float(bench["monthly_visitors"]),
        cvr_override=float(bench["site_conversion_rate"]),
        cac_override=float(bench["customer_acquisition_cost"]),
        return_rate_override=float(bench["return_rate"]),
        aov_override=float(bench["average_order_value"]),
        cogs_pct_override=float(bench["cogs_percentage"]),
        packing_limit_override=float(bench["daily_packing_limit"]),
        bills_override=float(bench["fixed_monthly_bills"]),
        repeat_share_override=float(bench.get("repeat_order_share", 0.0)),
    )
    stressed = project_scenario_12m(
        twin=twin,
        bench=bench,
        scenario_key="stressed",
        scenario_name="If Costs Rise 20%",
        return_rate_override=min(0.65, twin.return_rate.nominal * 1.20),
        cost_stress_mult=1.20,
        growth_rate_override=stress_growth,
    )
    return {
        "baseline": baseline,
        "market_average": market_average,
        "stressed": stressed,
    }
