"""AUTO_VERIFY_SIGNUPS: the stopgap for running with no email provider.

The flag exists so signups work while no provider is configured. It turns
email confirmation off, so the tests that matter most here are the ones
proving it is OFF unless deliberately switched on.
"""

from __future__ import annotations

import importlib
import os
from itertools import count
from typing import Iterator

import pytest
from fastapi.testclient import TestClient

from app.auth.rate_limit import login_limiter, resend_limiter, signup_limiter

PASSWORD = "harbour-lantern-drift-91"
_seq = count(1)


def _reload_modules() -> None:
    import app.api.auth_routes
    import app.config
    import app.main

    importlib.reload(app.config)
    importlib.reload(app.api.auth_routes)
    importlib.reload(app.main)


@pytest.fixture(autouse=True)
def clean_slate() -> Iterator[None]:
    for limiter in (login_limiter, signup_limiter, resend_limiter):
        limiter.clear()
    yield
    for limiter in (login_limiter, signup_limiter, resend_limiter):
        limiter.clear()
    # reload() re-executes a module in place, so the flag stays set for every
    # later test in the run unless it is put back. Without this the whole
    # suite silently runs with confirmation turned off.
    os.environ.pop("AUTO_VERIFY_SIGNUPS", None)
    _reload_modules()


def _reload_with(monkeypatch: pytest.MonkeyPatch, value: str | None):
    """Rebuild the app with the flag set, since it is read at import time."""
    if value is None:
        monkeypatch.delenv("AUTO_VERIFY_SIGNUPS", raising=False)
    else:
        monkeypatch.setenv("AUTO_VERIFY_SIGNUPS", value)

    _reload_modules()
    import app.main

    return app.main.app


def test_defaults_to_off(monkeypatch: pytest.MonkeyPatch) -> None:
    """The dangerous setting is not the default."""
    import app.config

    monkeypatch.delenv("AUTO_VERIFY_SIGNUPS", raising=False)
    importlib.reload(app.config)
    assert app.config.AUTO_VERIFY_SIGNUPS is False


@pytest.mark.parametrize("value", ["", "0", "false", "no", "off", "maybe"])
def test_only_explicit_truthy_values_enable_it(
    monkeypatch: pytest.MonkeyPatch, value: str
) -> None:
    import app.config

    monkeypatch.setenv("AUTO_VERIFY_SIGNUPS", value)
    importlib.reload(app.config)
    assert app.config.AUTO_VERIFY_SIGNUPS is False


@pytest.mark.parametrize("value", ["1", "true", "TRUE", "yes", "on"])
def test_truthy_values_enable_it(monkeypatch: pytest.MonkeyPatch, value: str) -> None:
    import app.config

    monkeypatch.setenv("AUTO_VERIFY_SIGNUPS", value)
    importlib.reload(app.config)
    assert app.config.AUTO_VERIFY_SIGNUPS is True


def test_off_means_signup_still_needs_confirmation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    api = _reload_with(monkeypatch, None)
    client = TestClient(api)
    email = f"needs{next(_seq)}@example.test"

    res = client.post("/api/v1/auth/signup", json={"email": email, "password": PASSWORD})
    assert res.status_code == 202
    assert res.json()["auto_verified"] is False

    # Unconfirmed, so sign-in is refused.
    login = client.post("/api/v1/auth/login", json={"email": email, "password": PASSWORD})
    assert login.status_code == 403


def test_on_means_the_account_works_immediately(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    api = _reload_with(monkeypatch, "true")
    client = TestClient(api)
    email = f"auto{next(_seq)}@example.test"

    res = client.post("/api/v1/auth/signup", json={"email": email, "password": PASSWORD})
    assert res.status_code == 202
    assert res.json()["auto_verified"] is True

    # The password the person chose works, with no link in between.
    login = TestClient(api).post(
        "/api/v1/auth/login", json={"email": email, "password": PASSWORD}
    )
    assert login.status_code == 200
    assert login.json()["email_verified"] is True


def test_password_policy_still_applies_when_on(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Skipping confirmation must not also skip the password rules."""
    api = _reload_with(monkeypatch, "true")
    res = TestClient(api).post(
        "/api/v1/auth/signup",
        json={"email": f"weak{next(_seq)}@example.test", "password": "short"},
    )
    assert res.status_code == 400


def test_existing_address_is_indistinguishable_when_on(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The reply must not reveal whether an address is already registered."""
    api = _reload_with(monkeypatch, "true")
    client = TestClient(api)
    email = f"dupe{next(_seq)}@example.test"

    first = client.post("/api/v1/auth/signup", json={"email": email, "password": PASSWORD})
    second = client.post("/api/v1/auth/signup", json={"email": email, "password": PASSWORD})
    assert first.status_code == second.status_code
    assert first.json() == second.json()
