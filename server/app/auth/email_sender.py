"""Pluggable outbound email.

The interface is one method, so adding another provider means a class below and
one ``elif`` in :func:`get_email_sender` -- nothing else in the app changes.
Brevo is implemented; Resend, Postmark, Mailgun and SES would each slot in the
same way. Brevo is the one here because it verifies a single sender address --
any mailbox you control, a free one included -- where Resend and Postmark need
a domain you can add DNS records to. VentureSim is served from a Fly subdomain
nobody here owns, so a domain-only provider could not send to real users at
all.

To deliver mail, set ``EMAIL_PROVIDER=brevo`` and ``BREVO_API_KEY`` as
deployment secrets, and ``EMAIL_FROM`` to the address verified with the
provider.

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
from email.utils import parseaddr
from typing import Dict, Protocol, Tuple

import httpx

from app.config import IS_PRODUCTION, PUBLIC_APP_URL

logger = logging.getLogger("venturesim.email")


def verification_link(token: str) -> str:
    """The URL that goes in the email. The SPA reads ``?verify=`` on load."""
    return f"{PUBLIC_APP_URL}/?verify={token}"


def parse_sender(value: str) -> Tuple[str, str]:
    """Split ``Name <a@b.com>`` into its parts; a bare address has no name.

    Brevo wants the display name and the address as separate fields, where the
    configured value is one string.
    """
    name, address = parseaddr(value)
    if "@" not in address:
        return "", ""
    return name.strip(), address.strip()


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


class BrevoEmailSender:
    """Delivers through Brevo's transactional API (https://developers.brevo.com).

    One POST, no SDK. Network and API errors are logged, never raised: see the
    module docstring for why a failed send must not fail the request.
    """

    name = "brevo"
    endpoint = "https://api.brevo.com/v3/smtp/email"
    timeout_seconds = 10.0

    def __init__(self, api_key: str, sender_name: str, sender_email: str) -> None:
        self._api_key = api_key
        self._sender_name = sender_name
        self._sender_email = sender_email

    def send(self, *, to: str, subject: str, body: str) -> None:
        sender: Dict[str, str] = {"email": self._sender_email}
        if self._sender_name:
            sender["name"] = self._sender_name

        try:
            response = httpx.post(
                self.endpoint,
                headers={
                    # Brevo authenticates on its own header, not Bearer.
                    "api-key": self._api_key,
                    "content-type": "application/json",
                    "accept": "application/json",
                },
                json={
                    "sender": sender,
                    "to": [{"email": to}],
                    "subject": subject,
                    "textContent": body,
                },
                timeout=self.timeout_seconds,
            )
        except httpx.HTTPError as exc:
            # The address is useful for support; the body holds the token, so
            # it is never logged.
            logger.error("Brevo request failed for %r: %s", to, exc)
            return

        if response.status_code >= 400:
            logger.error(
                "Brevo refused the message for %r: HTTP %s %s",
                to,
                response.status_code,
                response.text[:500],
            )
            return

        logger.info("Sent %r to %s via Brevo", subject, to)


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
    if provider == "brevo":
        api_key = os.getenv("BREVO_API_KEY", "").strip()
        from_value = os.getenv("EMAIL_FROM", "").strip()
        missing = [
            name
            for name, value in (("BREVO_API_KEY", api_key), ("EMAIL_FROM", from_value))
            if not value
        ]
        if missing:
            logger.error(
                "EMAIL_PROVIDER=brevo but %s %s not set. Falling back to the logging "
                "sender; verification emails are NOT being delivered.",
                " and ".join(missing),
                "is" if len(missing) == 1 else "are",
            )
            return LoggingEmailSender()

        sender_name, sender_email = parse_sender(from_value)
        if not sender_email:
            logger.error(
                "EMAIL_FROM=%r has no email address in it. Expected "
                "'Name <someone@example.com>' or 'someone@example.com'. Falling back "
                "to the logging sender; verification emails are NOT being delivered.",
                from_value,
            )
            return LoggingEmailSender()

        return BrevoEmailSender(
            api_key=api_key, sender_name=sender_name, sender_email=sender_email
        )
    logger.error(
        "EMAIL_PROVIDER=%r is not implemented. Falling back to the logging sender; "
        "verification emails are NOT being delivered.",
        provider,
    )
    return LoggingEmailSender()


email_sender: EmailSender = get_email_sender()
