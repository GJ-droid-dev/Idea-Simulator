"""POST /api/v1/auth/password.

Two rules this file exists for: the current password must be proved, and
changing it must sign every *other* device out while keeping the caller
signed in.
"""

from __future__ import annotations

from typing import Tuple

import pytest
from fastapi.testclient import TestClient

from itertools import count

from app.auth.rate_limit import login_limiter, resend_limiter, signup_limiter
from app.auth.user_store import user_store
from app.main import app

OLD = "harbour-lantern-drift-91"
NEW = "cinder-quarry-bramble-47"

# The stores persist across tests by design, so every test gets its own
# address rather than trying to tear the previous one down.
_seq = count(1)


@pytest.fixture(autouse=True)
def clean_slate():
    """Each test starts with no rate-limit history."""
    for limiter in (login_limiter, signup_limiter, resend_limiter):
        limiter.clear()
    yield
    for limiter in (login_limiter, signup_limiter, resend_limiter):
        limiter.clear()


def _signed_in_client() -> Tuple[TestClient, TestClient, str]:
    """A fresh confirmed account, signed in on two separate clients."""
    email = f"pw{next(_seq)}@example.test"
    client = TestClient(app)
    assert client.post(
        "/api/v1/auth/signup", json={"email": email, "password": OLD}
    ).status_code == 202
    user = user_store.get_by_email(email)
    assert user is not None
    user_store.mark_verified(user.id)

    first = TestClient(app)
    assert first.post(
        "/api/v1/auth/login", json={"email": email, "password": OLD}
    ).status_code == 200
    second = TestClient(app)
    assert second.post(
        "/api/v1/auth/login", json={"email": email, "password": OLD}
    ).status_code == 200
    return first, second, email


def test_requires_a_signed_in_caller() -> None:
    anon = TestClient(app)
    r = anon.post(
        "/api/v1/auth/password",
        json={"current_password": OLD, "new_password": NEW},
    )
    assert r.status_code == 401


def test_wrong_current_password_is_refused() -> None:
    first, _, email = _signed_in_client()
    r = first.post(
        "/api/v1/auth/password",
        json={"current_password": "not-the-password-at-all", "new_password": NEW},
    )
    assert r.status_code == 401
    # And the old one still works, i.e. nothing was changed.
    fresh = TestClient(app)
    assert fresh.post("/api/v1/auth/login", json={"email": email, "password": OLD}).status_code == 200


def test_new_password_must_meet_the_policy() -> None:
    first, _, email = _signed_in_client()
    r = first.post(
        "/api/v1/auth/password",
        json={"current_password": OLD, "new_password": "short"},
    )
    assert r.status_code == 400


def test_new_password_must_differ() -> None:
    first, _, email = _signed_in_client()
    r = first.post(
        "/api/v1/auth/password",
        json={"current_password": OLD, "new_password": OLD},
    )
    assert r.status_code == 400


def test_change_swaps_the_password() -> None:
    first, _, email = _signed_in_client()
    r = first.post(
        "/api/v1/auth/password",
        json={"current_password": OLD, "new_password": NEW},
    )
    assert r.status_code == 200

    fresh = TestClient(app)
    assert fresh.post("/api/v1/auth/login", json={"email": email, "password": NEW}).status_code == 200
    assert fresh.post("/api/v1/auth/login", json={"email": email, "password": OLD}).status_code == 401


def test_other_devices_are_signed_out_and_the_caller_is_not() -> None:
    """The reason the endpoint exists: a leaked password must not leave a live
    session behind for whoever leaked it."""
    first, second, email = _signed_in_client()

    r = first.post(
        "/api/v1/auth/password",
        json={"current_password": OLD, "new_password": NEW},
    )
    assert r.status_code == 200
    assert r.json()["other_sessions_signed_out"] >= 1

    # The other device is out.
    assert second.get("/api/v1/auth/me").json()["user"] is None
    # The one that made the change is still in.
    assert first.get("/api/v1/auth/me").json()["user"]["email"] == email
