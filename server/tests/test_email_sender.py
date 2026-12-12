"""Outbound email: provider selection, and the Brevo sender's behaviour.

The rule this file exists to protect is that a send never raises. The account
is already created by the time the email goes out, so a provider that is slow,
down or misconfigured must not turn a successful signup into a 500.
"""

from __future__ import annotations

from typing import Any, Dict

import httpx
import pytest

from app.auth import email_sender as email_module
from app.auth.email_sender import (
    BrevoEmailSender,
    LoggingEmailSender,
    get_email_sender,
    parse_sender,
    send_verification_email,
)


class _Response:
    """Just enough of httpx.Response for the sender's two checks."""

    def __init__(self, status_code: int, text: str = "") -> None:
        self.status_code = status_code
        self.text = text


def _sender(**kwargs: Any) -> BrevoEmailSender:
    defaults: Dict[str, Any] = {
        "api_key": "xkeysib-test-not-a-real-one",
        "sender_name": "VentureSim",
        "sender_email": "no-reply@example.test",
    }
    defaults.update(kwargs)
    return BrevoEmailSender(**defaults)


@pytest.fixture
def brevo_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EMAIL_PROVIDER", "brevo")
    monkeypatch.setenv("BREVO_API_KEY", "xkeysib-test-not-a-real-one")
    monkeypatch.setenv("EMAIL_FROM", "VentureSim <no-reply@example.test>")


# --- reading EMAIL_FROM ---------------------------------------------------


@pytest.mark.parametrize(
    "value,expected",
    [
        ("VentureSim <no-reply@example.test>", ("VentureSim", "no-reply@example.test")),
        ("no-reply@example.test", ("", "no-reply@example.test")),
        ("  Spaced Out  <a@b.test>  ", ("Spaced Out", "a@b.test")),
        ("not an address", ("", "")),
        ("", ("", "")),
    ],
)
def test_parse_sender(value: str, expected: tuple) -> None:
    assert parse_sender(value) == expected


# --- provider selection ---------------------------------------------------


def test_brevo_is_selected_when_fully_configured(brevo_env: None) -> None:
    assert isinstance(get_email_sender(), BrevoEmailSender)


@pytest.mark.parametrize("missing", ["BREVO_API_KEY", "EMAIL_FROM"])
def test_incomplete_config_falls_back_instead_of_crashing(
    brevo_env: None, monkeypatch: pytest.MonkeyPatch, missing: str
) -> None:
    """A half-set provider must degrade to logging, never raise at import."""
    monkeypatch.delenv(missing)
    assert isinstance(get_email_sender(), LoggingEmailSender)


def test_unusable_from_address_falls_back(
    brevo_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("EMAIL_FROM", "VentureSim")  # no address at all
    assert isinstance(get_email_sender(), LoggingEmailSender)


def test_unknown_provider_falls_back(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EMAIL_PROVIDER", "carrier-pigeon")
    assert isinstance(get_email_sender(), LoggingEmailSender)


# --- what Brevo actually receives -----------------------------------------


def test_send_posts_the_message_to_brevo(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: Dict[str, Any] = {}

    def fake_post(url: str, **kwargs: Any) -> _Response:
        captured["url"] = url
        captured.update(kwargs)
        return _Response(201)

    monkeypatch.setattr(email_module.httpx, "post", fake_post)
    _sender().send(
        to="founder@example.test", subject="Confirm your email", body="link here"
    )

    assert captured["url"] == "https://api.brevo.com/v3/smtp/email"
    # Brevo authenticates on its own header, not Bearer.
    assert captured["headers"]["api-key"] == "xkeysib-test-not-a-real-one"
    assert "Authorization" not in captured["headers"]
    assert captured["json"] == {
        "sender": {"email": "no-reply@example.test", "name": "VentureSim"},
        "to": [{"email": "founder@example.test"}],
        "subject": "Confirm your email",
        "textContent": "link here",
    }
    # A hung provider must not hang the signup request behind it.
    assert captured["timeout"] == BrevoEmailSender.timeout_seconds


def test_sender_name_is_omitted_when_there_is_none(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: Dict[str, Any] = {}

    def fake_post(url: str, **kwargs: Any) -> _Response:
        captured.update(kwargs)
        return _Response(201)

    monkeypatch.setattr(email_module.httpx, "post", fake_post)
    _sender(sender_name="").send(to="a@b.test", subject="s", body="b")

    # Brevo rejects an empty name rather than ignoring it.
    assert captured["json"]["sender"] == {"email": "no-reply@example.test"}


def test_verification_email_carries_a_single_use_link(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: Dict[str, Any] = {}

    def fake_post(url: str, **kwargs: Any) -> _Response:
        captured.update(kwargs)
        return _Response(201)

    monkeypatch.setattr(email_module.httpx, "post", fake_post)
    send_verification_email(_sender(), to="founder@example.test", token="tok_abc123")

    assert "?verify=tok_abc123" in captured["json"]["textContent"]


# --- the rule: a send never raises ----------------------------------------


def test_network_failure_is_swallowed(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_post(url: str, **kwargs: Any) -> _Response:
        raise httpx.ConnectError("provider unreachable")

    monkeypatch.setattr(email_module.httpx, "post", fake_post)
    # No exception: the account exists and "resend confirmation" can recover it.
    _sender().send(to="founder@example.test", subject="s", body="b")


def test_timeout_is_swallowed(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_post(url: str, **kwargs: Any) -> _Response:
        raise httpx.ReadTimeout("too slow")

    monkeypatch.setattr(email_module.httpx, "post", fake_post)
    _sender().send(to="founder@example.test", subject="s", body="b")


def test_rejection_is_logged_not_raised(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    def fake_post(url: str, **kwargs: Any) -> _Response:
        return _Response(400, '{"message":"sender not valid"}')

    monkeypatch.setattr(email_module.httpx, "post", fake_post)
    with caplog.at_level("ERROR", logger="venturesim.email"):
        _sender().send(to="founder@example.test", subject="s", body="b")

    # The operator needs to see why, or a dead mailbox looks like a working one.
    assert "400" in caplog.text
    assert "sender not valid" in caplog.text


def test_api_key_is_never_logged(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    secret = "xkeysib-super-secret-value"

    def fake_post(url: str, **kwargs: Any) -> _Response:
        return _Response(500, "upstream exploded")

    monkeypatch.setattr(email_module.httpx, "post", fake_post)
    with caplog.at_level("ERROR", logger="venturesim.email"):
        _sender(api_key=secret).send(to="founder@example.test", subject="s", body="b")

    assert secret not in caplog.text


def test_201_is_a_success_not_an_error(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """Brevo answers 201, not 200 -- a naive ``== 200`` check would log a failure."""

    def fake_post(url: str, **kwargs: Any) -> _Response:
        return _Response(201, '{"messageId":"<x@brevo>"}')

    monkeypatch.setattr(email_module.httpx, "post", fake_post)
    with caplog.at_level("ERROR", logger="venturesim.email"):
        _sender().send(to="founder@example.test", subject="s", body="b")

    assert caplog.text == ""
