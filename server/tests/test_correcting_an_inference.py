"""An answer the app guessed must be correctable; one the founder gave must not be lost.

The intake chat inferred answers from a founder's words - seven of them from one
sentence in the reported case - and then refused to change its mind. The merge
was guarded by `if qid not in answers`, so once a question had any answer, the
founder saying "actually no, it's kitchen storage, not clothes" was ignored and
the question was never asked again, because an answered question is skipped.

The guess was also invisible. `extracted_slots_summary` came back on every turn
and the client rendered it nowhere, so a wrong category shaped the entire
forecast without ever appearing on screen.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.models.schemas import ChatMessageInput
from app.questionnaire.tracker import INFERRED, SELECTED, process_chat_turn


def _turn(**kw):
    return process_chat_turn(ChatMessageInput(**kw))


# --- a guess can be revised ------------------------------------------------


def test_a_later_message_overrides_an_earlier_guess():
    """The reported bug: 'leggings' then 'kitchen storage' used to stay Apparel."""
    first = _turn(message="I sell leggings online")
    assert first.twin.category == "Apparel"
    assert first.answer_sources.get("s1_category") == INFERRED

    second = _turn(
        message="Actually no, I sell kitchen storage containers, not clothes",
        answers=first.answers,
        answer_sources=first.answer_sources,
        current_twin=first.twin,
    )
    assert second.twin.category == "Home"


def test_a_guess_is_marked_as_a_guess():
    res = _turn(message="I sell leggings online")
    inferred = {a.question_id for a in res.inferred_answers}
    assert "s1_category" in inferred
    assert all(res.answer_sources[q] == INFERRED for q in inferred)


# --- a chosen answer is protected -----------------------------------------


def test_what_the_founder_chose_is_never_overwritten():
    chosen = _turn(selected_question_id="s1_category", selected_option_ids=["Home"])
    assert chosen.answer_sources["s1_category"] == SELECTED

    later = _turn(
        message="I sell leggings and activewear",
        answers=chosen.answers,
        answer_sources=chosen.answer_sources,
        current_twin=chosen.twin,
    )
    assert later.twin.category == "Home", "a sentence must not override an explicit choice"
    assert later.answer_sources["s1_category"] == SELECTED


def test_a_chosen_answer_is_not_listed_as_a_guess():
    chosen = _turn(selected_question_id="s1_category", selected_option_ids=["Home"])
    assert "s1_category" not in {a.question_id for a in chosen.inferred_answers}


def test_the_founder_may_change_their_own_earlier_choice():
    first = _turn(selected_question_id="s1_category", selected_option_ids=["Home"])
    second = _turn(
        selected_question_id="s1_category",
        selected_option_ids=["Beauty"],
        answers=first.answers,
        answer_sources=first.answer_sources,
        current_twin=first.twin,
    )
    assert second.twin.category == "Beauty"


# --- asking to be asked again ---------------------------------------------


def test_revisiting_a_question_asks_it_again():
    first = _turn(message="I sell leggings online")
    assert "s1_category" in first.answers

    again = _turn(
        revisit_question_id="s1_category",
        answers=first.answers,
        answer_sources=first.answer_sources,
        current_twin=first.twin,
    )
    assert again.next_card is not None
    assert again.next_card.question_id == "s1_category"
    assert "s1_category" not in again.answers


def test_answering_a_revisited_question_sticks():
    first = _turn(message="I sell leggings online")
    again = _turn(
        revisit_question_id="s1_category",
        answers=first.answers,
        answer_sources=first.answer_sources,
        current_twin=first.twin,
    )
    fixed = _turn(
        selected_question_id="s1_category",
        selected_option_ids=["Home"],
        answers=again.answers,
        answer_sources=again.answer_sources,
        current_twin=again.twin,
    )
    assert fixed.twin.category == "Home"
    assert fixed.answer_sources["s1_category"] == SELECTED
    assert "s1_category" not in {a.question_id for a in fixed.inferred_answers}


def test_revisiting_something_never_answered_is_harmless():
    res = _turn(revisit_question_id="s4_market_crowding")
    assert res.answers == {}


# --- older saved conversations --------------------------------------------


def test_answers_saved_before_sources_existed_are_treated_as_the_founders():
    """No source recorded means the cautious reading: assume they chose it."""
    res = _turn(
        message="I sell leggings and activewear",
        answers={"s1_category": ["Home"]},  # no answer_sources at all
    )
    assert res.twin.category == "Home"
    assert res.answer_sources["s1_category"] == SELECTED


# --- what the founder is shown --------------------------------------------


def test_each_guess_is_described_in_words_not_ids():
    res = _turn(message="I sell leggings online")
    by_id = {a.question_id: a for a in res.inferred_answers}
    # Read back in the catalog's own wording, not the option id.
    assert by_id["s1_category"].label == "Fashion, apparel & accessories"
    assert by_id["s1_category"].prompt.endswith("?")


def test_the_guess_list_empties_as_the_founder_confirms_things():
    first = _turn(message="I sell leggings online")
    assert len(first.inferred_answers) > 0

    confirmed = first.answers
    sources = first.answer_sources
    for qid in list(first.answers):
        step = _turn(
            selected_question_id=qid,
            selected_option_ids=(
                confirmed[qid] if isinstance(confirmed[qid], list) else [str(confirmed[qid])]
            ),
            answers=confirmed,
            answer_sources=sources,
        )
        confirmed, sources = step.answers, step.answer_sources
    assert step.inferred_answers == []
