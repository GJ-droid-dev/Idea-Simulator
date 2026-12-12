"""Accounts, sessions, and the privacy of saved business ideas.

The two tests this file exists for are
``test_history_rejects_anonymous_caller`` and
``test_history_never_returns_another_users_record`` -- everything else supports
them.
"""

from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple

import pytest
from fastapi.testclient import TestClient

from app import config
from app.api import auth_routes
from app.auth.rate_limit import login_limiter, resend_limiter, signup_limiter
from app.auth.user_store import user_store
from app.config import ConfigurationError, validate_admin_key
from app.main import app
from app.questionnaire.history_store import chat_history_store

GOOD_PASSWORD = "harbour lantern nine spoons"
OTHER_PASSWORD = "copper kettle rolling downhill"


class RecordingEmailSender:
    """Captures what would have been emailed, so a test can read the link."""

    def __init__(self) -> None:
        self.sent: List[Dict[str, str]] = []

    def send(self, *, to: str, subject: str, body: str) -> None:
        self.sent.append({"to": to, "subject": subject, "body": body})

    def last_token_for(self, email: str) -> Optional[str]:
        for message in reversed(self.sent):
            if message["to"] == email:
                found = re.search(r"\?verify=([A-Za-z0-9_\-]+)", message["body"])
                if found:
                    return found.group(1)
        return None

    def clear(self) -> None:
        self.sent.clear()


@pytest.fixture
def mail(monkeypatch) -> RecordingEmailSender:
    sender = RecordingEmailSender()
    monkeypatch.setattr(auth_routes, "email_sender", sender)
    return sender


@pytest.fixture(autouse=True)
def clean_slate():
    """Each test starts with no rate-limit history. Stores persist by design."""
    for limiter in (login_limiter, signup_limiter, resend_limiter):
        limiter.clear()
    yield
    for limiter in (login_limiter, signup_limiter, resend_limiter):
        limiter.clear()


def make_client() -> TestClient:
    """A fresh client so each user gets their own cookie jar."""
    return TestClient(app)


def register_and_verify(
    client: TestClient, mail: RecordingEmailSender, email: str, password: str = GOOD_PASSWORD
) -> Tuple[TestClient, Dict[str, object]]:
    """Sign up, follow the emailed link, and return the signed-in client."""
    signup = client.post("/api/v1/auth/signup", json={"email": email, "password": password})
    assert signup.status_code == 202, signup.text

    token = mail.last_token_for(email)
    assert token, f"no verification link was sent to {email}"

    verified = client.post("/api/v1/auth/verify", json={"token": token})
    assert verified.status_code == 200, verified.text
    body = verified.json()
    assert body["email"] == email
    assert body["email_verified"] is True
    assert "password_hash" not in body
    return client, body


def a_record(session_id: str, title: str) -> Dict[str, object]:
    return {
        "session_id": session_id,
        "title": title,
        "updated_at": "2026-12-12T10:00:00Z",
        "messages": [{"role": "user", "text": title}],
        "answers": {"s1_geography": "India"},
        "is_forecast_unlocked": True,
        "has_enough_context": True,
        "progress": 100,
    }


# --- The security regression this change exists to prevent ----------------


def test_history_rejects_anonymous_caller():
    anon = make_client()

    assert anon.get("/api/v1/history").status_code == 401
    assert anon.post("/api/v1/history", json=a_record("anon_sess", "Anonymous idea")).status_code == 401
    assert anon.get("/api/v1/history/anon_sess").status_code == 401
    assert anon.delete("/api/v1/history/anon_sess").status_code == 401


def test_history_never_returns_another_users_record(mail):
    alice, _ = register_and_verify(make_client(), mail, "alice@example.com")
    bob, _ = register_and_verify(make_client(), mail, "bob@example.com", OTHER_PASSWORD)

    saved = alice.post("/api/v1/history", json=a_record("alice_sess", "Alice handmade candles"))
    assert saved.status_code == 200

    alice_list = alice.get("/api/v1/history")
    assert alice_list.status_code == 200
    assert [s["session_id"] for s in alice_list.json()] == ["alice_sess"]

    # Bob's list is empty, and he cannot reach Alice's record by guessing its id.
    bob_list = bob.get("/api/v1/history")
    assert bob_list.status_code == 200
    assert bob_list.json() == []
    assert bob.get("/api/v1/history/alice_sess").status_code == 404
    assert bob.delete("/api/v1/history/alice_sess").status_code == 404

    # Nor can he overwrite it by posting under the same session id.
    hijack = bob.post("/api/v1/history", json=a_record("alice_sess", "Bob's takeover"))
    assert hijack.status_code == 404
    assert chat_history_store.get_for_user("alice_sess", "nobody") is None
    still_alice = alice.get("/api/v1/history/alice_sess")
    assert still_alice.json()["title"] == "Alice handmade candles"


def test_history_list_is_summary_only_and_detail_is_owner_scoped(mail):
    client, _ = register_and_verify(make_client(), mail, "summary@example.com")
    client.post("/api/v1/history", json=a_record("sum_sess", "Summary test"))

    listed = client.get("/api/v1/history").json()
    assert len(listed) == 1
    # A list view must not ship the whole business model.
    assert "answers" not in listed[0]
    assert "twin" not in listed[0]
    assert "messages" not in listed[0]
    assert listed[0]["message_count"] == 1

    detail = client.get("/api/v1/history/sum_sess").json()
    assert detail["answers"] == {"s1_geography": "India"}


def test_owner_is_taken_from_the_session_not_the_payload(mail):
    client, me = register_and_verify(make_client(), mail, "spoofer@example.com")

    payload = a_record("spoof_sess", "Spoofed owner")
    payload["user_id"] = "usr_somebody_else"
    saved = client.post("/api/v1/history", json=payload)
    assert saved.status_code == 200
    assert saved.json()["user_id"] == me["id"]


def test_legacy_records_without_an_owner_are_served_to_nobody(mail):
    from app.models.schemas import ChatSessionRecord

    legacy = ChatSessionRecord(**a_record("legacy_sess", "Pre-accounts idea"))
    assert legacy.user_id is None
    chat_history_store._sessions[legacy.session_id] = legacy  # simulate the migrated file

    client, me = register_and_verify(make_client(), mail, "newcomer@example.com")
    assert chat_history_store.list_for_user(me["id"]) == []
    assert [s["session_id"] for s in client.get("/api/v1/history").json()] == []
    assert client.get("/api/v1/history/legacy_sess").status_code == 404

    # Still on disk, visible to an admin as a title only.
    orphans = chat_history_store.list_orphaned_summaries()
    assert "legacy_sess" in [o.session_id for o in orphans]
    assert not hasattr(orphans[0], "answers")


def test_admin_orphan_listing_requires_the_admin_key():
    anon = make_client()
    assert anon.get("/api/v1/admin/history/orphaned").status_code == 401

    ok = anon.get("/api/v1/admin/history/orphaned", headers={"X-Admin-Key": config.ADMIN_KEY})
    assert ok.status_code == 200


# --- Signup, verification, login, logout ----------------------------------


def test_unverified_user_cannot_read_history(mail):
    client = make_client()
    signup = client.post(
        "/api/v1/auth/signup", json={"email": "unverified@example.com", "password": GOOD_PASSWORD}
    )
    assert signup.status_code == 202

    # Signing up does not sign you in.
    assert client.get("/api/v1/auth/me").json()["user"] is None
    assert client.get("/api/v1/history").status_code == 401

    login = client.post(
        "/api/v1/auth/login", json={"email": "unverified@example.com", "password": GOOD_PASSWORD}
    )
    assert login.status_code == 403
    assert "confirm" in login.json()["detail"].lower()


def test_verification_token_is_single_use_and_logs_you_in(mail):
    client = make_client()
    client.post("/api/v1/auth/signup", json={"email": "once@example.com", "password": GOOD_PASSWORD})
    token = mail.last_token_for("once@example.com")

    first = client.post("/api/v1/auth/verify", json={"token": token})
    assert first.status_code == 200
    assert client.get("/api/v1/auth/me").json()["user"]["email"] == "once@example.com"
    assert client.get("/api/v1/history").status_code == 200

    second = make_client().post("/api/v1/auth/verify", json={"token": token})
    assert second.status_code == 400

    assert make_client().post("/api/v1/auth/verify", json={"token": "not-a-real-token"}).status_code == 400


def test_resending_verification_invalidates_the_previous_link(mail):
    client = make_client()
    client.post("/api/v1/auth/signup", json={"email": "resend@example.com", "password": GOOD_PASSWORD})
    first_token = mail.last_token_for("resend@example.com")

    client.post("/api/v1/auth/resend-verification", json={"email": "resend@example.com"})
    second_token = mail.last_token_for("resend@example.com")
    assert second_token and second_token != first_token

    assert client.post("/api/v1/auth/verify", json={"token": first_token}).status_code == 400
    assert client.post("/api/v1/auth/verify", json={"token": second_token}).status_code == 200


def test_logout_revokes_the_session(mail):
    client, _ = register_and_verify(make_client(), mail, "bye@example.com")
    assert client.get("/api/v1/history").status_code == 200

    assert client.post("/api/v1/auth/logout").status_code == 200
    assert client.get("/api/v1/auth/me").json()["user"] is None
    assert client.get("/api/v1/history").status_code == 401

    # Logging out twice is not an error.
    assert make_client().post("/api/v1/auth/logout").status_code == 200


def test_a_stolen_cookie_stops_working_after_revoke_all(mail):
    client, _ = register_and_verify(make_client(), mail, "revoke@example.com")
    stolen = client.cookies.get(config.SESSION_COOKIE_NAME)
    assert stolen

    thief = make_client()
    thief.cookies.set(config.SESSION_COOKIE_NAME, stolen)
    assert thief.get("/api/v1/history").status_code == 200

    assert client.post("/api/v1/auth/sessions/revoke-all").status_code == 200
    assert thief.get("/api/v1/history").status_code == 401


def test_session_cookie_is_http_only(mail):
    client = make_client()
    client.post("/api/v1/auth/signup", json={"email": "cookie@example.com", "password": GOOD_PASSWORD})
    token = mail.last_token_for("cookie@example.com")
    verified = client.post("/api/v1/auth/verify", json={"token": token})

    set_cookie = verified.headers.get("set-cookie", "")
    assert config.SESSION_COOKIE_NAME in set_cookie
    assert "httponly" in set_cookie.lower()
    assert "samesite=lax" in set_cookie.lower()


# --- Enumeration and password handling ------------------------------------


def test_signup_does_not_reveal_whether_an_address_exists(mail):
    first = make_client().post(
        "/api/v1/auth/signup", json={"email": "dup@example.com", "password": GOOD_PASSWORD}
    )
    second = make_client().post(
        "/api/v1/auth/signup", json={"email": "dup@example.com", "password": OTHER_PASSWORD}
    )

    assert first.status_code == second.status_code == 202
    assert first.json() == second.json()

    # And the second signup did not quietly take over the account.
    user = user_store.get_by_email("dup@example.com")
    assert user is not None
    login = make_client().post(
        "/api/v1/auth/login", json={"email": "dup@example.com", "password": OTHER_PASSWORD}
    )
    assert login.status_code == 401


def test_login_failure_is_identical_for_unknown_and_wrong_password(mail):
    register_and_verify(make_client(), mail, "known@example.com")

    wrong = make_client().post(
        "/api/v1/auth/login", json={"email": "known@example.com", "password": "a different phrase here"}
    )
    unknown = make_client().post(
        "/api/v1/auth/login", json={"email": "ghost@example.com", "password": "a different phrase here"}
    )

    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_resend_for_an_unknown_address_looks_the_same(mail):
    known = make_client().post("/api/v1/auth/resend-verification", json={"email": "ghost2@example.com"})
    assert known.status_code == 202
    assert mail.last_token_for("ghost2@example.com") is None


@pytest.mark.parametrize(
    "password",
    [
        "short",  # under 12
        "password1234",  # breach list
        "123456789012",  # breach list / sequence
        "abcabcabcabc",  # repeated block
        "venturesim-is-great",  # contains the product name
        "policy@example.com rules",  # contains the address
    ],
)
def test_weak_passwords_are_rejected_at_signup(password):
    response = make_client().post(
        "/api/v1/auth/signup", json={"email": "policy@example.com", "password": password}
    )
    assert response.status_code == 400, f"{password!r} was accepted"
    assert response.json()["detail"]


def test_password_is_stored_only_as_a_hash(mail):
    register_and_verify(make_client(), mail, "hashed@example.com")
    user = user_store.get_by_email("hashed@example.com")

    assert user is not None
    assert user.password_hash.startswith("$2b$")
    assert GOOD_PASSWORD not in user.password_hash

    on_disk = user_store.path.read_text(encoding="utf-8")
    assert GOOD_PASSWORD not in on_disk
    assert "password_hash" in on_disk


def test_email_is_normalised_and_unique(mail):
    client, me = register_and_verify(make_client(), mail, "mixedcase@example.com")

    # The same address in a different case is the same account, not a new one.
    again = make_client().post(
        "/api/v1/auth/signup", json={"email": "  MixedCase@Example.COM  ", "password": OTHER_PASSWORD}
    )
    assert again.status_code == 202
    assert user_store.get_by_email("MIXEDCASE@EXAMPLE.COM").id == me["id"]

    login = make_client().post(
        "/api/v1/auth/login", json={"email": "MixedCase@Example.com ", "password": GOOD_PASSWORD}
    )
    assert login.status_code == 200


def test_invalid_email_is_rejected():
    response = make_client().post(
        "/api/v1/auth/signup", json={"email": "not-an-email", "password": GOOD_PASSWORD}
    )
    assert response.status_code == 400


def test_login_is_rate_limited():
    for _ in range(login_limiter.limit):
        make_client().post(
            "/api/v1/auth/login", json={"email": "brute@example.com", "password": "wrong phrase here"}
        )
    blocked = make_client().post(
        "/api/v1/auth/login", json={"email": "brute@example.com", "password": "wrong phrase here"}
    )
    assert blocked.status_code == 429


# --- Admin key boot check -------------------------------------------------


@pytest.mark.parametrize(
    "candidate",
    [
        None,
        "",
        "   ",
        "venturesim-admin",  # the exposed default
        "VentureSim-Admin",  # same value, different case
        "admin",
        "changeme",
        "short-key-123",  # under the length floor
        "aaaaaaaaaaaaaaaaaaaaaaaaaaaa",  # long but no variety
    ],
)
def test_app_refuses_a_weak_admin_key(candidate):
    with pytest.raises(ConfigurationError):
        validate_admin_key(candidate)


def test_a_strong_admin_key_is_accepted():
    import secrets

    strong = secrets.token_urlsafe(32)
    assert validate_admin_key(strong) == strong


def test_the_running_app_has_a_strong_admin_key():
    """Whatever the suite booted with, it must satisfy the same check."""
    assert validate_admin_key(config.ADMIN_KEY) == config.ADMIN_KEY
    assert config.ADMIN_KEY.lower() not in config.KNOWN_COMPROMISED_ADMIN_KEYS
