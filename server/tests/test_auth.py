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
from app.auth.user_store import normalise_email, user_store
from app.config import parse_admin_emails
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


def make_admin(
    client: TestClient, mail: RecordingEmailSender, email: str
) -> Tuple[TestClient, Dict[str, object]]:
    """A signed-in *granted* admin: may edit the questionnaire, may not grant
    admin. Use ``make_owner`` for the admin account itself."""
    client, body = register_and_verify(client, mail, email)
    user = user_store.get_by_email(email)
    assert user is not None
    user_store.set_admin(user.id, True)
    return client, body


def make_owner(
    client: TestClient, mail: RecordingEmailSender, monkeypatch
) -> Tuple[TestClient, Dict[str, object]]:
    """A signed-in admin *account* -- the owner tier.

    Ownership is derived from config, so a test becomes the owner by being the
    configured address, exactly as the deployment does it. There is no way to
    acquire it through the API, which is the property under test.
    """
    import app.auth.dependencies as deps
    import app.api.routes as routes_mod
    import app.auth.user_store as us
    from app.auth.passwords import hash_password

    email = "admin@venturesim.app"
    # The store is global and survives between tests, so this is idempotent:
    # create the account the way the deployment does, then just sign in.
    existing = user_store.get_by_email(email)
    if existing is None:
        existing = user_store.ensure_admin_account(email, hash_password(GOOD_PASSWORD))
    user_store.set_admin(existing.id, True)

    for module in (deps, routes_mod, us):
        monkeypatch.setattr(module, "is_owner_email", lambda e: normalise_email(e or "") == email)

    res = client.post("/api/v1/auth/login", json={"email": email, "password": GOOD_PASSWORD})
    assert res.status_code == 200, res.text
    return client, res.json()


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


def test_admin_orphan_listing_is_closed_to_everyone_but_an_admin(mail):
    """401 for a stranger, 403 for a founder, 200 for an admin -- the three
    answers have to stay distinct, or 'who are you' and 'may you' blur."""
    anon = make_client()
    assert anon.get("/api/v1/admin/history/orphaned").status_code == 401

    founder, _ = register_and_verify(make_client(), mail, "orphan-founder@example.com")
    assert founder.get("/api/v1/admin/history/orphaned").status_code == 403

    admin, _ = make_admin(make_client(), mail, "orphan-admin@example.com")
    assert admin.get("/api/v1/admin/history/orphaned").status_code == 200


def test_a_presented_header_cannot_make_anyone_an_admin(mail):
    """The whole point of the change: admin is not something you can hand the
    server, it is something your account is."""
    founder, _ = register_and_verify(make_client(), mail, "header-founder@example.com")
    for header in ({"X-Admin-Key": "anything"}, {"X-Admin-Key": ""}):
        assert founder.get("/api/v1/admin/questions", headers=header).status_code == 403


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


def test_admin_emails_are_normalised_once():
    parsed = parse_admin_emails("  Owner@Example.COM , second@example.com ,, ")
    assert parsed == {"owner@example.com", "second@example.com"}


def test_no_admin_emails_means_no_admins():
    assert parse_admin_emails(None) == frozenset()
    assert parse_admin_emails("") == frozenset()
    assert parse_admin_emails("   ") == frozenset()


def test_accounts_are_not_admins_by_default(mail):
    _, body = register_and_verify(make_client(), mail, "ordinary@example.com")
    assert body["is_admin"] is False


def test_an_admin_can_appoint_another(mail, monkeypatch):
    admin, _ = make_owner(make_client(), mail, monkeypatch)
    _, other = register_and_verify(make_client(), mail, "deputy@example.com")
    assert other["is_admin"] is False

    promoted = admin.post(f"/api/v1/admin/users/{other['id']}/admin", json={"is_admin": True})
    assert promoted.status_code == 200
    assert promoted.json()["is_admin"] is True
    assert user_store.get(other["id"]).is_admin is True


def test_the_last_admin_cannot_stand_down(tmp_path):
    """On its own store: the shared one carries admins from other tests, and
    'the last admin' is only meaningful when you know the whole table."""
    from app.auth.user_store import LastAdminError, UserStore

    store = UserStore(path=tmp_path / "users.json")
    first = store.create("solo@example.com", "hash")
    store.set_admin(first.id, True)

    with pytest.raises(LastAdminError):
        store.set_admin(first.id, False)
    assert store.get(first.id).is_admin is True

    second = store.create("second@example.com", "hash")
    store.set_admin(second.id, True)

    # with a second admin in place, standing down is allowed
    assert store.set_admin(first.id, False).is_admin is False


def test_an_existing_account_is_promoted_when_its_address_is_listed(tmp_path, monkeypatch):
    """The bootstrap has to reach accounts that already exist, or the first
    admin could only ever be someone who signed up after the list was set."""
    import app.auth.user_store as us

    store = us.UserStore(path=tmp_path / "users.json")
    existing = store.create("owner@example.com", "hash")
    assert existing.is_admin is False

    monkeypatch.setattr(us, "ADMIN_EMAILS", frozenset({"owner@example.com"}))
    reloaded = us.UserStore(path=tmp_path / "users.json")
    assert reloaded.get(existing.id).is_admin is True


def test_dropping_an_address_from_the_list_does_not_demote(tmp_path, monkeypatch):
    """Losing admin because an env var was edited is a bad surprise, so
    withdrawal stays an explicit act."""
    import app.auth.user_store as us

    monkeypatch.setattr(us, "ADMIN_EMAILS", frozenset({"owner@example.com"}))
    store = us.UserStore(path=tmp_path / "users.json")
    owner = store.create("owner@example.com", "hash")
    assert owner.is_admin is True

    monkeypatch.setattr(us, "ADMIN_EMAILS", frozenset())
    reloaded = us.UserStore(path=tmp_path / "users.json")
    assert reloaded.get(owner.id).is_admin is True


def test_a_founder_cannot_promote_themselves(mail):
    founder, body = register_and_verify(make_client(), mail, "ambitious@example.com")
    denied = founder.post(f"/api/v1/admin/users/{body['id']}/admin", json={"is_admin": True})
    assert denied.status_code == 403
    assert user_store.get(body["id"]).is_admin is False


def test_only_the_admin_account_can_see_the_account_list(mail, monkeypatch):
    anon = make_client()
    assert anon.get("/api/v1/admin/users").status_code == 401

    founder, _ = register_and_verify(make_client(), mail, "nosy@example.com")
    assert founder.get("/api/v1/admin/users").status_code == 403

    owner, _ = make_owner(make_client(), mail, monkeypatch)
    listed = owner.get("/api/v1/admin/users")
    assert listed.status_code == 200
    assert any(p["email"] == "nosy@example.com" for p in listed.json())


def test_the_account_list_never_carries_a_password_hash(mail, monkeypatch):
    owner, _ = make_owner(make_client(), mail, monkeypatch)
    for person in owner.get("/api/v1/admin/users").json():
        assert "password_hash" not in person


def test_admin_can_grant_but_not_create_or_edit_accounts(mail, monkeypatch):
    """The admin area is for granting admin, not for running accounts.

    Creating an account, changing an address and deleting someone are
    deliberately not offered, so the absence of those routes is the behaviour
    under test -- a later convenience endpoint should fail this.
    """
    admin, body = make_owner(make_client(), mail, monkeypatch)
    _, subject = register_and_verify(make_client(), mail, "bounded@example.com")
    user_id = subject["id"]

    unoffered = (
        admin.post("/api/v1/admin/users", json={"email": "new@example.com", "password": GOOD_PASSWORD}),
        admin.put(f"/api/v1/admin/users/{user_id}", json={"email": "renamed@example.com"}),
        admin.patch(f"/api/v1/admin/users/{user_id}", json={"email": "renamed@example.com"}),
        admin.delete(f"/api/v1/admin/users/{user_id}"),
    )
    for res in unoffered:
        assert res.status_code in (404, 405), res.request.url

    # The one change the area does offer still works.
    assert admin.post(
        f"/api/v1/admin/users/{user_id}/admin", json={"is_admin": True}
    ).status_code == 200


# --- The first admin ------------------------------------------------------


def test_the_admin_account_is_seeded_verified_and_admin(tmp_path):
    """The deployment creates the admin account; nobody signs up as it."""
    from app.auth.passwords import hash_password, verify_password
    from app.auth.user_store import UserStore

    store = UserStore(path=tmp_path / "users.json")
    created = store.ensure_admin_account("admin@venturesim.app", hash_password("a strong seed phrase"))

    assert created is not None
    assert created.is_admin is True
    # Verified on purpose: no one can click a link sent to a role address, and
    # an unverified admin account is a signup slot under a privileged name.
    assert created.email_verified is True
    assert verify_password("a strong seed phrase", created.password_hash)


def test_seeding_never_overwrites_an_existing_account(tmp_path):
    """A restart must not quietly reset an admin's password."""
    from app.auth.passwords import hash_password, verify_password
    from app.auth.user_store import UserStore

    store = UserStore(path=tmp_path / "users.json")
    store.ensure_admin_account("admin@venturesim.app", hash_password("the original phrase"))

    again = store.ensure_admin_account("admin@venturesim.app", hash_password("a different phrase"))
    assert again is None

    kept = store.get_by_email("admin@venturesim.app")
    assert verify_password("the original phrase", kept.password_hash)
    assert not verify_password("a different phrase", kept.password_hash)


def test_signing_up_as_the_admin_address_is_refused_once_it_is_seeded(tmp_path):
    """The race this closes: with email confirmation off, an unseeded admin
    address would make an admin of whoever registered it first."""
    from app.auth.passwords import hash_password
    from app.auth.user_store import EmailAlreadyRegistered, UserStore

    store = UserStore(path=tmp_path / "users.json")
    store.ensure_admin_account("admin@venturesim.app", hash_password("the seed phrase"))

    with pytest.raises(EmailAlreadyRegistered):
        store.create("admin@venturesim.app", hash_password("an outsider's password"))

    # and the casing trick does not get around it
    with pytest.raises(EmailAlreadyRegistered):
        store.create("Admin@VentureSim.App", hash_password("an outsider's password"))


def test_the_default_admin_address_is_a_role_account():
    from app.config import DEFAULT_ADMIN_EMAIL, parse_admin_emails

    assert DEFAULT_ADMIN_EMAIL == "admin@venturesim.app"
    # an explicit list still wins
    assert parse_admin_emails("someone@example.com") == {"someone@example.com"}


# --- The two tiers: holding admin vs. deciding who holds it ---------------


def test_a_granted_admin_cannot_grant_admin_to_anyone(mail, monkeypatch):
    """The property this tier exists for: admin must not spread sideways.

    An account given admin can edit the questionnaire. It cannot pass that on,
    so every admin traces back to the one account the deployment controls.
    """
    granted, _ = make_admin(make_client(), mail, "granted@example.com")
    _, bystander = register_and_verify(make_client(), mail, "bystander@example.com")
    import app.auth.dependencies as deps
    import app.api.routes as routes_mod
    for module in (deps, routes_mod):
        monkeypatch.setattr(module, "is_owner_email", lambda e: False)

    # it may still do the job it was given
    assert granted.get("/api/v1/admin/questions").status_code == 200

    # but not this one
    assert granted.get("/api/v1/admin/users").status_code == 403
    refused = granted.post(
        f"/api/v1/admin/users/{bystander['id']}/admin", json={"is_admin": True}
    )
    assert refused.status_code == 403
    assert user_store.get(bystander["id"]).is_admin is False


def test_a_granted_admin_cannot_withdraw_anyone_elses_admin(mail, monkeypatch):
    granted, _ = make_admin(make_client(), mail, "granted2@example.com")
    _, other = register_and_verify(make_client(), mail, "other-admin@example.com")
    victim = user_store.get_by_email("other-admin@example.com")
    user_store.set_admin(victim.id, True)

    import app.auth.dependencies as deps
    import app.api.routes as routes_mod
    for module in (deps, routes_mod):
        monkeypatch.setattr(module, "is_owner_email", lambda e: False)

    refused = granted.post(f"/api/v1/admin/users/{victim.id}/admin", json={"is_admin": False})
    assert refused.status_code == 403
    assert user_store.get(victim.id).is_admin is True


def test_the_admin_account_can_grant_and_withdraw(mail, monkeypatch):
    owner, _ = make_owner(make_client(), mail, monkeypatch)
    _, person = register_and_verify(make_client(), mail, "promotable@example.com")

    assert owner.get("/api/v1/admin/users").status_code == 200

    promoted = owner.post(f"/api/v1/admin/users/{person['id']}/admin", json={"is_admin": True})
    assert promoted.status_code == 200
    assert promoted.json()["is_admin"] is True
    assert promoted.json()["is_owner"] is False

    withdrawn = owner.post(f"/api/v1/admin/users/{person['id']}/admin", json={"is_admin": False})
    assert withdrawn.status_code == 200
    assert user_store.get(person["id"]).is_admin is False


def test_the_admin_account_cannot_have_its_own_admin_withdrawn(mail, monkeypatch):
    owner, body = make_owner(make_client(), mail, monkeypatch)
    # even with other admins around, so this is not the last-admin rule
    _, spare = register_and_verify(make_client(), mail, "spare-admin@example.com")
    owner.post(f"/api/v1/admin/users/{spare['id']}/admin", json={"is_admin": True})

    refused = owner.post(f"/api/v1/admin/users/{body['id']}/admin", json={"is_admin": False})
    assert refused.status_code == 409
    assert user_store.get(body["id"]).is_admin is True


def test_ownership_is_reported_but_never_settable(mail, monkeypatch):
    """There is no request that confers ownership -- it is read from config."""
    owner, body = make_owner(make_client(), mail, monkeypatch)
    me = owner.get("/api/v1/auth/me").json()["user"]
    assert me["is_owner"] is True

    # the grant endpoint takes only is_admin; is_owner in the body is ignored
    _, person = register_and_verify(make_client(), mail, "hopeful@example.com")
    owner.post(
        f"/api/v1/admin/users/{person['id']}/admin",
        json={"is_admin": True, "is_owner": True},
    )
    listed = {p["email"]: p for p in owner.get("/api/v1/admin/users").json()}
    assert listed["hopeful@example.com"]["is_admin"] is True
    assert listed["hopeful@example.com"]["is_owner"] is False
