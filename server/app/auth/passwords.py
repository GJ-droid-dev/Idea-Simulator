"""Password policy and hashing for VentureSim.

Policy (documented once, here, and surfaced to the user verbatim by
``POLICY_SUMMARY`` so the UI and the server can never disagree):

* at least 12 characters, at most 128;
* no composition rules -- no "must contain a symbol", no forced mixed case.
  Length and uniqueness do the work instead;
* rejected if it appears in ``common_passwords.txt`` (a local breach-corpus
  extract), either exactly or as the base left after trailing digits and
  punctuation are stripped;
* rejected if it is a single repeated character, a straight run of the
  alphabet/keyboard, or a plain numeric sequence;
* rejected if it contains the email local part, or the words "venturesim" /
  "ideasimulator".

Hashing is bcrypt with a per-password salt. bcrypt silently ignores (and in
recent releases rejects) anything past 72 bytes, so the password is first
SHA-256'd and base64-encoded -- a fixed 44-byte input that preserves the full
entropy of long passphrases. Plaintext is never stored, never logged, and never
returned.
"""

from __future__ import annotations

import base64
import hashlib
import re
import secrets
import unicodedata
from functools import lru_cache
from pathlib import Path
from typing import List, Optional, Set

import bcrypt

MIN_LENGTH = 12
MAX_LENGTH = 128
BCRYPT_ROUNDS = 12

POLICY_SUMMARY = (
    f"At least {MIN_LENGTH} characters. No symbol or mixed-case requirements -- "
    "a memorable phrase of a few words is ideal. Common and breached passwords "
    "are rejected."
)

_COMMON_PASSWORD_FILE = Path(__file__).resolve().parent / "common_passwords.txt"


@lru_cache(maxsize=1)
def _dummy_hash() -> str:
    """A throwaway hash used to spend bcrypt time on logins for unknown addresses.

    Built from a random value on first use, so it is always a valid bcrypt string
    and can never be matched by a submitted password.
    """
    return bcrypt.hashpw(
        base64.b64encode(hashlib.sha256(secrets.token_bytes(32)).digest()),
        bcrypt.gensalt(rounds=BCRYPT_ROUNDS),
    ).decode("utf-8")


class PasswordPolicyError(ValueError):
    """The submitted password does not meet the policy. Message is user-facing."""


@lru_cache(maxsize=1)
def _common_passwords() -> Set[str]:
    if not _COMMON_PASSWORD_FILE.exists():  # pragma: no cover - file ships with the package
        return set()
    entries: Set[str] = set()
    for line in _COMMON_PASSWORD_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip().lower()
        if line and not line.startswith("#"):
            entries.add(line)
    return entries


def _normalise(password: str) -> str:
    """NFKC so visually identical passwords hash identically across keyboards."""
    return unicodedata.normalize("NFKC", password)


def _strip_padding(value: str) -> str:
    """password2026! -> password; !!!letmein123 -> letmein."""
    return re.sub(r"^[^a-z]+|[^a-z]+$", "", value.lower())


_KEYBOARD_RUNS = (
    "abcdefghijklmnopqrstuvwxyz",
    "qwertyuiopasdfghjklzxcvbnm",
    "0123456789",
)


def _is_trivial_sequence(lowered: str) -> bool:
    if len(set(lowered)) <= 2:
        return True
    for run in _KEYBOARD_RUNS:
        if lowered in run or lowered in run[::-1]:
            return True
    # Short block repeated to fill the length: abcabcabcabc, 123123123123
    for block in range(1, len(lowered) // 2 + 1):
        if len(lowered) % block == 0 and lowered == lowered[:block] * (len(lowered) // block):
            return True
    return False


def validate_password(password: str, email: Optional[str] = None) -> None:
    """Raise :class:`PasswordPolicyError` with a user-facing message, or return.

    ``email`` is used only to reject passwords built out of the address itself.
    """
    if not isinstance(password, str) or not password:
        raise PasswordPolicyError("Please choose a password.")

    candidate = _normalise(password)

    if len(candidate) < MIN_LENGTH:
        raise PasswordPolicyError(
            f"Please use at least {MIN_LENGTH} characters. A short phrase of three or "
            "four words is easier to remember and far harder to guess."
        )

    if len(candidate) > MAX_LENGTH:
        raise PasswordPolicyError(f"Please use at most {MAX_LENGTH} characters.")

    lowered = candidate.lower()
    common = _common_passwords()

    if lowered in common or _strip_padding(lowered) in common:
        raise PasswordPolicyError(
            "That password shows up in public breach lists, so it is one of the first "
            "things an attacker tries. Please pick something else."
        )

    if _is_trivial_sequence(lowered):
        raise PasswordPolicyError(
            "That password is a simple repeated or sequential pattern. Please pick "
            "something less predictable."
        )

    for banned in ("venturesim", "ideasimulator"):
        if banned in lowered:
            raise PasswordPolicyError(
                "Please choose a password that does not contain the product name."
            )

    if email:
        local_part = email.split("@", 1)[0].strip().lower()
        if len(local_part) >= 4 and local_part in lowered:
            raise PasswordPolicyError(
                "Please choose a password that does not contain your email address."
            )


def policy_hints() -> List[str]:
    """Short bullet list for the signup form."""
    return [
        f"At least {MIN_LENGTH} characters",
        "A phrase of a few words works best",
        "Not a password from a known breach list",
        "Does not contain your email address",
    ]


def _prehash(password: str) -> bytes:
    """SHA-256 + base64 so bcrypt's 72-byte ceiling cannot truncate a passphrase."""
    digest = hashlib.sha256(_normalise(password).encode("utf-8")).digest()
    return base64.b64encode(digest)


def hash_password(password: str) -> str:
    """Return a bcrypt hash string. The plaintext is not retained anywhere."""
    return bcrypt.hashpw(_prehash(password), bcrypt.gensalt(rounds=BCRYPT_ROUNDS)).decode("utf-8")


def verify_password(password: str, hashed: Optional[str]) -> bool:
    """Constant-ish time check. A missing hash still costs one bcrypt round.

    Passing ``None`` (no such user) deliberately verifies against a dummy hash so
    that an attacker cannot tell a known address from an unknown one by timing.
    """
    target = (hashed or _dummy_hash()).encode("utf-8")
    try:
        matched = bcrypt.checkpw(_prehash(password or ""), target)
    except ValueError:
        return False
    return bool(matched) and hashed is not None
