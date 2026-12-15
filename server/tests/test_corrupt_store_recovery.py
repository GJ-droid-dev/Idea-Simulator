"""A store that cannot read its file must not destroy it.

Every store here rewrites its JSON file whole. That makes starting empty after a
read failure genuinely destructive: the next write puts the empty state over the
only copy. Two stores did exactly that.

  history_store   except Exception: self._sessions = {}
                  -> one malformed byte cost every founder every saved
                     conversation, silently

  question_store  except Exception: pass; reset_to_defaults()
                  -> and reset_to_defaults() saves immediately, so every admin
                     wording change was gone before anyone noticed

user_store already refused to start rather than do this. Refusing to start suits
the user table, but not a file the app can run without, so these two quarantine
the file and carry on with whatever could be salvaged.
"""

import json

import pytest

from app.models.schemas import ChatSessionRecord, InteractivePromptCard, OptionItem
from app.questionnaire.catalog import QUESTION_CATALOG
from app.questionnaire.history_store import ChatHistoryStore
from app.questionnaire.store import QuestionStore
from app.storage import quarantine_corrupt_file

OWNER = "user_1"


def _corrupt_copies(path):
    return sorted(path.parent.glob(f"{path.stem}.corrupt-*{path.suffix}"))


def _record(session_id: str) -> ChatSessionRecord:
    return ChatSessionRecord(
        session_id=session_id,
        title=f"Session {session_id}",
        updated_at="2026-12-15T00:00:00Z",
        messages=[{"role": "user", "text": "hello"}],
        user_id=OWNER,
    )


# --- the helper ------------------------------------------------------------


def test_quarantine_copies_rather_than_moves(tmp_path):
    p = tmp_path / "thing.json"
    p.write_text("not json", encoding="utf-8")

    target = quarantine_corrupt_file(p, "a reason")

    assert target is not None and target.exists()
    assert target.read_text(encoding="utf-8") == "not json"
    assert p.exists(), "the live file must still be there for an operator to inspect"


def test_quarantine_does_nothing_when_there_is_no_file(tmp_path):
    assert quarantine_corrupt_file(tmp_path / "absent.json", "a reason") is None


# --- saved conversations ---------------------------------------------------


def test_unreadable_history_is_kept_not_overwritten(tmp_path):
    path = tmp_path / "chat_history.json"
    path.write_text("{ this is not json", encoding="utf-8")

    store = ChatHistoryStore(path=path)
    assert store.list_summaries_for_user(OWNER) == []
    assert len(_corrupt_copies(path)) == 1

    # The save that used to destroy everything.
    store.upsert_for_user(_record("new"), OWNER)
    assert _corrupt_copies(path)[0].read_text(encoding="utf-8") == "{ this is not json"


def test_one_bad_record_does_not_cost_the_others(tmp_path):
    path = tmp_path / "chat_history.json"
    good = _record("keep-me").model_dump()
    path.write_text(
        json.dumps([good, {"session_id": "broken", "title": 12345}]), encoding="utf-8"
    )

    store = ChatHistoryStore(path=path)
    kept = {s.session_id for s in store.list_summaries_for_user(OWNER)}
    assert "keep-me" in kept
    assert len(_corrupt_copies(path)) == 1, "the original must be salvaged before rewriting"


def test_a_healthy_history_file_is_not_quarantined(tmp_path):
    path = tmp_path / "chat_history.json"
    path.write_text(json.dumps([_record("a").model_dump()]), encoding="utf-8")

    store = ChatHistoryStore(path=path)
    assert len(store.list_summaries_for_user(OWNER)) == 1
    assert _corrupt_copies(path) == []


def test_history_that_is_not_a_list_is_quarantined(tmp_path):
    path = tmp_path / "chat_history.json"
    path.write_text(json.dumps({"sessions": []}), encoding="utf-8")

    ChatHistoryStore(path=path)
    assert len(_corrupt_copies(path)) == 1


def test_a_missing_history_file_is_simply_empty(tmp_path):
    path = tmp_path / "chat_history.json"
    assert ChatHistoryStore(path=path).list_summaries_for_user(OWNER) == []
    assert _corrupt_copies(path) == []


# --- admin question edits --------------------------------------------------


def test_unreadable_questions_are_kept_before_reseeding(tmp_path):
    path = tmp_path / "questions.json"
    path.write_text("}{ broken", encoding="utf-8")

    store = QuestionStore(path=path)
    # The app still needs questions, so falling back to the catalog is right - but the
    # admin's file has to survive the fallback.
    assert set(store.as_dict()) == set(QUESTION_CATALOG)
    assert len(_corrupt_copies(path)) == 1
    assert _corrupt_copies(path)[0].read_text(encoding="utf-8") == "}{ broken"


def test_one_unreadable_question_does_not_discard_the_admins_other_edits(tmp_path):
    path = tmp_path / "questions.json"
    seeded = QuestionStore(path=path).list_all()

    edited = [q.model_dump() for q in seeded]
    for q in edited:
        if q["question_id"] == "s1_category":
            q["prompt"] = "Admin's own wording"
    edited.append({"question_id": "mangled", "stage": "not a number"})
    path.write_text(json.dumps({"questions": edited, "removed": []}), encoding="utf-8")

    store = QuestionStore(path=path)
    assert store.get("s1_category").prompt == "Admin's own wording"
    assert len(_corrupt_copies(path)) == 1


def test_a_healthy_questions_file_is_not_quarantined(tmp_path):
    path = tmp_path / "questions.json"
    QuestionStore(path=path)
    QuestionStore(path=path)
    assert _corrupt_copies(path) == []


def test_questions_of_the_wrong_shape_are_quarantined(tmp_path):
    path = tmp_path / "questions.json"
    path.write_text(json.dumps("a string"), encoding="utf-8")

    store = QuestionStore(path=path)
    assert set(store.as_dict()) == set(QUESTION_CATALOG)
    assert len(_corrupt_copies(path)) == 1


def test_an_entirely_unreadable_question_list_falls_back_to_the_catalog(tmp_path):
    path = tmp_path / "questions.json"
    path.write_text(
        json.dumps({"questions": [{"question_id": "x", "stage": "bad"}], "removed": []}),
        encoding="utf-8",
    )

    store = QuestionStore(path=path)
    assert set(store.as_dict()) == set(QUESTION_CATALOG)
    assert len(_corrupt_copies(path)) == 1
