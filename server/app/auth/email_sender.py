"""Pluggable outbound email.

No provider is configured in this repository and none is invented here. The
interface is one method, so wiring a real one later means adding a class below
and one ``elif`` in :func:`get_email_sender` -- nothing else in the app changes.

Providers worth considering, all with a usable free tier and a plain HTTPS API
(no SDK needed): Resend, Postmark, Mailgun, Amazon SES, Brevo. Pick one, set
``EMAIL_PROVIDER`` plus that provider's API key as deployment secrets, and add
the sender class.

Until then ``EMAIL_PROVIDER`` is unset and the logging sender writes the
verification link to the application log. That is correct for development and
*not* correct for production: in production the app logs a loud warning on every
send so that this cannot be mistaken for working email.
"""

from __future__ import annotations

import logging
import os
from typing import Protocol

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
    logger.error(
        "EMAIL_PROVIDER=%r is not implemented. Falling back to the logging sender; "
        "verification emails are NOT being delivered.",
        provider,
    )
    return LoggingEmailSender()


email_sender: EmailSender = get_email_sender()
