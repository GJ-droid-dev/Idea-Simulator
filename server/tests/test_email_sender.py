"""Outbound email: provider selection, and the Resend sender's behaviour.

The rule this file exists to protect is that a send never raises. The account
is already created by the time the email goes out, so a provider that is slow,
down or misconfigured must not turn a successful signup into a 500.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import httpx
import pytest

from app.auth import email_sender as email_module
from app.auth.email_sender import (
    LoggingEmailSender,
    ResendEmailSender,
    get_email_sender,
    send_verification_email,
)


class _Response:
    """Just enough of httpx.Response for the sender's two checks."""

    def __init__(self, status_code: int, text: str = "") -> None:
        self.status_code = status_code
        self.text = text


@pytest.fixture
def resend_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EMAIL_PROVIDER", "resend")
    monkeypatch.setenv("RESEND_API_KEY", "re_test_key_not_a_real_one")
    monkeypatch.setenv("EMAIL_FROM", "VentureSim <no-reply@example.test>")


# --- provider selection ---------------------------------------------------


def test_resend_is_selected_when_fully_configured(resend_env: None) -> None:
    sender = get_email_sender()
    assert isinstance(sender, ResendEmailSender)


@pytest.mark.parametrize("missing", ["RESEND_API_KEY", "EMAIL_FROM"])
def test_incomplete_resend_config_falls_back_instead_of_crashing(
    resend_env: None, monkeypatch: pytest.MonkeyPatch, missing: str
) -> None:
    """A half-set provider must degrade to logging, never raise at import."""
    monkeypatch.delenv(missing)
    assert isinstance(get_email_sender(), LoggingEmailSender)


def test_unknown_provider_falls_back(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EMAIL_PROVIDER", "carrier-pigeon")
    assert isinstance(get_email_sender(), LoggingEmailSender)


# --- what Resend actually receives ----------------------------------------


def test_send_posts_the_message_to_resend(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: Dict[str, Any] = {}

    def fake_post(url: str, **kwargs: Any) -> _Response:
        captured["url"] = url
        captured.update(kwargs)
        return _Response(200)

    monkeypatch.setattr(email_module.httpx, "post", fake_post)
    ResendEmailSender(api_key="re_k", sender="VentureSim <no-reply@example.test>").send(
        to="founder@example.test", subject="Confirm your email", body="link here"
    )

    assert captured["url"] == "https://api.resend.com/emails"
    assert captured["headers"]["Authorization"] == "Bearer re_k"
    assert captured["json"] == {
        "from": "VentureSim <no-reply@example.test>",
        "to": ["founder@example.test"],
        "subject": "Confirm your email",
        "text": "link here",
    }
    # A hung provider must not hang the signup request behind it.
    assert captured["timeout"] == ResendEmailSender.timeout_seconds


def test_verification_email_carries_a_single_use_link(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: Dict[str, Any] = {}

    def fake_post(url: str, **kwargs: Any) -> _Response:
        captured.update(kwargs)
        return _Response(200)

    monkeypatch.setattr(email_module.httpx, "post", fake_post)
    send_verification_email(
        ResendEmailSender(api_key="re_k", sender="x@example.test"),
        to="founder@example.test",
        token="tok_abc123",
    )

    assert "?verify=tok_abc123" in captured["json"]["text"]


# --- the rule: a send never raises ----------------------------------------


def test_network_failure_is_swallowed(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_post(url: str, **kwargs: Any) -> _Response:
        raise httpx.ConnectError("provider unreachable")

    monkeypatch.setattr(email_module.httpx, "post", fake_post)
    # No exception: the account exists and "resend confirmation" can recover it.
    ResendEmailSender(api_key="re_k", sender="x@example.test").send(
        to="founder@example.test", subject="s", body="b"
    )


def test_timeout_is_swallowed(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_post(url: str, **kwargs: Any) -> _Response:
        raise httpx.ReadTimeout("too slow")

    monkeypatch.setattr(email_module.httpx, "post", fake_post)
    ResendEmailSender(api_key="re_k", sender="x@example.test").send(
        to="founder@example.test", subject="s", body="b"
    )


def test_rejection_is_logged_not_raised(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    def fake_post(url: str, **kwargs: Any) -> _Response:
        return _Response(422, '{"message":"domain is not verified"}')

    monkeypatch.setattr(email_module.httpx, "post", fake_post)
    with caplog.at_level("ERROR", logger="venturesim.email"):
        ResendEmailSender(api_key="re_k", sender="x@example.test").send(
            to="founder@example.test", subject="s", body="b"
        )

    # The operator needs to see why, or a dead mailbox looks like a working one.
    assert "422" in caplog.text
    assert "domain is not verified" in caplog.text


def test_api_key_is_never_logged(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    secret = "re_super_secret_value"

    def fake_post(url: str, **kwargs: Any) -> _Response:
        return _Response(500, "upstream exploded")

    monkeypatch.setattr(email_module.httpx, "post", fake_post)
    with caplog.at_level("ERROR", logger="venturesim.email"):
        ResendEmailSender(api_key=secret, sender="x@example.test").send(
            to="founder@example.test", subject="s", body="b"
        )

    assert secret not in caplog.text
