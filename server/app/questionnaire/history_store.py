"""Persistent JSON archive for VentureSim chat sessions, scoped to their owner.

Ownership rule for records written before accounts existed
----------------------------------------------------------
Those records have ``user_id: null``. They are **orphaned**: kept on disk, never
served to anybody, never handed to a user. Handing them to the first account to
sign up would give one founder everybody else's business ideas, which is the
exact failure this change exists to close, and deleting them would destroy data
the owner may still want. ``list_orphaned_summaries`` lets an admin see that
they exist (titles and dates only) so a decision can be made deliberately.
"""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Dict, List, Optional

from app.config import data_file
from app.models.schemas import ChatSessionRecord, ChatSessionSummary
from app.storage import quarantine_corrupt_file

HISTORY_FILE = data_file("chat_history.json")

# Per-user cap. The old store kept a global 30; keeping it per user means one
# busy account can no longer push another account's sessions off the list.
MAX_SESSIONS_PER_USER = 30


def _summarise(record: ChatSessionRecord) -> ChatSessionSummary:
    return ChatSessionSummary(
        session_id=record.session_id,
        title=record.title,
        updated_at=record.updated_at,
        is_forecast_unlocked=record.is_forecast_unlocked,
        progress=record.progress,
        message_count=len(record.messages or []),
    )


class ChatHistoryStore:
    def __init__(self, path: Path = HISTORY_FILE):
        self.path = path
        self._lock = threading.RLock()
        self._sessions: Dict[str, ChatSessionRecord] = {}
        self.load()

    def load(self) -> None:
        """Loads what can be read, and never lets a failure destroy the rest.

        This used to swallow any error and start empty, which meant one malformed
        byte cost every founder every saved conversation: the next save wrote `{}`
        straight over the file. A bad record is now skipped rather than fatal, and
        anything unreadable is copied aside before a write can reach it.
        """
        with self._lock:
            self._sessions = {}
            if not self.path.exists():
                return

            try:
                raw = json.loads(self.path.read_text(encoding="utf-8"))
            except Exception as exc:
                quarantine_corrupt_file(self.path, f"invalid JSON: {exc}")
                return

            if not isinstance(raw, list):
                quarantine_corrupt_file(self.path, f"expected a list, found {type(raw).__name__}")
                return

            kept: Dict[str, ChatSessionRecord] = {}
            unreadable = 0
            for item in raw:
                try:
                    record = ChatSessionRecord(**item)
                except Exception:
                    # Most often an older record that predates a schema change. Keeping
                    # the readable ones beats throwing the whole archive away.
                    unreadable += 1
                    continue
                kept[record.session_id] = record

            if unreadable:
                quarantine_corrupt_file(
                    self.path, f"{unreadable} of {len(raw)} records could not be read"
                )

            self._sessions = kept

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        ordered = sorted(self._sessions.values(), key=lambda s: s.updated_at, reverse=True)
        tmp = self.path.with_suffix(".json.tmp")
        tmp.write_text(
            json.dumps([s.model_dump() for s in ordered], indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        tmp.replace(self.path)

    # --- owner-scoped reads ---------------------------------------------

    def list_for_user(self, user_id: str) -> List[ChatSessionRecord]:
        """Every saved session belonging to ``user_id``, newest first.

        An empty or falsy ``user_id`` returns nothing rather than everything --
        a missing caller must never widen the query.
        """
        if not user_id:
            return []
        items = [s for s in self._sessions.values() if s.user_id == user_id]
        items.sort(key=lambda s: s.updated_at, reverse=True)
        return items[:MAX_SESSIONS_PER_USER]

    def list_summaries_for_user(self, user_id: str) -> List[ChatSessionSummary]:
        return [_summarise(s) for s in self.list_for_user(user_id)]

    def get_for_user(self, session_id: str, user_id: str) -> Optional[ChatSessionRecord]:
        """One session, but only if this user owns it. Otherwise ``None``."""
        if not user_id:
            return None
        record = self._sessions.get(session_id)
        if record is None or record.user_id != user_id:
            return None
        return record

    # --- writes ----------------------------------------------------------

    def upsert_for_user(self, record: ChatSessionRecord, user_id: str) -> ChatSessionRecord:
        """Save a session, stamping the owner from the caller's login.

        Any ``user_id`` in the incoming payload is discarded. Refuses to
        overwrite a session that belongs to somebody else.
        """
        if not user_id:
            raise PermissionError("A chat session cannot be saved without an owner.")
        with self._lock:
            existing = self._sessions.get(record.session_id)
            if existing is not None and existing.user_id != user_id:
                raise PermissionError("That session belongs to another account.")
            owned = record.model_copy(update={"user_id": user_id})
            self._sessions[owned.session_id] = owned
            self._prune_user_locked(user_id)
            self._save()
            return owned

    def delete_for_user(self, session_id: str, user_id: str) -> bool:
        with self._lock:
            record = self._sessions.get(session_id)
            if record is None or record.user_id != user_id:
                return False
            del self._sessions[session_id]
            self._save()
            return True

    def _prune_user_locked(self, user_id: str) -> None:
        owned = [s for s in self._sessions.values() if s.user_id == user_id]
        if len(owned) <= MAX_SESSIONS_PER_USER:
            return
        owned.sort(key=lambda s: s.updated_at, reverse=True)
        for stale in owned[MAX_SESSIONS_PER_USER:]:
            self._sessions.pop(stale.session_id, None)

    # --- pre-accounts records -------------------------------------------

    def list_orphaned_summaries(self) -> List[ChatSessionSummary]:
        """Admin-only view of records written before accounts existed.

        Titles and timestamps only -- never ``answers`` or ``twin``.
        """
        items = [s for s in self._sessions.values() if not s.user_id]
        items.sort(key=lambda s: s.updated_at, reverse=True)
        return [_summarise(s) for s in items]

    def claim_orphan(self, session_id: str, user_id: str) -> Optional[ChatSessionRecord]:
        """Assign one unowned record to a user. Only reachable by an admin."""
        if not user_id:
            return None
        with self._lock:
            record = self._sessions.get(session_id)
            if record is None or record.user_id:
                return None
            owned = record.model_copy(update={"user_id": user_id})
            self._sessions[session_id] = owned
            self._save()
            return owned


chat_history_store = ChatHistoryStore()
