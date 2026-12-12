"""Server-side sessions, held as opaque tokens in an HTTP-only cookie.

Why cookie sessions rather than JWT
-----------------------------------
A JWT would let us skip this file, at the cost of the two things that matter most
here. First, revocation: a JWT stays valid until it expires, so "log out
everywhere" and "that cookie leaked" have no answer short of a deny-list -- which
is this file again, with extra steps. Second, handling: a JWT is usually read by
JavaScript and stashed somewhere XSS can reach it.

VentureSim is one small single-process app serving its own SPA from its own
origin. A random 256-bit token in a ``HttpOnly; SameSite=Lax`` cookie, looked up
server-side on each request, gives us instant revocation, nothing for page
scripts to steal, no signing secret to rotate, and a session table we can read
when something looks wrong. Tokens are stored only as SHA-256 digests, so the
session file is not a bag of live credentials.

``SameSite=Lax`` is also the CSRF defence: the browser will not attach this
cookie to a cross-site POST, and the API and SPA share an origin in production.
"""

from __future__ import annotations

import hashlib
import json
import secrets
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List, Optional

from pydantic import BaseModel

from app.config import (
    SESSION_ABSOLUTE_TTL_SECONDS,
    SESSION_IDLE_TTL_SECONDS,
    data_file,
)

SESSIONS_FILE = data_file("sessions.json")

TOKEN_BYTES = 32  # 256 bits

# How stale ``last_seen_at`` may get on disk before a request rewrites the file.
# In-memory it is always current; this only bounds how much idle time a restart
# can forget.
LAST_SEEN_PERSIST_INTERVAL_SECONDS = 300


class SessionRecord(BaseModel):
    """A live login. ``token_hash`` is all we keep of the token itself."""

    token_hash: str
    user_id: str
    created_at: str
    last_seen_at: str
    expires_at: str


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt: datetime) -> str:
    return dt.isoformat()


def _parse(value: str) -> datetime:
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class SessionStore:
    def __init__(self, path: Path = SESSIONS_FILE):
        self.path = path
        self._lock = threading.RLock()
        self._sessions: Dict[str, SessionRecord] = {}
        self.load()

    # --- persistence -----------------------------------------------------

    def load(self) -> None:
        with self._lock:
            self._sessions = {}
            if not self.path.exists():
                return
            try:
                raw = json.loads(self.path.read_text(encoding="utf-8"))
            except Exception:
                # Losing the session table only logs everyone out, so unlike the
                # user table this one may safely start empty.
                return
            for item in raw:
                try:
                    record = SessionRecord(**item)
                except Exception:
                    continue
                self._sessions[record.token_hash] = record

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = [s.model_dump() for s in self._sessions.values()]
        tmp = self.path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.path)

    # --- lifecycle -------------------------------------------------------

    def create(self, user_id: str) -> str:
        """Start a session and return the raw token (the only time we see it)."""
        token = secrets.token_urlsafe(TOKEN_BYTES)
        now = _now()
        record = SessionRecord(
            token_hash=hash_token(token),
            user_id=user_id,
            created_at=_iso(now),
            last_seen_at=_iso(now),
            expires_at=_iso(now + timedelta(seconds=SESSION_ABSOLUTE_TTL_SECONDS)),
        )
        with self._lock:
            self._prune_locked()
            self._sessions[record.token_hash] = record
            self._save()
        return token

    def resolve(self, token: Optional[str]) -> Optional[SessionRecord]:
        """Return the live session for a token, touching ``last_seen_at``.

        Returns ``None`` for unknown, expired or idle-timed-out tokens, and drops
        them from the table on the way out.
        """
        if not token:
            return None
        digest = hash_token(token)
        with self._lock:
            record = self._sessions.get(digest)
            if record is None:
                return None
            now = _now()
            if now >= _parse(record.expires_at):
                del self._sessions[digest]
                self._save()
                return None
            if now - _parse(record.last_seen_at) > timedelta(seconds=SESSION_IDLE_TTL_SECONDS):
                del self._sessions[digest]
                self._save()
                return None
            # Touch in memory always; only rewrite the file when the timestamp has
            # moved enough to matter, so a busy session does not rewrite the whole
            # table on every single request.
            previous_seen = _parse(record.last_seen_at)
            touched = record.model_copy(update={"last_seen_at": _iso(now)})
            self._sessions[digest] = touched
            if now - previous_seen >= timedelta(seconds=LAST_SEEN_PERSIST_INTERVAL_SECONDS):
                self._save()
            return touched

    def revoke(self, token: Optional[str]) -> None:
        if not token:
            return
        digest = hash_token(token)
        with self._lock:
            if self._sessions.pop(digest, None) is not None:
                self._save()

    def revoke_all_for_user(self, user_id: str) -> int:
        with self._lock:
            doomed = [h for h, s in self._sessions.items() if s.user_id == user_id]
            for h in doomed:
                del self._sessions[h]
            if doomed:
                self._save()
            return len(doomed)

    def list_for_user(self, user_id: str) -> List[SessionRecord]:
        return [s for s in self._sessions.values() if s.user_id == user_id]

    # --- housekeeping ----------------------------------------------------

    def _prune_locked(self) -> None:
        now = _now()
        doomed = [
            h
            for h, s in self._sessions.items()
            if now >= _parse(s.expires_at)
            or now - _parse(s.last_seen_at) > timedelta(seconds=SESSION_IDLE_TTL_SECONDS)
        ]
        for h in doomed:
            del self._sessions[h]


session_store = SessionStore()
