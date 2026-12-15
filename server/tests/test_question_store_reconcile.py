"""A question added to the catalog has to reach an environment that already booted.

QuestionStore seeded from catalog.py only when questions.json was absent. Once a
deployment had written that file, every later catalog addition shipped in the
code and was never asked - which is how four new intake questions could merge,
deploy, and change nothing a founder sees. The only way to pick them up was
reset_to_defaults(), which throws away every admin edit.

So the store reconciles on load: catalog questions it has never seen are added,
existing ones are left exactly as the admin left them, and anything deliberately
deleted stays deleted.
"""

import json

import pytest

from app.models.schemas import InteractivePromptCard, OptionItem
from app.questionnaire.catalog import QUESTION_CATALOG
from app.questionnaire.store import QuestionStore

NEW_QUESTIONS = ["s5_exact_aov", "s6_starting_capital", "s6_launch_spend", "s6_paid_traffic_share"]


def _store(tmp_path) -> QuestionStore:
    return QuestionStore(path=tmp_path / "questions.json")


def _card(qid: str) -> InteractivePromptCard:
    return InteractivePromptCard(
        question_id=qid,
        stage=1,
        stage_title="Custom",
        prompt="A question the admin wrote",
        selection_type="single_choice",
        options=[OptionItem(id="yes", label="Yes")],
    )


def test_a_fresh_store_seeds_the_whole_catalog(tmp_path):
    store = _store(tmp_path)
    assert set(store.as_dict()) == set(QUESTION_CATALOG)


def test_a_legacy_bare_list_file_still_loads(tmp_path):
    """Production wrote a plain JSON array before deletions were remembered."""
    path = tmp_path / "questions.json"
    seeded = _store(tmp_path).list_all()
    path.write_text(
        json.dumps([q.model_dump() for q in seeded], ensure_ascii=False), encoding="utf-8"
    )
    assert set(QuestionStore(path=path).as_dict()) == set(QUESTION_CATALOG)


def test_catalog_additions_reach_a_store_that_predates_them(tmp_path):
    """The reported gap: 17 questions live, four in the catalog, none of them asked."""
    path = tmp_path / "questions.json"
    seeded = [q for q in _store(tmp_path).list_all() if q.question_id not in NEW_QUESTIONS]
    path.write_text(
        json.dumps([q.model_dump() for q in seeded], ensure_ascii=False), encoding="utf-8"
    )

    reopened = QuestionStore(path=path)
    for qid in NEW_QUESTIONS:
        assert qid in reopened.as_dict(), qid


def test_reconciling_does_not_disturb_an_edited_question(tmp_path):
    store = _store(tmp_path)
    original = store.get("s1_category")
    edited = original.model_copy(update={"prompt": "Admin's own wording"})
    store.update("s1_category", edited)

    reopened = QuestionStore(path=store.path)
    assert reopened.get("s1_category").prompt == "Admin's own wording"


def test_a_deleted_question_is_not_resurrected_on_the_next_boot(tmp_path):
    store = _store(tmp_path)
    store.delete("s5_margin_range")

    reopened = QuestionStore(path=store.path)
    assert "s5_margin_range" not in reopened.as_dict()
    assert "s5_margin_range" not in {q.question_id for q in reopened.list_all()}


def test_a_question_the_admin_added_survives_reconciling(tmp_path):
    store = _store(tmp_path)
    store.create(_card("custom_runway_note"))

    reopened = QuestionStore(path=store.path)
    assert "custom_runway_note" in reopened.as_dict()
    assert set(QUESTION_CATALOG).issubset(set(reopened.as_dict()))


def test_recreating_a_deleted_question_undoes_the_deletion(tmp_path):
    store = _store(tmp_path)
    store.delete("s5_margin_range")
    store.create(_card("s5_margin_range"))

    reopened = QuestionStore(path=store.path)
    assert reopened.get("s5_margin_range").prompt == "A question the admin wrote"


def test_a_reset_brings_back_everything_including_deleted_ones(tmp_path):
    store = _store(tmp_path)
    store.delete("s5_margin_range")
    store.reset_to_defaults()
    assert set(store.as_dict()) == set(QUESTION_CATALOG)

    reopened = QuestionStore(path=store.path)
    assert set(reopened.as_dict()) == set(QUESTION_CATALOG)


def test_deleting_a_parent_also_suppresses_its_follow_ups(tmp_path):
    store = _store(tmp_path)
    follow_ups = [q.question_id for q in store.list_all() if q.parent_question_id == "s1_business_type"]
    assert follow_ups, "expected the catalog to have follow-ups for this parent"

    store.delete("s1_business_type")
    reopened = QuestionStore(path=store.path)
    for qid in follow_ups:
        assert qid not in reopened.as_dict(), qid


def test_reconciling_twice_changes_nothing_further(tmp_path):
    store = _store(tmp_path)
    first = store.path.read_text(encoding="utf-8")
    QuestionStore(path=store.path)
    assert store.path.read_text(encoding="utf-8") == first
