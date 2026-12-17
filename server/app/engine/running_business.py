"""Existing business (Running Business) monthly trajectory and steady-state logic."""

from __future__ import annotations

from app.models.schemas import BusinessDigitalTwin


def running_business_month_inputs(
    twin: BusinessDigitalTwin,
    month: int,
    base_visitors: float,
    growth_rate: float,
    repeat_share_override: float | None = None,
) -> tuple[float, float, float, float]:
    """Returns (ramp_factor, visitors, effective_repeat_share, capex_setup_outflow) for month 1..12."""
    ramp_factor = 1.0
    visitors = base_visitors * ((1.0 + growth_rate) ** (month - 1))
    repeat_share = (
        repeat_share_override if repeat_share_override is not None else twin.repeat_order_share
    )
    return ramp_factor, max(0.0, visitors), min(0.95, max(0.0, repeat_share)), 0.0
