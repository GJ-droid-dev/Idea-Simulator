"""Single-use, time-limited email-verification tokens.

Same storage approach as the session table: the raw token is returned once (to be
put in the link) and only its SHA-256 digest is kept, so the file on disk cannot
be used to verify anybody. Consuming a token deletes it, and issuing a new one
for a user invalidates that user's earlier tokens, so a forwarded old link stops
working the moment a new one is requested.
"""

from __future__ import annotations

import hashlib
import json
import secrets
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, Optional

from pydantic import BaseModel

from app.config import EMAIL_VERIFICATION_TTL_SECONDS, data_file

VERIFICATION_FILE = data_file("email_verification.json")

TOKEN_BYTES = 32


class VerificationToken(BaseModel):
    token_hash: str
    user_id: str
    email: str
    created_at: str
    expires_at: str


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _parse(value: str) -> datetime:
    parsed = datetime.fromisoformat(value)
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class VerificationStore:
    def __init__(self, path: Path = VERIFICATION_FILE):
        self.path = path
        self._lock = threading.RLock()
        self._tokens: Dict[str, VerificationToken] = {}
        self.load()

    def load(self) -> None:
        with self._lock:
            self._tokens = {}
            if not self.path.exists():
                return
            try:
                raw = json.loads(self.path.read_text(encoding="utf-8"))
            except Exception:
                return
            for item in raw:
                try:
                    token = VerificationToken(**item)
                except Exception:
                    continue
                self._tokens[token.token_hash] = token

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = [t.model_dump() for t in self._tokens.values()]
        tmp = self.path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.path)

    def issue(self, user_id: str, email: str) -> str:
        """Invalidate this user's outstanding tokens and return a fresh raw token."""
        token = secrets.token_urlsafe(TOKEN_BYTES)
        now = _now()
        with self._lock:
            self._prune_locked()
            for digest in [h for h, t in self._tokens.items() if t.user_id == user_id]:
                del self._tokens[digest]
            record = VerificationToken(
                token_hash=hash_token(token),
                user_id=user_id,
                email=email,
                created_at=now.isoformat(),
                expires_at=(now + timedelta(seconds=EMAIL_VERIFICATION_TTL_SECONDS)).isoformat(),
            )
            self._tokens[record.token_hash] = record
            self._save()
        return token

    def consume(self, token: Optional[str]) -> Optional[VerificationToken]:
        """Spend a token. Returns it once; every later call returns ``None``."""
        if not token:
            return None
        digest = hash_token(token)
        with self._lock:
            record = self._tokens.pop(digest, None)
            if record is None:
                return None
            self._save()
            if _now() >= _parse(record.expires_at):
                return None
            return record

    def outstanding_for_user(self, user_id: str) -> int:
        return sum(1 for t in self._tokens.values() if t.user_id == user_id)

    def _prune_locked(self) -> None:
        now = _now()
        for digest in [h for h, t in self._tokens.items() if now >= _parse(t.expires_at)]:
            del self._tokens[digest]


verification_store = VerificationStore()
