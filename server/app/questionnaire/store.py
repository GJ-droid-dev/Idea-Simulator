"""Persistent JSON store for Dynamic Questionnaire questions and hierarchy."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Optional

from app.config import data_file
from app.models.schemas import InteractivePromptCard
from app.questionnaire.catalog import CORE_SEQUENCE, QUESTION_CATALOG

DATA_FILE = data_file("questions.json")

DEFAULT_TRIGGER_MAP: Dict[str, str] = {
    "s1_fu_marketplace": "marketplace",
    "s1_fu_subscription": "subscription",
    "s1_fu_direct": "direct_selling",
}


def _build_seed_list() -> List[InteractivePromptCard]:
    """Builds ordered initial question list from catalog.py."""
    order_lookup: Dict[str, int] = {}
    for idx, qid in enumerate(CORE_SEQUENCE):
        if qid == "s5_aov_range":
            order_lookup["s5_aov_range_inr"] = (idx + 1) * 10
            order_lookup["s5_aov_range_usd"] = (idx + 1) * 10 + 1
        else:
            order_lookup[qid] = (idx + 1) * 10

    items: List[InteractivePromptCard] = []
    follow_up_idx = 100
    for qid, card in QUESTION_CATALOG.items():
        d = card.model_dump()
        if card.is_follow_up:
            d["trigger_option_id"] = DEFAULT_TRIGGER_MAP.get(qid)
            d["order"] = follow_up_idx
            follow_up_idx += 10
        else:
            d["order"] = order_lookup.get(qid, 500)
        items.append(InteractivePromptCard(**d))

    items.sort(key=lambda x: (x.stage, x.is_follow_up, x.order, x.question_id))
    return items


def _build_seed_list_by_id() -> Dict[str, InteractivePromptCard]:
    return {card.question_id: card for card in _build_seed_list()}


class QuestionStore:
    """Thread-safe / file-backed store for dynamic questionnaire CRUD."""

    def __init__(self, path: Path = DATA_FILE):
        self.path = path
        self._questions: Dict[str, InteractivePromptCard] = {}
        # Question ids an admin has deleted. Remembered so that reconciling against the
        # catalog on boot cannot quietly bring back a question they removed on purpose.
        self._removed: set[str] = set()
        self.load()

    def load(self) -> None:
        if self.path.exists():
            try:
                raw = json.loads(self.path.read_text(encoding="utf-8"))
                # The file was a bare list before deletions were remembered. Both shapes
                # load, so an existing deployment needs no migration step.
                if isinstance(raw, dict):
                    items = raw.get("questions", [])
                    self._removed = set(raw.get("removed", []))
                else:
                    items = raw
                    self._removed = set()
                self._questions = {
                    item["question_id"]: InteractivePromptCard(**item) for item in items
                }
                self._reconcile_with_catalog()
                return
            except Exception:
                pass
        self.reset_to_defaults()

    def _reconcile_with_catalog(self) -> None:
        """Adds questions the catalog has gained since this file was written.

        Seeding only happened when questions.json was absent, so a question added to
        catalog.py never reached an environment that had already booted once - the code
        shipped and the question was simply never asked. Deploying a new question meant
        resetting the whole store, which throws away every admin edit.

        Existing questions are left exactly as they are, including any the admin has
        rewritten, and anything deliberately deleted stays deleted.
        """
        added = False
        for qid, card in _build_seed_list_by_id().items():
            if qid in self._questions or qid in self._removed:
                continue
            self._questions[qid] = card
            added = True
        if added:
            self._save()

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        ordered = self.list_all()
        self.path.write_text(
            json.dumps(
                {
                    "questions": [q.model_dump() for q in ordered],
                    "removed": sorted(self._removed),
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

    def reset_to_defaults(self) -> List[InteractivePromptCard]:
        seeded = _build_seed_list()
        self._questions = {q.question_id: q for q in seeded}
        # A reset asks for the catalog as it stands, so past deletions go too.
        self._removed = set()
        self._save()
        return self.list_all()

    def list_all(self) -> List[InteractivePromptCard]:
        items = list(self._questions.values())
        items.sort(key=lambda x: (x.stage, x.is_follow_up, x.order, x.question_id))
        return items

    def as_dict(self) -> Dict[str, InteractivePromptCard]:
        return dict(self._questions)

    def get(self, question_id: str) -> Optional[InteractivePromptCard]:
        return self._questions.get(question_id)

    def create(self, card: InteractivePromptCard) -> InteractivePromptCard:
        if card.question_id in self._questions:
            raise ValueError(f"Question ID '{card.question_id}' already exists.")
        # Re-creating a deleted id is a deliberate undo, so stop suppressing it.
        self._removed.discard(card.question_id)
        self._questions[card.question_id] = card
        self._save()
        return card

    def update(self, question_id: str, card: InteractivePromptCard) -> InteractivePromptCard:
        if question_id not in self._questions:
            raise KeyError(f"Question ID '{question_id}' not found.")
        if card.question_id != question_id:
            del self._questions[question_id]
        self._questions[card.question_id] = card
        self._save()
        return card

    def delete(self, question_id: str) -> None:
        if question_id not in self._questions:
            raise KeyError(f"Question ID '{question_id}' not found.")
        del self._questions[question_id]
        self._removed.add(question_id)
        # Also remove any orphaned child follow-ups referencing this parent
        orphans = [qid for qid, q in self._questions.items() if q.parent_question_id == question_id]
        for o in orphans:
            del self._questions[o]
            self._removed.add(o)
        self._save()


question_store = QuestionStore()
