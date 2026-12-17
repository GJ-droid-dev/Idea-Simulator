"""Working capital, inventory roll-forward, and payment-term timing helpers."""

from __future__ import annotations

from typing import List

from app.models.schemas import BusinessDigitalTwin


def split_delay_buckets(amount: float, delay_days: float) -> List[tuple[int, float]]:
    """Splits a cash flow with `delay_days` lag into (month_offset, amount) buckets.

    Example: delay_days=10 -> 2/3 settles in month_offset=0, 1/3 in month_offset=1.
    """
    if amount <= 0:
        return []
    d = max(0.0, delay_days)
    m_floor = int(d // 30)
    rem_frac = (d % 30.0) / 30.0
    same_frac = 1.0 - rem_frac
    buckets: List[tuple[int, float]] = []
    if same_frac > 0:
        buckets.append((m_floor, amount * same_frac))
    if rem_frac > 0:
        buckets.append((m_floor + 1, amount * rem_frac))
    return buckets


def effective_receivable_days(twin: BusinessDigitalTwin) -> tuple[float, float]:
    """Returns (prepaid_days, cod_days) given channel payout and payment-settlement terms."""
    wc = twin.working_capital
    if twin.primary_channel == "existing_platforms":
        return float(wc.marketplace_payout_days), float(wc.marketplace_payout_days)
    if twin.primary_channel == "omnichannel":
        prepaid = 0.5 * wc.prepaid_settlement_days + 0.5 * wc.marketplace_payout_days
        cod = 0.5 * wc.cod_remittance_days + 0.5 * wc.marketplace_payout_days
        return prepaid, cod
    return float(wc.prepaid_settlement_days), float(wc.cod_remittance_days)


def schedule_delayed_flow(
    schedule: List[float],
    current_idx: int,
    amount: float,
    delay_days: float,
) -> None:
    """Adds `amount` into future cash settlement buckets starting at `current_idx`."""
    for offset, part in split_delay_buckets(amount, delay_days):
        target_idx = current_idx + offset
        while len(schedule) <= target_idx:
            schedule.append(0.0)
        schedule[target_idx] += part


def outstanding_after(schedule: List[float], current_idx: int) -> float:
    """Sum of unsettled cash flows scheduled for months strictly after `current_idx`."""
    return sum(schedule[current_idx + 1 :]) if len(schedule) > current_idx + 1 else 0.0
