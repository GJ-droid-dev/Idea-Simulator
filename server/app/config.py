"""Central runtime configuration and boot-time safety checks for VentureSim.

Everything here is read from the environment so that nothing secret ever lives in
the repository. Two rules are enforced hard, at import time:

* session cookies are marked ``Secure`` whenever we are running in production, and
* the list of admin addresses is normalised once, here, so every later
  comparison is against the same casefolded form.
"""

from __future__ import annotations

import logging
import os
import unicodedata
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


# --- Admin ---------------------------------------------------------------


class ConfigurationError(RuntimeError):
    """Raised when the process is configured in a way that is not safe to serve."""


def parse_admin_emails(raw: Optional[str]) -> frozenset:
    """Normalise a comma-separated list of admin addresses.

    Admin used to be a shared passkey: anyone holding it was an admin, nobody
    was an admin in particular, and the key leaked between accounts in a tab.
    It is a flag on the account now, checked against the session. This list
    only answers the bootstrap question -- who is an admin before any admin
    exists to appoint one -- and it is reconciled on every boot, so adding an
    address here promotes that account on the next restart.
    """
    if not raw:
        return frozenset()
    parts = (p.strip() for p in raw.split(","))
    return frozenset(
        unicodedata.normalize("NFKC", p).casefold() for p in parts if p
    )


# A role account, not a person's mailbox. Admin should not be tied to whoever
# happened to set the app up, and this address needs to receive no mail: it is
# seeded below and signs in with a password like any other account.
DEFAULT_ADMIN_EMAIL = "admin@venturesim.app"

ADMIN_EMAILS = parse_admin_emails(os.getenv("VENTURESIM_ADMIN_EMAILS")) or frozenset(
    {DEFAULT_ADMIN_EMAIL}
)

def is_owner_email(email: Optional[str]) -> bool:
    """Whether this address owns admin, as opposed to merely holding it.

    Ownership is *derived from configuration*, never stored and never granted
    through the API. That is the whole point: a granted admin can edit the
    questionnaire, but cannot hand admin to anyone else, and there is no
    request they can make that would change this answer -- no endpoint changes
    an account's address.
    """
    if not email:
        return False
    return unicodedata.normalize("NFKC", email).casefold() in ADMIN_EMAILS


# The password the admin account is *created* with, read once at first boot and
# never used to authorise a request. This is the old ``VENTURESIM_ADMIN_KEY``:
# the deployment already holds a strong random value under that name, so the
# passkey stops being a floating secret anyone could present and becomes the
# password of one account that can be named, audited and revoked.
#
# Seeding matters for more than convenience. Email confirmation is currently
# off, so if the admin address had no account, the first stranger to sign up
# under it would be an admin. Creating it at boot closes that door.
ADMIN_BOOTSTRAP_PASSWORD = (
    os.getenv("VENTURESIM_ADMIN_KEY") or os.getenv("ADMIN_KEY") or ""
).strip()

if IS_PRODUCTION and not ADMIN_BOOTSTRAP_PASSWORD:
    logger.warning(
        "No admin bootstrap password is set, so the admin account cannot be "
        "created. Set VENTURESIM_ADMIN_KEY, or promote an existing account."
    )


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
