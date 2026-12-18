"""A launch plan must be able to state its fixed bills and its return rate.

Both questions used to be follow-ups of "already selling", so a founder with an
idea was never asked either one and was handed the category's 14% returns and an
assumed 48,000 of bills - then shown both as though they had said them.

The second part is the one that bites. Two workers at 10,000 each is the
difference between month 1 reading as a profit and reading as a loss, and there
was nowhere in the questionnaire to put it.
"""

import json

import pytest

from app.models.schemas import OptionItem
from app.questionnaire.catalog import PROMOTED_TO_ROOT, QUESTION_CATALOG
from app.questionnaire.mapper import build_twin_from_state
from app.questionnaire.store import QuestionStore
from app.questionnaire.tracker import _pick_next_question

LAUNCH_PLAN = {
    "s1_stage": "just_idea",
    "s1_category": ["Home"],
    "s1_geography": "pan_india",
    "s1_cod_share": "mostly_prepaid",
    "s1_business_type": "direct_selling",
    "s1_fu_direct": "own_mfg",
    "s1_channel": "social_media",
    "s2_evidence": "pre_orders",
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
    "s6_founder_pay": 0,
    "s6_starting_capital": 300000,
    "s6_launch_spend": 80000,
}


def _walk(answers_to_give: dict) -> list[str]:
    """Every question the tracker asks, in order, for one set of answers."""
    answers: dict = {}
    asked: list[str] = []
    for _ in range(80):
        card = _pick_next_question(dict(answers), "INR")
        if card is None:
            break
        asked.append(card.question_id)
        if card.question_id not in answers_to_give:
            pytest.fail(
                f"walk reached {card.question_id}, which this test does not answer"
            )
        answers[card.question_id] = answers_to_give[card.question_id]
    return asked


# --------------------------------------------------------------------------
# the gap itself
# --------------------------------------------------------------------------


@pytest.mark.parametrize("qid", sorted(PROMOTED_TO_ROOT))
def test_a_launch_plan_is_asked_both_questions(qid):
    asked = _walk(
        dict(LAUNCH_PLAN, s2_actual_returns="under_5", s6_monthly_bills=30000)
    )
    assert qid in asked, f"{qid} is still not asked of a launch plan"


@pytest.mark.parametrize("qid", sorted(PROMOTED_TO_ROOT))
def test_neither_is_gated_behind_already_selling(qid):
    card = QUESTION_CATALOG[qid]
    assert card.is_follow_up is False
    assert card.parent_question_id is None
    assert card.trigger_option_id is None


@pytest.mark.parametrize("qid", sorted(PROMOTED_TO_ROOT))
def test_a_trading_store_is_asked_each_exactly_once(qid):
    """Promoting a follow-up must not ask the store that always got it twice."""
    trading = dict(
        LAUNCH_PLAN,
        s1_stage="already_selling",
        s2_actual_returns="10_20",
        s6_monthly_bills=55000,
        s2_actual_orders=200,
        s2_actual_marketing=40000,
    )
    asked = _walk(trading)
    assert asked.count(qid) == 1, f"{qid} asked {asked.count(qid)} times"


# --------------------------------------------------------------------------
# the answers have to reach the engine
# --------------------------------------------------------------------------


def test_the_two_workers_reach_the_p_and_l():
    """20,000 of wages a founder knows about must land in fixed bills."""
    twin, _ = build_twin_from_state(
        dict(LAUNCH_PLAN, s6_monthly_bills=30000), {}
    )
    assert twin.fixed_monthly_bills.nominal == pytest.approx(30000)


def test_a_made_to_order_return_rate_reaches_the_p_and_l():
    twin, _ = build_twin_from_state(
        dict(LAUNCH_PLAN, s2_actual_returns="under_5"), {}
    )
    assert twin.return_rate.nominal == pytest.approx(0.03)


def test_stating_both_moves_the_monthly_profit():
    """Together they are worth more than either alone - the point of the fix."""
    from app.engine.calculator import run_full_simulation

    def net(answers):
        twin, _ = build_twin_from_state(answers, {})
        twin.landed_unit_cost.nominal = 298.0
        twin.cogs_percentage.nominal = 298.0 / (1200 / 1.18)
        return run_full_simulation(twin).baseline.net_monthly_profit

    benchmarks = net(LAUNCH_PLAN)
    stated = net(dict(LAUNCH_PLAN, s2_actual_returns="under_5", s6_monthly_bills=30000))
    # 48,000 of assumed bills and 14% assumed returns against 30,000 and 3%:
    # about 45,000 a month that the founder could not previously tell us.
    assert stated - benchmarks > 40000


# --------------------------------------------------------------------------
# provenance: a benchmark must never wear the founder's badge
# --------------------------------------------------------------------------


def test_an_unanswered_figure_is_marked_as_ours():
    twin, _ = build_twin_from_state(LAUNCH_PLAN, {})
    assert "return_rate" in twin.assumed_fields
    assert "fixed_monthly_bills" in twin.assumed_fields


def test_not_sure_is_marked_as_ours():
    twin, _ = build_twin_from_state(
        dict(LAUNCH_PLAN, s2_actual_returns="not_sure", s6_monthly_bills="not_sure"), {}
    )
    assert twin.return_rate.nominal == pytest.approx(0.14)
    assert "return_rate" in twin.assumed_fields
    assert "fixed_monthly_bills" in twin.assumed_fields


def test_an_answered_figure_is_marked_as_the_founders():
    twin, _ = build_twin_from_state(
        dict(LAUNCH_PLAN, s2_actual_returns="under_5", s6_monthly_bills=30000), {}
    )
    assert "return_rate" not in twin.assumed_fields
    assert "fixed_monthly_bills" not in twin.assumed_fields


# --------------------------------------------------------------------------
# the migration - a deployed store keeps its own cards
# --------------------------------------------------------------------------


def _store_holding_the_old_gated_cards(tmp_path):
    """A store as it exists in an environment that booted before this change."""
    path = tmp_path / "questions.json"
    cards = []
    for qid in sorted(PROMOTED_TO_ROOT):
        card = QUESTION_CATALOG[qid].model_copy(deep=True)
        card.is_follow_up = True
        card.parent_question_id = "s1_stage"
        card.trigger_option_id = "already_selling,existing_expanding"
        cards.append(json.loads(card.model_dump_json()))
    path.write_text(json.dumps({"questions": cards}))
    return path


@pytest.mark.parametrize("qid", sorted(PROMOTED_TO_ROOT))
def test_a_deployed_store_is_migrated_on_load(tmp_path, qid):
    """The bug that needed a second PR last time: reconcile only ever adds."""
    store = QuestionStore(_store_holding_the_old_gated_cards(tmp_path))
    card = store.as_dict()[qid]
    assert card.is_follow_up is False
    assert card.parent_question_id is None
    assert card.trigger_option_id is None


def test_the_migration_is_idempotent(tmp_path):
    path = _store_holding_the_old_gated_cards(tmp_path)
    QuestionStore(path)
    once = path.read_text()
    QuestionStore(path)
    assert path.read_text() == once


def test_the_migration_keeps_an_admins_own_wording(tmp_path):
    """Only the gating is rewritten. Wording is the admin's to own."""
    path = tmp_path / "questions.json"
    card = QUESTION_CATALOG["s6_monthly_bills"].model_copy(deep=True)
    card.is_follow_up = True
    card.parent_question_id = "s1_stage"
    card.trigger_option_id = "already_selling,existing_expanding"
    card.prompt = "Har mahine ka kharcha kitna hai?"
    path.write_text(json.dumps({"questions": [json.loads(card.model_dump_json())]}))

    migrated = QuestionStore(path).as_dict()["s6_monthly_bills"]
    assert migrated.prompt == "Har mahine ka kharcha kitna hai?"
    assert migrated.is_follow_up is False


def test_a_card_that_is_already_a_root_is_left_alone(tmp_path):
    path = tmp_path / "questions.json"
    card = QUESTION_CATALOG["s2_actual_returns"].model_copy(deep=True)
    card.options = [*card.options, OptionItem(id="extra", label="Added by an admin")]
    path.write_text(json.dumps({"questions": [json.loads(card.model_dump_json())]}))

    migrated = QuestionStore(path).as_dict()["s2_actual_returns"]
    assert migrated.is_follow_up is False
    assert any(o.id == "extra" for o in migrated.options)


def test_the_migration_ignores_a_question_the_store_does_not_have(tmp_path):
    path = tmp_path / "questions.json"
    path.write_text(json.dumps({"questions": []}))
    store = QuestionStore(path)
    for qid in PROMOTED_TO_ROOT:
        assert store.as_dict()[qid].is_follow_up is False


# --------------------------------------------------------------------------
# wording has to carry both readings now
# --------------------------------------------------------------------------


def test_the_bills_question_is_not_worded_for_a_trading_store_only():
    """One card now goes to a shop with a year of data and to an idea with none."""
    prompt = QUESTION_CATALOG["s6_monthly_bills"].prompt
    assert "What will you pay" in prompt
    assert "salaries" in prompt.lower()


def test_both_questions_have_a_not_sure_escape():
    for qid in PROMOTED_TO_ROOT:
        card = QUESTION_CATALOG[qid]
        assert any(o.is_not_sure for o in card.options), qid


def test_promoting_a_card_also_rewords_it_on_a_deployed_store(tmp_path):
    """Promotion and wording are two separate migrations, and the first deploy of
    this change shipped only the first - production ended up asking a founder with
    no shop, in the present tense, what already comes back to them."""
    path = tmp_path / "questions.json"
    live = {
        "s2_actual_returns": "Out of every 100 orders, how many come back to you?",
        "s6_monthly_bills": (
            "What do you pay every month whether you sell anything or not? "
            "Rent, salaries, electricity, software, accounting."
        ),
    }
    cards = []
    for qid, prompt in live.items():
        card = QUESTION_CATALOG[qid].model_copy(deep=True)
        card.prompt = prompt
        cards.append(json.loads(card.model_dump_json()))
    path.write_text(json.dumps({"questions": cards}))

    migrated = QuestionStore(path).as_dict()
    for qid in live:
        assert migrated[qid].prompt == QUESTION_CATALOG[qid].prompt, qid


def test_the_bills_question_asks_a_plan_what_it_will_pay_not_what_it_pays():
    prompt = QUESTION_CATALOG["s6_monthly_bills"].prompt
    assert prompt.startswith("What will you pay")
