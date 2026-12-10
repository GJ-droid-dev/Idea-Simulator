"""Persistent JSON archive for VentureSim chat sessions."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List

from app.models.schemas import ChatSessionRecord

HISTORY_FILE = Path(__file__).resolve().parents[1] / "data" / "chat_history.json"


class ChatHistoryStore:
    def __init__(self, path: Path = HISTORY_FILE):
        self.path = path
        self._sessions: Dict[str, ChatSessionRecord] = {}
        self.load()

    def load(self) -> None:
        if self.path.exists():
            try:
                raw = json.loads(self.path.read_text(encoding="utf-8"))
                self._sessions = {item["session_id"]: ChatSessionRecord(**item) for item in raw}
            except Exception:
                self._sessions = {}

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        ordered = self.list_all()
        self.path.write_text(
            json.dumps([s.model_dump() for s in ordered], indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def list_all(self) -> List[ChatSessionRecord]:
        items = list(self._sessions.values())
        items.sort(key=lambda s: s.updated_at, reverse=True)
        return items[:30]

    def upsert(self, record: ChatSessionRecord) -> ChatSessionRecord:
        self._sessions[record.session_id] = record
        self._save()
        return record


chat_history_store = ChatHistoryStore()
