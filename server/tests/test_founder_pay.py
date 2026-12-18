"""What the founder draws for themselves.

Nothing asked this at any stage. A business run from home reported a profit while
the founder worked unpaid, and the figure read as earnings when it was really
earnings plus their own uncosted labour.

It folds into fixed_monthly_bills rather than becoming a cost of its own, so the
engine keeps one bills term and the confirm screen keeps one number to edit. That
makes double-counting the thing to guard: the bills question is worded to exclude
the founder's own pay, and these tests hold the two apart.
"""

import json

import pytest

from app.engine.calculator import run_full_simulation
from app.questionnaire.catalog import CORE_SEQUENCE, QUESTION_CATALOG
from app.questionnaire.mapper import build_twin_from_state
from app.questionnaire.store import QuestionStore
from app.questionnaire.tracker import _pick_next_question

BASE = {
    "s1_stage": "just_idea",
    "s1_category": ["Home"],
    "s1_geography": "pan_india",
    "s1_cod_share": "mostly_prepaid",
    "s1_business_type": "direct_selling",
    "s1_fu_direct": "own_mfg",
    "s1_channel": "social_media",
    "s2_evidence": "pre_orders",
    "s2_actual_returns": "under_5",
    "s2_market_size": "medium_1m",
    "s3_customer_understanding": "interviews_6_20",
    "s3_frequency": "quarterly",
    "s4_differentiation": "personalization",
    "s4_market_crowding": "emerging",
    "s5_aov_range_inr": "1000_2500",
    "s5_exact_aov": 1200,
    "s5_margin_range": "55_75",
    "s5_discount_rate": "no_discount",
    "s5_packing_capacity": "25_50",
    "s6_paid_traffic_share": "mostly_organic",
    "s6_monthly_bills": 30000,
    "s6_founder_pay": 0,
    "s6_starting_capital": 300000,
    "s6_launch_spend": 80000,
}


def _bills(**extra) -> float:
    twin, _ = build_twin_from_state(dict(BASE, **extra), {})
    return twin.fixed_monthly_bills.nominal


# --------------------------------------------------------------------------
# the question exists and gets asked
# --------------------------------------------------------------------------


def test_everyone_is_asked_what_they_pay_themselves():
    answers, asked = {}, []
    for _ in range(80):
        card = _pick_next_question(dict(answers), "INR")
        if card is None:
            break
        asked.append(card.question_id)
        answers[card.question_id] = BASE[card.question_id]
    assert "s6_founder_pay" in asked


def test_it_is_asked_of_a_trading_store_too():
    answers, asked = {}, []
    give = dict(BASE, s1_stage="already_selling", s2_actual_orders=200, s2_actual_marketing=40000)
    for _ in range(80):
        card = _pick_next_question(dict(answers), "INR")
        if card is None:
            break
        asked.append(card.question_id)
        answers[card.question_id] = give[card.question_id]
    assert "s6_founder_pay" in asked


def test_it_is_asked_right_after_the_bills_it_belongs_to():
    bills = CORE_SEQUENCE.index("s6_monthly_bills")
    assert CORE_SEQUENCE[bills + 1] == "s6_founder_pay"


def test_zero_is_an_allowed_answer():
    """Taking nothing is the common case and must not be mistaken for unanswered."""
    assert QUESTION_CATALOG["s6_founder_pay"].numeric_min == 0


def test_not_sure_is_available():
    card = QUESTION_CATALOG["s6_founder_pay"]
    assert any(o.is_not_sure for o in card.options)


# --------------------------------------------------------------------------
# double counting - the whole risk of folding it into bills
# --------------------------------------------------------------------------


def test_pay_is_added_to_the_other_bills_exactly_once():
    assert _bills(s6_monthly_bills=30000, s6_founder_pay=25000) == pytest.approx(55000)


def test_zero_pay_leaves_the_bills_alone():
    assert _bills(s6_monthly_bills=30000, s6_founder_pay=0) == pytest.approx(30000)


def test_an_unanswered_pay_question_leaves_the_bills_alone():
    answers = {k: v for k, v in BASE.items() if k != "s6_founder_pay"}
    twin, _ = build_twin_from_state(answers, {})
    assert twin.fixed_monthly_bills.nominal == pytest.approx(30000)


def test_not_sure_adds_nothing():
    assert _bills(s6_monthly_bills=30000, s6_founder_pay="not_sure") == pytest.approx(30000)


def test_a_negative_wage_cannot_reduce_the_bills():
    assert _bills(s6_monthly_bills=30000, s6_founder_pay=-5000) == pytest.approx(30000)


def test_the_bills_question_says_it_excludes_the_founders_own_pay():
    """The only thing stopping a founder counting themselves twice."""
    prompt = QUESTION_CATALOG["s6_monthly_bills"].prompt
    assert "not your own pay" in prompt


# --------------------------------------------------------------------------
# it reaches the P&L, and the screen can tell
# --------------------------------------------------------------------------


def test_paying_yourself_reduces_the_profit_by_what_you_pay():
    def net(**extra):
        twin, _ = build_twin_from_state(dict(BASE, **extra), {})
        twin.landed_unit_cost.nominal = 298.0
        twin.cogs_percentage.nominal = 298.0 / (1200 / 1.18)
        return run_full_simulation(twin).baseline.net_monthly_profit

    unpaid = net(s6_founder_pay=0)
    paid = net(s6_founder_pay=25000)
    assert unpaid - paid == pytest.approx(25000, abs=1)


def test_the_twin_records_the_wage_so_the_screen_can_say_so():
    twin, _ = build_twin_from_state(dict(BASE, s6_founder_pay=25000), {})
    assert twin.founder_monthly_pay == pytest.approx(25000)


def test_the_twin_records_zero_when_nothing_is_taken():
    twin, _ = build_twin_from_state(dict(BASE, s6_founder_pay=0), {})
    assert twin.founder_monthly_pay == 0


def test_the_source_note_says_whether_a_wage_is_inside():
    with_pay, _ = build_twin_from_state(dict(BASE, s6_founder_pay=25000), {})
    without, _ = build_twin_from_state(dict(BASE, s6_founder_pay=0), {})
    assert "paying yourself" not in without.fixed_monthly_bills.source_note
    assert "nothing in them for your own time" in without.fixed_monthly_bills.source_note
    assert "including what you pay yourself" in with_pay.fixed_monthly_bills.source_note


def test_a_wage_given_without_other_bills_still_says_the_rest_is_ours():
    answers = {k: v for k, v in BASE.items() if k != "s6_monthly_bills"}
    twin, _ = build_twin_from_state(dict(answers, s6_founder_pay=25000), {})
    assert twin.founder_monthly_pay == pytest.approx(25000)
    assert "category average" in twin.fixed_monthly_bills.source_note


# --------------------------------------------------------------------------
# the migration, for the third wording of the bills card
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    "live_prompt",
    [
        "What do you pay every month whether you sell anything or not? "
        "Rent, salaries, electricity, software, accounting.",
        "What will you pay every month whether you sell anything or not? "
        "Rent, salaries, electricity, software, accounting.",
    ],
)
def test_any_superseded_bills_wording_lands_on_the_current_one(tmp_path, live_prompt):
    """A card can be reworded more than once and an environment can be sitting
    on any version, so one predecessor is not enough."""
    path = tmp_path / "questions.json"
    card = QUESTION_CATALOG["s6_monthly_bills"].model_copy(deep=True)
    card.prompt = live_prompt
    path.write_text(json.dumps({"questions": [json.loads(card.model_dump_json())]}))

    migrated = QuestionStore(path).as_dict()["s6_monthly_bills"]
    assert migrated.prompt == QUESTION_CATALOG["s6_monthly_bills"].prompt
    assert "not your own pay" in migrated.prompt


def test_the_new_question_reaches_a_store_that_predates_it(tmp_path):
    path = tmp_path / "questions.json"
    path.write_text(json.dumps({"questions": []}))
    assert "s6_founder_pay" in QuestionStore(path).as_dict()


def test_an_admin_rewrite_of_the_bills_card_still_survives(tmp_path):
    path = tmp_path / "questions.json"
    card = QUESTION_CATALOG["s6_monthly_bills"].model_copy(deep=True)
    card.prompt = "Har mahine ka kharcha kitna hai?"
    path.write_text(json.dumps({"questions": [json.loads(card.model_dump_json())]}))
    assert QuestionStore(path).as_dict()["s6_monthly_bills"].prompt == "Har mahine ka kharcha kitna hai?"
