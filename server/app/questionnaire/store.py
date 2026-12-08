"""Persistent JSON store for Dynamic Questionnaire questions and hierarchy."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Optional

from app.models.schemas import InteractivePromptCard
from app.questionnaire.catalog import CORE_SEQUENCE, QUESTION_CATALOG

DATA_FILE = Path(__file__).resolve().parents[1] / "data" / "questions.json"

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


class QuestionStore:
    """Thread-safe / file-backed store for dynamic questionnaire CRUD."""

    def __init__(self, path: Path = DATA_FILE):
        self.path = path
        self._questions: Dict[str, InteractivePromptCard] = {}
        self.load()

    def load(self) -> None:
        if self.path.exists():
            try:
                raw = json.loads(self.path.read_text(encoding="utf-8"))
                self._questions = {item["question_id"]: InteractivePromptCard(**item) for item in raw}
                return
            except Exception:
                pass
        self.reset_to_defaults()

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        ordered = self.list_all()
        self.path.write_text(
            json.dumps([q.model_dump() for q in ordered], indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def reset_to_defaults(self) -> List[InteractivePromptCard]:
        seeded = _build_seed_list()
        self._questions = {q.question_id: q for q in seeded}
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
        # Also remove any orphaned child follow-ups referencing this parent
        orphans = [qid for qid, q in self._questions.items() if q.parent_question_id == question_id]
        for o in orphans:
            del self._questions[o]
        self._save()


question_store = QuestionStore()
