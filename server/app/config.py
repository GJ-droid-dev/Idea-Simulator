"""Central runtime configuration and boot-time safety checks for VentureSim.

Everything here is read from the environment so that nothing secret ever lives in
the repository. Two rules are enforced hard, at import time:

* the admin key must be strong (see ``validate_admin_key``) -- the app refuses to
  boot rather than quietly accepting the old weak default, and
* session cookies are marked ``Secure`` whenever we are running in production.
"""

from __future__ import annotations

import logging
import os
import secrets
from pathlib import Path
from typing import List, Optional

logger = logging.getLogger("venturesim.config")

# --- Environment ---------------------------------------------------------

ENVIRONMENT = os.getenv("ENVIRONMENT", "development").strip().lower()
IS_PRODUCTION = ENVIRONMENT in {"production", "prod"}


# --- Data directory ------------------------------------------------------
# Default keeps the historical location (server/app/data) so existing installs
# are untouched. Deployments that mount a volume should point VENTURESIM_DATA_DIR
# at it -- fly.toml mounts /app/data, which is NOT where the default lands.

_DEFAULT_DATA_DIR = Path(__file__).resolve().parent / "data"
DATA_DIR = Path(os.getenv("VENTURESIM_DATA_DIR", str(_DEFAULT_DATA_DIR))).resolve()


def data_file(name: str) -> Path:
    """Absolute path of a JSON store file inside the configured data directory."""
    return DATA_DIR / name


# --- Admin key -----------------------------------------------------------

# Values that have been published, committed, or shipped as defaults at some
# point. Treat every one of them as compromised forever.
KNOWN_COMPROMISED_ADMIN_KEYS = {
    "venturesim-admin",
    "venturesim_admin",
    "venturesim",
    "admin",
    "administrator",
    "admin123",
    "password",
    "changeme",
    "change-me",
    "secret",
    "letmein",
    "test",
    "dev",
    "venturesim-admin-key",
}

MIN_ADMIN_KEY_LENGTH = 24
MIN_ADMIN_KEY_DISTINCT_CHARS = 10


class ConfigurationError(RuntimeError):
    """Raised when the process is configured in a way that is not safe to serve."""


def validate_admin_key(candidate: Optional[str]) -> str:
    """Return ``candidate`` if it is a credible admin key, else raise.

    Pure function so the boot check is testable without touching the environment.
    """
    if candidate is None or not candidate.strip():
        raise ConfigurationError(
            "VENTURESIM_ADMIN_KEY is not set. Generate one with "
            "`python -c \"import secrets; print(secrets.token_urlsafe(32))\"` and set it as a "
            "deployment secret. The app will not serve the admin question editor without it."
        )

    key = candidate.strip()

    if key.lower() in KNOWN_COMPROMISED_ADMIN_KEYS:
        raise ConfigurationError(
            "VENTURESIM_ADMIN_KEY is a known default/compromised value. "
            "Set a fresh random value as a deployment secret."
        )

    if len(key) < MIN_ADMIN_KEY_LENGTH:
        raise ConfigurationError(
            f"VENTURESIM_ADMIN_KEY must be at least {MIN_ADMIN_KEY_LENGTH} characters "
            f"(got {len(key)}). Use a random value, not a phrase."
        )

    if len(set(key)) < MIN_ADMIN_KEY_DISTINCT_CHARS:
        raise ConfigurationError(
            "VENTURESIM_ADMIN_KEY has too little variety to be random "
            f"(fewer than {MIN_ADMIN_KEY_DISTINCT_CHARS} distinct characters). "
            "Generate a random value instead."
        )

    return key


def _resolve_admin_key() -> str:
    """Read, validate and return the admin key, or fail the boot.

    ``VENTURESIM_ADMIN_KEY`` is the supported name; ``ADMIN_KEY`` is still read for
    one release so an existing deployment does not break the moment this lands.

    Outside production a missing key is replaced by a random per-process value
    (logged once) so local development keeps working. A key that is *present but
    weak* is rejected in every environment -- that is the whole point of the check.
    """
    raw = os.getenv("VENTURESIM_ADMIN_KEY") or os.getenv("ADMIN_KEY")

    if (raw is None or not raw.strip()) and not IS_PRODUCTION:
        ephemeral = secrets.token_urlsafe(32)
        logger.warning(
            "VENTURESIM_ADMIN_KEY is unset; generated a random key for this process only. "
            "Admin editor passkey for this run: %s",
            ephemeral,
        )
        return ephemeral

    return validate_admin_key(raw)


ADMIN_KEY = _resolve_admin_key()


# --- Session cookie ------------------------------------------------------

SESSION_COOKIE_NAME = "vs_session"
# 14 days of absolute life, 7 days of idle life. Long enough that a founder
# mid-questionnaire is not logged out, short enough that a stolen cookie expires.
SESSION_ABSOLUTE_TTL_SECONDS = 14 * 24 * 3600
SESSION_IDLE_TTL_SECONDS = 7 * 24 * 3600
SESSION_COOKIE_SECURE = IS_PRODUCTION
SESSION_COOKIE_SAMESITE = "lax"

# Verification links are short-lived and single-use.
EMAIL_VERIFICATION_TTL_SECONDS = 24 * 3600

# Where the verification link should point. In production this must be the public
# origin; locally it defaults to the Vite dev server.
# --- Signup confirmation -------------------------------------------------
# A stopgap for running without a working email provider: new accounts are
# usable the moment they are created, with the password the person chose.
#
# This turns email confirmation OFF. Nothing then proves a person controls the
# address they signed up with, so anyone can register under someone else's.
# That is the trade for being able to take signups at all while no provider is
# configured. It is a deliberate flag and not inferred from EMAIL_PROVIDER
# being unset, because a provider that is merely misconfigured must not
# silently switch confirmation off.
AUTO_VERIFY_SIGNUPS = os.getenv("AUTO_VERIFY_SIGNUPS", "").strip().lower() in {
    "1",
    "true",
    "yes",
    "on",
}


PUBLIC_APP_URL = os.getenv(
    "PUBLIC_APP_URL",
    "https://venturesim-api.fly.dev" if IS_PRODUCTION else "http://localhost:5173",
).rstrip("/")


# --- CORS ----------------------------------------------------------------
# The old config was allow_origins=["*"] together with allow_credentials=True,
# which browsers reject outright once cookies are involved -- and which would
# hand session cookies to any origin if they did not. The SPA is served from the
# same origin as the API in production, so the only origins that need naming are
# the local dev servers.

_DEFAULT_DEV_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]


def _resolve_allowed_origins() -> List[str]:
    raw = os.getenv("ALLOWED_ORIGINS", "").strip()
    if raw:
        return [o.strip().rstrip("/") for o in raw.split(",") if o.strip()]
    if IS_PRODUCTION:
        return [PUBLIC_APP_URL]
    return list(_DEFAULT_DEV_ORIGINS)


ALLOWED_ORIGINS = _resolve_allowed_origins()
