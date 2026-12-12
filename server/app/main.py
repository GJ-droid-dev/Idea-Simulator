"""FastAPI application entry point for VentureSim.

Importing ``app.config`` is what enforces the admin-key check: a weak or default
``VENTURESIM_ADMIN_KEY`` raises ``ConfigurationError`` here, before the server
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
    yield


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
    allow_headers=["Content-Type", "X-Admin-Key"],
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
