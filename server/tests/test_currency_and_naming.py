"""Regressions for the currency switch and the auto-generated venture name.

Both bugs surfaced in the UI: answering "Pan-India" mid-chat flipped the
currency, which relabelled the founder's own figures without converting them
and left the business titled after whatever category was guessed first.
"""

import pytest

from app.engine.benchmark_sql import benchmark_service
from app.models.schemas import BusinessMode, CurrencyCode, ProvenanceSource
from app.questionnaire.mapper import build_twin_from_state


def _twin(answers=None, extracted=None, base=None, mode=None):
    twin, _ = build_twin_from_state(
        answers=answers or {},
        extracted_text=extracted or {},
        base_twin=base,
        mode_override=mode,
    )
    return twin


# --- currency conversion of the founder's own figures ---

def test_founder_figures_rescale_when_currency_switches():
    usd = _twin(
        extracted={"average_order_value": 110.0, "customer_acquisition_cost": 44.0},
        mode=BusinessMode.RUNNING_BUSINESS,
    )
    assert usd.currency == CurrencyCode.USD
    assert usd.average_order_value.nominal == 110.0

    inr = _twin(extracted={"currency": CurrencyCode.INR}, base=usd, mode=BusinessMode.RUNNING_BUSINESS)
    assert inr.currency == CurrencyCode.INR

    # The founder sat above their category's AOV in USD; they must still sit
    # above it in INR rather than being relabelled at 1/17th of the benchmark.
    usd_bench = benchmark_service.get_benchmarks(usd.category, "USD")
    inr_bench = benchmark_service.get_benchmarks(inr.category, "INR")
    ratio_before = usd.average_order_value.nominal / usd_bench["average_order_value"]
    ratio_after = inr.average_order_value.nominal / inr_bench["average_order_value"]
    assert ratio_after == pytest.approx(ratio_before, rel=1e-4)
    assert inr.average_order_value.nominal > 1000  # not left at 110


def test_currency_switch_scales_cac_and_bills_too():
    usd = _twin(
        extracted={"customer_acquisition_cost": 44.0, "fixed_monthly_bills": 3400.0},
        mode=BusinessMode.RUNNING_BUSINESS,
    )
    inr = _twin(extracted={"currency": CurrencyCode.INR}, base=usd, mode=BusinessMode.RUNNING_BUSINESS)
    assert inr.customer_acquisition_cost.nominal > 300
    assert inr.fixed_monthly_bills.nominal > 20000


def test_currency_switch_leaves_ratios_and_counts_alone():
    usd = _twin(
        extracted={"return_rate": 0.14, "monthly_visitors": 18000, "site_conversion_rate": 0.018},
        mode=BusinessMode.RUNNING_BUSINESS,
    )
    inr = _twin(extracted={"currency": CurrencyCode.INR}, base=usd, mode=BusinessMode.RUNNING_BUSINESS)
    assert inr.return_rate.nominal == pytest.approx(0.14)
    assert inr.monthly_visitors.nominal == pytest.approx(18000)
    assert inr.site_conversion_rate.nominal == pytest.approx(0.018)


def test_starting_cash_scales_with_currency():
    usd = _twin(mode=BusinessMode.RUNNING_BUSINESS)
    assert usd.starting_cash == 30000.0
    inr = _twin(extracted={"currency": CurrencyCode.INR}, base=usd, mode=BusinessMode.RUNNING_BUSINESS)
    assert inr.starting_cash == 500000.0


def test_no_rescale_when_currency_is_unchanged():
    usd = _twin(extracted={"average_order_value": 110.0}, mode=BusinessMode.RUNNING_BUSINESS)
    again = _twin(base=usd, mode=BusinessMode.RUNNING_BUSINESS)
    assert again.average_order_value.nominal == 110.0
    assert again.starting_cash == usd.starting_cash


# --- venture name follows the category as it is learned ---

def test_auto_name_follows_a_later_category_answer():
    early = _twin(mode=BusinessMode.RUNNING_BUSINESS)
    assert early.venture_name == "Apparel Store"  # category not known yet

    later = _twin(answers={"s1_category": ["Home"]}, base=early, mode=BusinessMode.RUNNING_BUSINESS)
    assert later.category == "Home"
    assert later.venture_name == "Home Store"


def test_auto_name_tracks_mode_as_well():
    idea = _twin(answers={"s1_category": ["Beauty"]}, mode=BusinessMode.NEW_IDEA)
    assert idea.venture_name == "Beauty Launch Plan"
    running = _twin(answers={"s1_category": ["Beauty"]}, base=idea, mode=BusinessMode.RUNNING_BUSINESS)
    assert running.venture_name == "Beauty Store"


def test_a_name_the_founder_set_is_never_overwritten():
    base = _twin(mode=BusinessMode.RUNNING_BUSINESS)
    base.venture_name = "Nestwell Decor"
    later = _twin(answers={"s1_category": ["Home"]}, base=base, mode=BusinessMode.RUNNING_BUSINESS)
    assert later.category == "Home"
    assert later.venture_name == "Nestwell Decor"


def test_name_survives_a_currency_switch():
    usd = _twin(answers={"s1_category": ["Home"]}, mode=BusinessMode.RUNNING_BUSINESS)
    assert usd.venture_name == "Home Store"
    inr = _twin(
        answers={"s1_category": ["Home"]},
        extracted={"currency": CurrencyCode.INR},
        base=usd,
        mode=BusinessMode.RUNNING_BUSINESS,
    )
    assert inr.venture_name == "Home Store"
    assert inr.currency == CurrencyCode.INR
