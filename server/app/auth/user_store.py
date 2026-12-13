"""JSON-backed user store.

Follows the same shape as ``QuestionStore`` and ``ChatHistoryStore``: one JSON
file, loaded into memory on boot, rewritten on every mutation. That is adequate
for this app's single-process deployment and keeps the stack dependency-free, but
it is worth being explicit about the limits:

* writes are serialised by a process-wide lock, so two concurrent signups cannot
  interleave and lose each other -- but two *processes* (more than one Fly
  machine, or uvicorn ``--workers 2``) would still race. Keep this app at one
  process, or move to a real database before scaling out.
* the whole file is rewritten each time, so this is fine for thousands of users
  and wrong for millions.

Email uniqueness is enforced here, on the normalised (NFKC + casefolded) address,
which doubles as the index key.
"""

from __future__ import annotations

import json
import secrets
import threading
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

from app.config import ADMIN_EMAILS, data_file, is_owner_email
from app.models.schemas import User

USERS_FILE = data_file("users.json")


def normalise_email(email: str) -> str:
    """Lowercase, trim and NFKC-normalise. This is the uniqueness key.

    Deliberately does *not* strip Gmail-style dots or ``+tags``: two addresses
    that differ there are genuinely different mailboxes for most providers, and
    silently merging them would be surprising.
    """
    return unicodedata.normalize("NFKC", (email or "").strip()).casefold()


def _is_plausible_email(email: str) -> bool:
    """Deliberately permissive. The verification email is the real check."""
    if not email or len(email) > 254 or email.count("@") != 1:
        return False
    local, _, domain = email.partition("@")
    if not local or not domain or "." not in domain:
        return False
    if any(ch.isspace() for ch in email):
        return False
    return not domain.startswith(".") and not domain.endswith(".")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class EmailAlreadyRegistered(Exception):
    """Raised internally. Never surfaced to the caller -- see auth_routes."""


class InvalidEmail(ValueError):
    pass


class LastAdminError(Exception):
    """Raised when withdrawing admin would leave the app with none."""


class OwnerDemotionError(Exception):
    """Raised when withdrawing admin from the admin account itself.

    Only that account can grant admin, so demoting it would leave an app full
    of admins and no way to appoint or remove one.
    """


class UserStore:
    def __init__(self, path: Path = USERS_FILE):
        self.path = path
        self._lock = threading.RLock()
        self._users: Dict[str, User] = {}  # user_id -> User
        self._by_email: Dict[str, str] = {}  # normalised email -> user_id
        self.load()

    # --- persistence -----------------------------------------------------

    def load(self) -> None:
        with self._lock:
            self._users = {}
            self._by_email = {}
            if not self.path.exists():
                return
            try:
                raw = json.loads(self.path.read_text(encoding="utf-8"))
            except Exception:
                # A corrupt file must not silently become an empty user table that
                # then gets written back over the original.
                raise RuntimeError(
                    f"{self.path} could not be parsed. Refusing to start with an empty "
                    "user table; fix or move the file."
                )
            promoted = False
            for item in raw:
                user = User(**item)
                # Reconcile the bootstrap list on every boot, so adding an
                # address to VENTURESIM_ADMIN_EMAILS promotes an account that
                # already exists. Withdrawal is deliberately not automatic:
                # removing an address here does not demote anyone, because
                # losing admin by editing an env var is a bad surprise.
                if not user.is_admin and normalise_email(user.email) in ADMIN_EMAILS:
                    user = user.model_copy(update={"is_admin": True, "updated_at": _now()})
                    promoted = True
                self._users[user.id] = user
                self._by_email[normalise_email(user.email)] = user.id
            if promoted:
                self._save()

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = [u.model_dump() for u in self._users.values()]
        tmp = self.path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.path)

    # --- reads -----------------------------------------------------------

    def get(self, user_id: str) -> Optional[User]:
        return self._users.get(user_id)

    def get_by_email(self, email: str) -> Optional[User]:
        user_id = self._by_email.get(normalise_email(email))
        return self._users.get(user_id) if user_id else None

    def list_all(self) -> List[User]:
        return list(self._users.values())

    def count(self) -> int:
        return len(self._users)

    # --- writes ----------------------------------------------------------

    def create(self, email: str, password_hash: str) -> User:
        """Create an unverified user. Raises if the address is already taken."""
        normalised = normalise_email(email)
        if not _is_plausible_email(normalised):
            raise InvalidEmail("Please enter a valid email address.")
        with self._lock:
            if normalised in self._by_email:
                raise EmailAlreadyRegistered(normalised)
            now = _now()
            user = User(
                id=f"usr_{secrets.token_urlsafe(16)}",
                email=normalised,
                password_hash=password_hash,
                email_verified=False,
                is_admin=normalised in ADMIN_EMAILS,
                created_at=now,
                updated_at=now,
            )
            self._users[user.id] = user
            self._by_email[normalised] = user.id
            self._save()
            return user

    def mark_verified(self, user_id: str) -> Optional[User]:
        with self._lock:
            user = self._users.get(user_id)
            if not user:
                return None
            if user.email_verified:
                return user
            updated = user.model_copy(update={"email_verified": True, "updated_at": _now()})
            self._users[user_id] = updated
            self._save()
            return updated

    def ensure_admin_account(self, email: str, password_hash: str) -> Optional[User]:
        """Create the admin account if it is missing, verified and with admin.

        Returns the account it created, or None if one already existed -- an
        existing account is never given a new password here, so a restart can
        not reset an admin's credentials behind their back.

        It is created already verified because nobody can click a confirmation
        link sent to a role address, and because an unverified admin account
        would be a signup slot standing open under a privileged name.
        """
        normalised = normalise_email(email)
        with self._lock:
            if normalised in self._by_email:
                return None
            now = _now()
            user = User(
                id=f"usr_{secrets.token_urlsafe(16)}",
                email=normalised,
                password_hash=password_hash,
                email_verified=True,
                is_admin=True,
                created_at=now,
                updated_at=now,
            )
            self._users[user.id] = user
            self._by_email[normalised] = user.id
            self._save()
            return user

    def set_admin(self, user_id: str, is_admin: bool) -> Optional[User]:
        """Grant or withdraw admin. Refuses to remove the last admin, because
        an app with no admin cannot appoint one without a redeploy."""
        with self._lock:
            user = self._users.get(user_id)
            if not user:
                return None
            if user.is_admin == is_admin:
                return user
            if not is_admin and is_owner_email(user.email):
                raise OwnerDemotionError(user.email)
            if not is_admin and sum(1 for u in self._users.values() if u.is_admin) <= 1:
                raise LastAdminError(user.email)
            updated = user.model_copy(update={"is_admin": is_admin, "updated_at": _now()})
            self._users[user_id] = updated
            self._save()
            return updated

    def set_password_hash(self, user_id: str, password_hash: str) -> Optional[User]:
        with self._lock:
            user = self._users.get(user_id)
            if not user:
                return None
            updated = user.model_copy(update={"password_hash": password_hash, "updated_at": _now()})
            self._users[user_id] = updated
            self._save()
            return updated


user_store = UserStore()
