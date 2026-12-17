"""Pre-revenue (New Idea) monthly ramp, cohort repeat buildup, and launch capex logic."""

from __future__ import annotations

from typing import Any, Dict

from app.engine.benchmark_sql import repeat_order_share_from_frequency
from app.models.schemas import BusinessDigitalTwin

# Pre-launch stores ramp traffic across the first quarter before hitting full run-rate.
PRE_REVENUE_RAMP = {1: 0.35, 2: 0.60, 3: 0.85}


def resolve_target_repeat_share(
    twin: BusinessDigitalTwin, bench: Dict[str, Any]
) -> float:
    """Expected steady-state repeat order share once a launched store builds a customer base."""
    freq = (twin.questionnaire_answers or {}).get("s3_frequency")
    if isinstance(freq, str):
        mapped = repeat_order_share_from_frequency(
            freq, float(bench.get("repeat_purchase_rate", 0.0))
        )
        if mapped is not None:
            return mapped
    return float(bench.get("repeat_order_share", 0.0))


def pre_revenue_month_inputs(
    twin: BusinessDigitalTwin,
    month: int,
    base_visitors: float,
    growth_rate: float,
    target_repeat_share: float,
) -> tuple[float, float, float, float]:
    """Returns (ramp_factor, visitors, effective_repeat_share, capex_setup_outflow) for month 1..12."""
    if month in PRE_REVENUE_RAMP:
        ramp_factor = PRE_REVENUE_RAMP[month]
        visitors = base_visitors * ramp_factor
    else:
        ramp_factor = 1.0
        visitors = base_visitors * ((1.0 + growth_rate) ** (month - 4))

    # Month 1 has zero prior customers; cohort repeat orders build smoothly over months 2-7.
    if month <= 1 or target_repeat_share <= 0:
        repeat_share = 0.0
    else:
        repeat_share = target_repeat_share * min(1.0, (month - 1) / 6.0)

    # Initial inventory is purchased and tracked via working capital so it is never double-counted.
    capex_setup_outflow = (
        twin.startup_costs.store_and_tech_setup
        + twin.startup_costs.creative_and_samples
        + twin.startup_costs.launch_marketing_test
        if month == 1
        else 0.0
    )

    return ramp_factor, max(0.0, visitors), min(0.95, max(0.0, repeat_share)), capex_setup_outflow
