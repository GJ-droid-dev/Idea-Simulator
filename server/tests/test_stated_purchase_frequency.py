"""The founder is asked how often a customer buys. Use the answer.

s3_frequency - "How frequently do you expect a customer to buy?" - was asked on
every run, stored, saved to history, and read by nothing. The engine meanwhile
took its repeat rate from a 2011 UK gift wholesaler's transaction log, one global
figure copied unchanged to all six categories, while the founder sat there being
asked the very thing it was standing in for.

Repeat purchase is the largest single lever in the model: CAC is paid per new
customer, so the share of orders that are not someone's first decides how much ad
spend the month carries. Answering "monthly" rather than "one-time purchase" is
worth more to a Home seller's forecast than every other input combined.

Which is exactly why the answer has to be visibly theirs - it shows on Our
Understanding against the category average, and the result tabs stay shut until
they have looked at it.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.engine.benchmark_sql import repeat_order_share_from_frequency
from app.engine.calculator import run_full_simulation
from app.models.schemas import BusinessMode
from app.questionnaire.mapper import build_twin_from_state

TRADING = {"s1_stage": "already_selling", "s1_category": ["Home"], "s1_geography": "pan_india"}
UCI_RATE = 0.6558  # the category repeat rate the benchmarks still carry


def _twin(**extra):
    twin, _ = build_twin_from_state(answers={**TRADING, **extra}, extracted_text={})
    return twin


# --- the conversion itself ---------------------------------------------------


@pytest.mark.parametrize(
    "frequency,expected",
    [("monthly", 0.8783), ("quarterly", 0.3961), ("yearly", 0.0), ("one_time", 0.0)],
)
def test_frequency_converts_to_a_share_of_repeat_orders(frequency, expected):
    assert repeat_order_share_from_frequency(frequency, UCI_RATE) == expected


def test_quarterly_lands_on_the_benchmark_it_replaces():
    """A sanity check on the formulation, not a coincidence worth breaking.

    The UCI population behaves like a business whose customers buy about twice a
    year, so a founder who says "every 3-6 months" should land where the benchmark
    already was. If this drifts, the conversion has changed meaning.
    """
    assert repeat_order_share_from_frequency("quarterly", UCI_RATE) == 0.3961


def test_a_non_answer_leaves_the_benchmark_alone():
    assert repeat_order_share_from_frequency("not_sure", UCI_RATE) is None
    assert repeat_order_share_from_frequency("", UCI_RATE) is None
    assert repeat_order_share_from_frequency("something_else", UCI_RATE) is None


def test_one_time_means_no_repeats_whatever_the_category_does():
    assert repeat_order_share_from_frequency("one_time", 0.95) == 0.0


def test_the_share_can_never_reach_certainty():
    assert repeat_order_share_from_frequency("monthly", 1.0) <= 0.95


def test_every_catalog_option_is_handled():
    """A new option added in the admin editor must not silently mean "not sure"."""
    from app.questionnaire.catalog import QUESTION_CATALOG

    for option in QUESTION_CATALOG["s3_frequency"].options:
        result = repeat_order_share_from_frequency(option.id, UCI_RATE)
        if option.id == "not_sure":
            assert result is None
        else:
            assert result is not None, f"{option.id} is asked but falls through to the benchmark"


# --- what reaches the twin ---------------------------------------------------


def test_the_answer_beats_the_benchmark():
    assert _twin(s3_frequency="monthly").repeat_order_share == 0.8783
    assert _twin().repeat_order_share == 0.3961


def test_an_answered_frequency_is_not_listed_as_assumed():
    assert "repeat_order_share" not in _twin(s3_frequency="monthly").assumed_fields
    assert "repeat_order_share" not in _twin(s3_frequency="one_time").assumed_fields


def test_not_sure_falls_back_and_says_so():
    twin = _twin(s3_frequency="not_sure")
    assert twin.repeat_order_share == 0.3961
    assert "repeat_order_share" in twin.assumed_fields


def test_an_unanswered_question_falls_back_and_says_so():
    assert "repeat_order_share" in _twin().assumed_fields


def _launch_plan_expecting_returns():
    twin, _ = build_twin_from_state(
        answers={"s1_stage": "just_idea", "s1_category": ["Home"], "s3_frequency": "monthly"},
        extracted_text={},
    )
    return twin


def test_a_plan_that_says_customers_return_is_believed():
    """This answer used to be discarded for anything not yet trading, because a
    plan on paper has nobody to re-sell to.

    That is true of its first month, and the projection still holds month 1 at
    zero. But this field feeds the single steady-state month, which runs at the
    full order rate - months after launch. Zero there put the launch month's
    behaviour on the settled month's volume, and the cash-leak card told a
    founder who had said customers return that nobody comes back, beside a
    table showing that they do.
    """
    twin = _launch_plan_expecting_returns()
    assert twin.mode == BusinessMode.NEW_IDEA
    assert twin.repeat_order_share > 0.0
    # Their answer, so no benchmark badge on it.
    assert "repeat_order_share" not in twin.assumed_fields


def test_the_first_month_still_has_nobody_to_re_sell_to():
    """The part of the old rule that was right, kept where it belongs."""
    from app.engine.calculator import run_full_simulation

    months = run_full_simulation(_launch_plan_expecting_returns()).projections_12m["baseline"].months
    assert months[0].repeat_orders == 0
    assert months[0].repeat_order_share_effective == 0.0
    # and the base builds from there rather than arriving all at once
    assert months[1].repeat_orders > 0
    assert months[5].repeat_orders > months[1].repeat_orders


def test_the_steady_month_and_the_schedule_no_longer_contradict_each_other():
    """The cash-leak card reads the single steady-state month; the 12-month
    table reads the projection. One said every order was a first order while
    the other showed repeat buyers in the same month."""
    from app.engine.calculator import run_full_simulation

    result = run_full_simulation(_launch_plan_expecting_returns())
    full_rate_month = result.projections_12m["baseline"].months[3]  # month 4
    assert full_rate_month.repeat_orders > 0
    assert result.baseline.repeat_orders > 0


# --- what it does to the forecast --------------------------------------------


def test_repeat_buyers_cut_the_ad_bill():
    monthly = run_full_simulation(_twin(s3_frequency="monthly")).baseline
    one_time = run_full_simulation(_twin(s3_frequency="one_time")).baseline
    assert monthly.ad_spend < one_time.ad_spend
    assert monthly.net_monthly_profit > one_time.net_monthly_profit


def test_the_answer_moves_the_forecast_enough_to_be_worth_asking():
    """If this were a rounding error the question would not be worth a founder's time."""
    monthly = run_full_simulation(_twin(s3_frequency="monthly")).baseline
    one_time = run_full_simulation(_twin(s3_frequency="one_time")).baseline
    assert monthly.net_monthly_profit - one_time.net_monthly_profit > 100_000


def test_saying_quarterly_changes_nothing_against_the_old_default():
    """The replacement is not a silent uplift: the midpoint answer is where we were."""
    stated = run_full_simulation(_twin(s3_frequency="quarterly")).baseline
    benchmark = run_full_simulation(_twin()).baseline
    assert stated.net_monthly_profit == benchmark.net_monthly_profit
