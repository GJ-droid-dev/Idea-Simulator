"""Unified Assumptions & Benchmarks Ledger builder for BusinessDigitalTwin."""

from __future__ import annotations

from typing import Any, Dict, List

from app.models.schemas import (
    AssumptionEntry,
    BusinessDigitalTwin,
    BusinessMode,
    CurrencyCode,
    ParameterValue,
    ProvenanceSource,
)
from app.questionnaire.catalog import category_label


def _fmt_currency(val: float, currency: CurrencyCode) -> str:
    sym = "₹" if currency == CurrencyCode.INR else "$"
    if abs(val) >= 1000:
        return f"{sym}{val:,.0f}"
    return f"{sym}{val:,.2f}"


def _pv_entry(
    key: str,
    label: str,
    category: str,
    param: ParameterValue,
    value_display: str,
    unit: str,
    rationale: str,
    vintage: str = "2024–2025",
    editable_field: str | None = None,
) -> AssumptionEntry:
    is_assumed = param.provenance in (ProvenanceSource.BENCHMARK_AVG, ProvenanceSource.UNKNOWN) or param.is_unknown
    return AssumptionEntry(
        key=key,
        label=label,
        category=category,
        value_display=value_display,
        numeric_value=round(param.nominal, 4),
        unit=unit,
        provenance=param.provenance.value,
        source_name=param.source_note or "2024–2025 Industry Benchmark",
        data_vintage=vintage,
        rationale=rationale,
        is_assumed=is_assumed,
        editable_field=editable_field or key,
    )


def build_assumptions_ledger(
    twin: BusinessDigitalTwin, bench: Dict[str, Any] | None = None
) -> List[AssumptionEntry]:
    """Produces a complete, auditable list of every assumption and benchmark driving the twin."""
    curr = twin.currency
    curr_code = curr.value
    assumed = set(twin.assumed_fields or [])
    bench_source = (bench or {}).get("sample_size") or "2024–2025 Category Benchmark"

    entries: List[AssumptionEntry] = [
        _pv_entry(
            "average_order_value",
            "Average Order Value (AOV)",
            "pricing_and_cost",
            twin.average_order_value,
            _fmt_currency(twin.average_order_value.nominal, curr),
            curr_code,
            "Selling price per order before returns.",
            editable_field="average_order_value",
        ),
        _pv_entry(
            "cogs_percentage",
            "Product Cost (COGS % of Ex-GST Net Price)",
            "pricing_and_cost",
            twin.cogs_percentage,
            f"{twin.cogs_percentage.nominal * 100:.1f}%",
            "%",
            "Share of ex-GST net selling price absorbed by landed product cost; benchmark includes +10 pt D2C uplift.",
            editable_field="cogs_percentage",
        ),
        _pv_entry(
            "monthly_visitors",
            "Monthly Store Visitors",
            "funnel",
            twin.monthly_visitors,
            f"{int(round(twin.monthly_visitors.nominal)):,}",
            "visitors/mo",
            "Monthly store traffic driving demand (orders = visitors × conversion rate).",
            editable_field="monthly_visitors",
        ),
        _pv_entry(
            "site_conversion_rate",
            "Site Conversion Rate",
            "funnel",
            twin.site_conversion_rate,
            f"{twin.site_conversion_rate.nominal * 100:.2f}%",
            "%",
            "Share of visitors who complete a purchase.",
            editable_field="site_conversion_rate",
        ),
        _pv_entry(
            "customer_acquisition_cost",
            "Customer Acquisition Cost (CAC)",
            "funnel",
            twin.customer_acquisition_cost,
            _fmt_currency(twin.customer_acquisition_cost.nominal, curr),
            curr_code,
            "Ad spend to acquire one new paid customer; adjusted for market crowding only when using category benchmark.",
            editable_field="customer_acquisition_cost",
        ),
        _pv_entry(
            "return_rate",
            "Prepaid Return Rate",
            "logistics_and_returns",
            twin.return_rate,
            f"{twin.return_rate.nominal * 100:.1f}%",
            "%",
            "Share of delivered prepaid orders returned by customers.",
            editable_field="return_rate",
        ),
        _pv_entry(
            "daily_packing_limit",
            "Daily Packing Capacity",
            "logistics_and_returns",
            twin.daily_packing_limit,
            "Unlimited (Digital)" if not twin.is_physical else f"{int(round(twin.daily_packing_limit.nominal))}/day",
            "orders/day",
            "Maximum orders shippable per day (×30 days/month); non-physical products are uncapped.",
            editable_field="daily_packing_limit" if twin.is_physical else None,
        ),
        _pv_entry(
            "fixed_monthly_bills",
            "Fixed Monthly Bills",
            "capital",
            twin.fixed_monthly_bills,
            _fmt_currency(twin.fixed_monthly_bills.nominal, curr),
            curr_code,
            "Monthly rent, salaries, utilities, software, and compliance overhead excluding per-order costs.",
            editable_field="fixed_monthly_bills",
        ),
        AssumptionEntry(
            key="paid_traffic_share",
            label="Paid Ad Traffic Share",
            category="funnel",
            value_display=f"{twin.paid_traffic_share * 100:.0f}%",
            numeric_value=round(twin.paid_traffic_share, 4),
            unit="%",
            provenance="BENCHMARK_AVG" if "paid_traffic_share" in assumed else "FOUNDER_ESTIMATE",
            source_name="Default 100% paid unless specified" if "paid_traffic_share" in assumed else "Your traffic mix selection",
            data_vintage="Current",
            rationale="Only paid new-customer orders carry CAC; organic and marketplace search orders do not.",
            is_assumed="paid_traffic_share" in assumed,
            editable_field="paid_traffic_share",
        ),
        AssumptionEntry(
            key="repeat_order_share",
            label="Repeat Order Share",
            category="funnel",
            value_display=f"{twin.repeat_order_share * 100:.1f}%",
            numeric_value=round(twin.repeat_order_share, 4),
            unit="%",
            provenance=(
                "CATEGORY_RULE"
                if twin.mode == BusinessMode.NEW_IDEA
                else ("BENCHMARK_AVG" if "repeat_order_share" in assumed else "FOUNDER_ESTIMATE")
            ),
            source_name=(
                "Pre-launch has no existing customer base (0% Month 1)"
                if twin.mode == BusinessMode.NEW_IDEA
                else (bench_source if "repeat_order_share" in assumed else "Derived from expected customer purchase frequency")
            ),
            data_vintage="UCI Retail / Founder Input",
            rationale="Repeat orders from existing customers incur no CAC.",
            is_assumed="repeat_order_share" in assumed,
            editable_field="repeat_order_share" if twin.mode == BusinessMode.RUNNING_BUSINESS else None,
        ),
        AssumptionEntry(
            key="payment_gateway_fee_pct",
            label="Payment Gateway MDR Fee",
            category="channels_and_fees",
            value_display=f"{twin.payment_gateway_fee_pct * 100:.1f}%",
            numeric_value=round(twin.payment_gateway_fee_pct, 4),
            unit="%",
            provenance="CATEGORY_RULE",
            source_name="Standard Card/UPI Gateway Rate",
            data_vintage="2024–2025",
            rationale="Charged on collected prepaid order value (COD orders pay COD collection fee instead).",
            is_assumed=True,
            editable_field="payment_gateway_fee_pct",
        ),
        AssumptionEntry(
            key="marketplace_take_rate_pct",
            label="Marketplace Commission",
            category="channels_and_fees",
            value_display=f"{twin.marketplace_take_rate_pct * 100:.0f}%",
            numeric_value=round(twin.marketplace_take_rate_pct, 4),
            unit="%",
            provenance="BENCHMARK_AVG" if "primary_channel" in assumed else "FOUNDER_ESTIMATE",
            source_name=f"Channel: {twin.primary_channel}",
            data_vintage="2024–2025",
            rationale="0% own website/social, 8% omnichannel blend, 25% marketplace on delivered orders.",
            is_assumed="primary_channel" in assumed,
        ),
    ]

    if twin.is_physical:
        entries.extend(
            [
                AssumptionEntry(
                    key="forward_shipping_cost",
                    label="Forward Shipping Cost / Order",
                    category="logistics_and_returns",
                    value_display=_fmt_currency(twin.forward_shipping_cost, curr),
                    numeric_value=round(twin.forward_shipping_cost, 2),
                    unit=curr_code,
                    provenance="BENCHMARK_AVG",
                    source_name=bench_source,
                    data_vintage="2024–2025",
                    rationale="Outbound courier and packaging cost paid on every shipped order.",
                    is_assumed=True,
                    editable_field="forward_shipping_cost",
                ),
                AssumptionEntry(
                    key="reverse_shipping_cost",
                    label="Reverse Courier Cost / Return",
                    category="logistics_and_returns",
                    value_display=_fmt_currency(twin.reverse_shipping_cost, curr),
                    numeric_value=round(twin.reverse_shipping_cost, 2),
                    unit=curr_code,
                    provenance="BENCHMARK_AVG",
                    source_name=bench_source,
                    data_vintage="2024–2025",
                    rationale="Return pickup leg paid on prepaid returns and refused COD RTO parcels.",
                    is_assumed=True,
                    editable_field="reverse_shipping_cost",
                ),
                AssumptionEntry(
                    key="cod_ratio",
                    label="Cash-on-Delivery (COD) Share",
                    category="logistics_and_returns",
                    value_display=f"{twin.cod_ratio * 100:.0f}%",
                    numeric_value=round(twin.cod_ratio, 4),
                    unit="%",
                    provenance="BENCHMARK_AVG" if "cod_ratio" in assumed else ("FOUNDER_ESTIMATE" if twin.geography == "India" else "CATEGORY_RULE"),
                    source_name="Bain India 2025 default (40%)" if "cod_ratio" in assumed else ("Your COD split" if twin.geography == "India" else "Prepaid-only global default"),
                    data_vintage="2025",
                    rationale="Share of shipped orders paid via Cash-on-Delivery.",
                    is_assumed="cod_ratio" in assumed,
                    editable_field="cod_ratio",
                ),
                AssumptionEntry(
                    key="cod_rto_rate",
                    label="COD Return-to-Origin (RTO) Rate",
                    category="logistics_and_returns",
                    value_display=f"{twin.cod_rto_rate * 100:.0f}%",
                    numeric_value=round(twin.cod_rto_rate, 4),
                    unit="%",
                    provenance="CATEGORY_RULE",
                    source_name="Bain & Company: How India Shops Online 2025" if twin.geography == "India" else "Global COD Refusal Baseline",
                    data_vintage="2025",
                    rationale="Doorstep rejection rate on COD parcels (effective rate is max of prepaid return rate and COD RTO rate).",
                    is_assumed=True,
                    editable_field="cod_rto_rate",
                ),
                AssumptionEntry(
                    key="cod_handling_fee",
                    label="COD Collection Fee / Order",
                    category="logistics_and_returns",
                    value_display=_fmt_currency(twin.cod_handling_fee, curr),
                    numeric_value=round(twin.cod_handling_fee, 2),
                    unit=curr_code,
                    provenance="CATEGORY_RULE",
                    source_name="Indian Courier COD Remittance Fee" if twin.geography == "India" else "Not applicable outside India",
                    data_vintage="2025",
                    rationale="Fixed courier cash-collection fee charged on every COD parcel dispatched.",
                    is_assumed=True,
                    editable_field="cod_handling_fee",
                ),
                AssumptionEntry(
                    key="restock_recovery_prepaid",
                    label="Returned Stock Recovery (Prepaid / COD RTO)",
                    category="logistics_and_returns",
                    value_display=f"{twin.restock_recovery_prepaid * 100:.0f}% / {twin.restock_recovery_rto * 100:.0f}%",
                    numeric_value=round(twin.restock_recovery_prepaid, 4),
                    unit="%",
                    provenance="CATEGORY_RULE",
                    source_name=f"Category trade rule ({category_label(twin.category)})",
                    data_vintage="2025",
                    rationale="Share of returned product cost recovered as resalable inventory (sealed COD RTO parcels recover more than opened prepaid returns).",
                    is_assumed=True,
                ),
            ]
        )

    if twin.landed_unit_cost is not None:
        entries.insert(
            2,
            _pv_entry(
                "landed_unit_cost",
                "Landed Cost per Unit",
                "pricing_and_cost",
                twin.landed_unit_cost,
                _fmt_currency(twin.landed_unit_cost.nominal, curr),
                curr_code,
                "Fixed rupee/dollar landed cost per unit (product + inbound freight + duties + packaging); stays fixed when shelf price moves.",
                editable_field="landed_unit_cost",
            ),
        )

    entries.extend(
        [
            AssumptionEntry(
                key="discount_rate_pct",
                label="Average Shelf / Promo Discount",
                category="pricing_and_cost",
                value_display=f"{twin.discount_rate_pct * 100:.1f}% (+{twin.prepaid_discount_pct * 100:.1f}% prepaid UPI)",
                numeric_value=round(twin.discount_rate_pct, 4),
                unit="%",
                provenance="FOUNDER_ESTIMATE" if twin.discount_rate_pct > 0 or twin.prepaid_discount_pct > 0 else "CATEGORY_RULE",
                source_name="Founder promo settings" if twin.discount_rate_pct > 0 else "0% undiscounted MRP default",
                data_vintage="Current",
                rationale="Discounts reduce invoiced order revenue before GST and returns.",
                is_assumed=twin.discount_rate_pct == 0 and twin.prepaid_discount_pct == 0,
                editable_field="discount_rate_pct",
            ),
            AssumptionEntry(
                key="gst_rate_pct",
                label="GST / Indirect Tax Rate",
                category="pricing_and_cost",
                value_display=f"{twin.gst_rate_pct * 100:.0f}% ({'included in price' if twin.price_includes_gst else 'added at checkout'})",
                numeric_value=round(twin.gst_rate_pct, 4),
                unit="%",
                provenance="CATEGORY_RULE" if twin.geography == "India" else "CATEGORY_RULE",
                source_name=f"Indicative India GST slab ({category_label(twin.category)})" if twin.geography == "India" else "Pass-through / 0% default",
                data_vintage="2025",
                rationale="Carved out of shelf price when tax-inclusive to compute true ex-GST Net Revenue and remitted monthly.",
                is_assumed=True,
                editable_field="gst_rate_pct",
            ),
            AssumptionEntry(
                key="working_capital_terms",
                label="Inventory & Payment Terms",
                category="capital",
                value_display=(
                    f"{twin.working_capital.target_inventory_days}d stock · "
                    f"{twin.working_capital.cod_remittance_days}d COD / {twin.working_capital.marketplace_payout_days}d mkt payout · "
                    f"{twin.working_capital.supplier_credit_days}d supplier credit"
                ),
                numeric_value=float(twin.working_capital.target_inventory_days),
                unit="days",
                provenance="CATEGORY_RULE",
                source_name=f"Working capital defaults ({category_label(twin.category)})",
                data_vintage="2025",
                rationale="Drives cash collection lags, inventory reorder outlays, and supplier payables in the 12-month cash flow schedule.",
                is_assumed=True,
            ),
        ]
    )

    entries.append(
        AssumptionEntry(
            key="starting_cash",
            label="Starting Cash Available",
            category="capital",
            value_display=_fmt_currency(twin.starting_cash, curr),
            numeric_value=round(twin.starting_cash, 2),
            unit=curr_code,
            provenance="BENCHMARK_AVG" if "starting_cash" in assumed else "FOUNDER_ESTIMATE",
            source_name="House fallback default" if "starting_cash" in assumed else "Your stated capital",
            data_vintage="Current",
            rationale="Opening cash before deducting launch setup costs (in New Idea mode).",
            is_assumed="starting_cash" in assumed,
        )
    )

    if twin.mode == BusinessMode.NEW_IDEA:
        entries.append(
            AssumptionEntry(
                key="startup_costs",
                label="One-Time Launch Setup Costs",
                category="capital",
                value_display=_fmt_currency(twin.startup_costs.total, curr),
                numeric_value=round(twin.startup_costs.total, 2),
                unit=curr_code,
                provenance="BENCHMARK_AVG" if "startup_costs" in assumed else "FOUNDER_ESTIMATE",
                source_name="Derived from order volume, channel & CAC" if "startup_costs" in assumed else "Your stated launch budget",
                data_vintage="Current",
                rationale="Upfront stock, store setup, creative samples, and paid ad test budget before regular trading.",
                is_assumed="startup_costs" in assumed,
            )
        )

    return entries
