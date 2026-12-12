"""Pluggable outbound email.

The interface is one method, so adding another provider means a class below and
one ``elif`` in :func:`get_email_sender` -- nothing else in the app changes.
Resend is implemented; Postmark, Mailgun, SES and Brevo would each slot in the
same way.

To deliver mail, set ``EMAIL_PROVIDER=resend`` and ``RESEND_API_KEY`` as
deployment secrets, and ``EMAIL_FROM`` to a sender on a domain verified with
the provider.

With ``EMAIL_PROVIDER`` unset the logging sender writes the verification link
to the application log. That is correct for development and *not* correct for
production: in production the app logs a loud error on every send so that this
cannot be mistaken for working email.

Nothing in here raises. A signup that has already created the account must not
fail because the provider was slow or down -- the error is logged and the
account can be recovered with "resend confirmation". Misconfiguration is loud
but never fatal at boot, deliberately: a bad email secret should not be able to
take the whole API down the way a bad admin key can.
"""

from __future__ import annotations

import logging
import os
from typing import Protocol

import httpx

from app.config import IS_PRODUCTION, PUBLIC_APP_URL

logger = logging.getLogger("venturesim.email")


def verification_link(token: str) -> str:
    """The URL that goes in the email. The SPA reads ``?verify=`` on load."""
    return f"{PUBLIC_APP_URL}/?verify={token}"


class EmailSender(Protocol):
    """Minimal contract: deliver one message to one address."""

    def send(self, *, to: str, subject: str, body: str) -> None:  # pragma: no cover - protocol
        ...


class LoggingEmailSender:
    """Development sender: logs the message instead of delivering it."""

    name = "logging"

    def send(self, *, to: str, subject: str, body: str) -> None:
        if IS_PRODUCTION:
            logger.error(
                "EMAIL NOT SENT: no email provider is configured (EMAIL_PROVIDER is unset) "
                "so %r never received %r. Configure a provider.",
                to,
                subject,
            )
            return
        logger.warning(
            "[dev email] to=%s subject=%s\n%s",
            to,
            subject,
            body,
        )


class ResendEmailSender:
    """Delivers through Resend's HTTPS API (https://resend.com/docs).

    One POST, no SDK. Network and API errors are logged, never raised: see the
    module docstring for why a failed send must not fail the request.
    """

    name = "resend"
    endpoint = "https://api.resend.com/emails"
    timeout_seconds = 10.0

    def __init__(self, api_key: str, sender: str) -> None:
        self._api_key = api_key
        self._sender = sender

    def send(self, *, to: str, subject: str, body: str) -> None:
        try:
            response = httpx.post(
                self.endpoint,
                headers={
                    "Authorization": f"Bearer {self._api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "from": self._sender,
                    "to": [to],
                    "subject": subject,
                    "text": body,
                },
                timeout=self.timeout_seconds,
            )
        except httpx.HTTPError as exc:
            # The address is useful for support; the body may hold a token, so
            # it is never logged.
            logger.error("Resend request failed for %r: %s", to, exc)
            return

        if response.status_code >= 400:
            logger.error(
                "Resend refused the message for %r: HTTP %s %s",
                to,
                response.status_code,
                response.text[:500],
            )
            return

        logger.info("Sent %r to %s via Resend", subject, to)


class NullEmailSender:
    """Swallows everything. For tests that assert on the store, not the mail."""

    name = "null"

    def send(self, *, to: str, subject: str, body: str) -> None:
        return None


def send_verification_email(sender: EmailSender, *, to: str, token: str) -> None:
    link = verification_link(token)
    sender.send(
        to=to,
        subject="Confirm your email for VentureSim",
        body=(
            "Welcome to VentureSim.\n\n"
            "Confirm this address to start saving your business ideas:\n\n"
            f"{link}\n\n"
            "The link works once and expires in 24 hours. If you did not create an "
            "account, you can ignore this email."
        ),
    )


def get_email_sender() -> EmailSender:
    """Resolve the configured sender. Unknown or unset falls back to logging."""
    provider = os.getenv("EMAIL_PROVIDER", "").strip().lower()
    if provider in {"", "logging", "log", "console"}:
        return LoggingEmailSender()
    if provider in {"null", "none", "noop"}:
        return NullEmailSender()
    if provider == "resend":
        api_key = os.getenv("RESEND_API_KEY", "").strip()
        sender = os.getenv("EMAIL_FROM", "").strip()
        missing = [
            name
            for name, value in (("RESEND_API_KEY", api_key), ("EMAIL_FROM", sender))
            if not value
        ]
        if missing:
            logger.error(
                "EMAIL_PROVIDER=resend but %s %s not set. Falling back to the logging "
                "sender; verification emails are NOT being delivered.",
                " and ".join(missing),
                "is" if len(missing) == 1 else "are",
            )
            return LoggingEmailSender()
        return ResendEmailSender(api_key=api_key, sender=sender)
    logger.error(
        "EMAIL_PROVIDER=%r is not implemented. Falling back to the logging sender; "
        "verification emails are NOT being delivered.",
        provider,
    )
    return LoggingEmailSender()


email_sender: EmailSender = get_email_sender()
