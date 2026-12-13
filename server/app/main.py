"""FastAPI application entry point for VentureSim.

Importing ``app.config`` is what enforces the admin-key check: a weak or default
a misconfiguration raises ``ConfigurationError`` here, before the server
binds a port, rather than being quietly accepted.
"""

from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app import config
from app.api.auth_routes import router as auth_router
from app.api.routes import router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("venturesim")


@asynccontextmanager
async def lifespan(_: FastAPI):
    logger.info(
        "VentureSim starting: environment=%s data_dir=%s allowed_origins=%s",
        config.ENVIRONMENT,
        config.DATA_DIR,
        config.ALLOWED_ORIGINS,
    )
    if not os.getenv("EMAIL_PROVIDER", "").strip():
        message = (
            "No EMAIL_PROVIDER configured: email verification links are written to this "
            "log instead of being delivered."
        )
        if config.IS_PRODUCTION:
            logger.error(message)
        else:
            logger.warning(message)
    if config.AUTO_VERIFY_SIGNUPS:
        logger.error(
            "AUTO_VERIFY_SIGNUPS is on: new accounts are active immediately and "
            "email addresses are NOT confirmed. Turn this off once an email "
            "provider is configured."
        )
    _seed_admin_account()
    yield


def _seed_admin_account() -> None:
    """Make sure the admin account exists, once, at boot.

    Admin has to start somewhere: nobody can appoint the first admin because
    no admin exists to do it. Rather than trusting whoever signs up first
    under a privileged-looking address, the deployment creates the account
    itself from a secret only its owner can set.
    """
    from app.auth.passwords import hash_password
    from app.auth.user_store import user_store

    if not config.ADMIN_BOOTSTRAP_PASSWORD:
        return

    for email in sorted(config.ADMIN_EMAILS):
        try:
            created = user_store.ensure_admin_account(
                email, hash_password(config.ADMIN_BOOTSTRAP_PASSWORD)
            )
        except Exception:
            logger.exception("Could not seed the admin account %s", email)
            continue
        if created is not None:
            logger.warning(
                "Created the admin account %s from the bootstrap secret. Sign in "
                "and change its password, then remove VENTURESIM_ADMIN_KEY.",
                email,
            )


app = FastAPI(
    title="VentureSim API",
    description="Hybrid Neuro-Symbolic Business Digital Twin & E-Commerce Feasibility Engine",
    version="5.0.0",
    lifespan=lifespan,
)

# Session cookies travel with credentials, and a wildcard origin is both rejected
# by browsers in that mode and wrong on its face. The SPA is served from this same
# origin in production; only the local dev servers need naming.
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type"],
)

app.include_router(auth_router)
app.include_router(router)

STATIC_DIR = Path(__file__).resolve().parents[1] / "static"
if STATIC_DIR.exists():
    assets_dir = STATIC_DIR / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/", include_in_schema=False)
    def serve_frontend():
        return FileResponse(str(STATIC_DIR / "index.html"))
else:
    @app.get("/", include_in_schema=False)
    def root_info():
        return {"service": "venturesim-api", "status": "running", "docs": "/docs", "health": "/api/v1/health"}
