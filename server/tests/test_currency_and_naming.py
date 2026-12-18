"""Regressions for the currency switch and the auto-generated venture name.

Both bugs surfaced in the UI: answering "Pan-India" mid-chat flipped the
currency, which relabelled the founder's own figures without converting them
and left the business titled after whatever category was guessed first.

These tests pin USD explicitly on the starting twin. The house default is INR,
so taking the USD side implicitly would make the switch under test a no-op.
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
        extracted={
            "currency": CurrencyCode.USD,
            "average_order_value": 110.0,
            "customer_acquisition_cost": 44.0,
        },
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
        extracted={
            "currency": CurrencyCode.USD,
            "customer_acquisition_cost": 44.0,
            "fixed_monthly_bills": 3400.0,
        },
        mode=BusinessMode.RUNNING_BUSINESS,
    )
    inr = _twin(extracted={"currency": CurrencyCode.INR}, base=usd, mode=BusinessMode.RUNNING_BUSINESS)
    assert inr.customer_acquisition_cost.nominal > 300
    assert inr.fixed_monthly_bills.nominal > 20000


def test_currency_switch_leaves_ratios_and_counts_alone():
    usd = _twin(
        extracted={
            "currency": CurrencyCode.USD,
            "return_rate": 0.14,
            "monthly_visitors": 18000,
            "site_conversion_rate": 0.018,
        },
        mode=BusinessMode.RUNNING_BUSINESS,
    )
    inr = _twin(extracted={"currency": CurrencyCode.INR}, base=usd, mode=BusinessMode.RUNNING_BUSINESS)
    assert inr.return_rate.nominal == pytest.approx(0.14)
    assert inr.monthly_visitors.nominal == pytest.approx(18000)
    assert inr.site_conversion_rate.nominal == pytest.approx(0.018)


def test_starting_cash_scales_with_currency():
    usd = _twin(extracted={"currency": CurrencyCode.USD}, mode=BusinessMode.RUNNING_BUSINESS)
    assert usd.starting_cash == 30000.0
    inr = _twin(extracted={"currency": CurrencyCode.INR}, base=usd, mode=BusinessMode.RUNNING_BUSINESS)
    assert inr.starting_cash == 500000.0


def test_no_rescale_when_currency_is_unchanged():
    usd = _twin(
        extracted={"currency": CurrencyCode.USD, "average_order_value": 110.0},
        mode=BusinessMode.RUNNING_BUSINESS,
    )
    again = _twin(base=usd, mode=BusinessMode.RUNNING_BUSINESS)
    assert again.average_order_value.nominal == 110.0
    assert again.starting_cash == usd.starting_cash


# --- the venture name is a placeholder until a founder gives one ---

def test_an_unnamed_business_is_not_named_after_its_benchmark_key():
    early = _twin(mode=BusinessMode.RUNNING_BUSINESS)
    # This used to read "General Store", then "Home Store" once a category was
    # picked: the benchmark key set in the heading as if it were a name somebody
    # chose. A candle maker got "Home Launch Plan" and could not tell whether the
    # app had understood anything at all.
    assert early.venture_name == "Your store"
    assert "category" in early.assumed_fields

    later = _twin(answers={"s1_category": ["Home"]}, base=early, mode=BusinessMode.RUNNING_BUSINESS)
    assert later.category == "Home"
    assert later.venture_name == "Your store"


def test_auto_name_tracks_mode_as_well():
    idea = _twin(answers={"s1_category": ["Beauty"]}, mode=BusinessMode.NEW_IDEA)
    assert idea.venture_name == "Your launch plan"
    running = _twin(answers={"s1_category": ["Beauty"]}, base=idea, mode=BusinessMode.RUNNING_BUSINESS)
    assert running.venture_name == "Your store"


def test_a_name_left_over_from_the_old_wording_still_follows_the_mode():
    """A twin saved before the wording changed carries "Home Store".

    No founder typed that, so it must not be mistaken for a chosen name and
    frozen - otherwise every founder who opened the app before this change keeps
    the old heading for good.
    """
    base = _twin(answers={"s1_category": ["Home"]}, mode=BusinessMode.RUNNING_BUSINESS)
    base.venture_name = "Home Store"
    later = _twin(answers={"s1_category": ["Home"]}, base=base, mode=BusinessMode.NEW_IDEA)
    assert later.venture_name == "Your launch plan"

    plan = _twin(answers={"s1_category": ["Beauty"]}, mode=BusinessMode.NEW_IDEA)
    plan.venture_name = "Beauty Launch Plan"
    now_running = _twin(answers={"s1_category": ["Beauty"]}, base=plan, mode=BusinessMode.RUNNING_BUSINESS)
    assert now_running.venture_name == "Your store"


def test_a_name_the_founder_set_is_never_overwritten():
    base = _twin(mode=BusinessMode.RUNNING_BUSINESS)
    base.venture_name = "Nestwell Decor"
    later = _twin(answers={"s1_category": ["Home"]}, base=base, mode=BusinessMode.RUNNING_BUSINESS)
    assert later.category == "Home"
    assert later.venture_name == "Nestwell Decor"


def test_name_survives_a_currency_switch():
    usd = _twin(answers={"s1_category": ["Home"]}, mode=BusinessMode.RUNNING_BUSINESS)
    assert usd.venture_name == "Your store"
    inr = _twin(
        answers={"s1_category": ["Home"]},
        extracted={"currency": CurrencyCode.INR},
        base=usd,
        mode=BusinessMode.RUNNING_BUSINESS,
    )
    assert inr.venture_name == "Your store"
    assert inr.currency == CurrencyCode.INR


# --- the house default ---

def test_currency_defaults_to_inr_when_nothing_says_otherwise():
    """Most VentureSim founders are in India, so INR is the default rather
    than something the founder has to switch to."""
    twin = _twin(mode=BusinessMode.RUNNING_BUSINESS)
    assert twin.currency == CurrencyCode.INR
    assert twin.geography == "India"
    # and the figures are the INR-scaled ones, not USD numbers relabelled
    assert twin.starting_cash == 500000.0


def test_an_explicit_dollar_sign_still_wins_over_the_default():
    twin = _twin(extracted={"currency": CurrencyCode.USD}, mode=BusinessMode.RUNNING_BUSINESS)
    assert twin.currency == CurrencyCode.USD
    assert twin.starting_cash == 30000.0


def test_benchmarks_come_back_in_inr_by_default():
    assert benchmark_service.get_benchmarks("Apparel") == benchmark_service.get_benchmarks(
        "Apparel", "INR"
    )


# --- what the progress strip reads ---

def test_intake_reports_the_shape_of_the_questionnaire():
    """A percentage alone cannot tell a founder what is left, so the reply
    carries the counts the client shows beside the bar."""
    from app.models.schemas import ChatMessageInput
    from app.questionnaire.tracker import process_chat_turn

    res = process_chat_turn(
        ChatMessageInput(message="I want to start a natural skincare brand in India")
    )
    assert res.total_questions > 0
    assert res.total_stages > 0
    assert 0 <= res.answered_count <= res.total_questions
    # the percentage and the counts must not contradict each other
    if not res.ready_for_forecast:
        assert res.progress_pct == min(
            95, int((res.answered_count / res.total_questions) * 100)
        )


def test_the_usd_only_question_drops_out_of_the_total_for_inr():
    """The AOV question exists in a rupee and a dollar form; only one applies,
    so the denominator the founder sees must not count both."""
    from app.questionnaire.tracker import _count_applicable_roots

    assert _count_applicable_roots(CurrencyCode.INR) == _count_applicable_roots(
        CurrencyCode.USD
    )
