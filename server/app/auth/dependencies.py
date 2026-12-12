"""FastAPI dependencies for authenticated requests.

``require_user`` is the counterpart to ``require_admin`` in ``api/routes.py``:
drop it on any route that must only ever serve the caller their own data.
"""

from __future__ import annotations

from typing import Optional

from fastapi import Cookie, Depends, HTTPException, Request, Response, status

from app.config import (
    SESSION_ABSOLUTE_TTL_SECONDS,
    SESSION_COOKIE_NAME,
    SESSION_COOKIE_SAMESITE,
    SESSION_COOKIE_SECURE,
)
from app.auth.session_store import session_store
from app.auth.user_store import user_store
from app.models.schemas import User

UNAUTHENTICATED = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Sign in to continue.",
)

UNVERIFIED = HTTPException(
    status_code=status.HTTP_403_FORBIDDEN,
    detail="Confirm your email address to continue. Check your inbox for the link.",
)


def set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        max_age=SESSION_ABSOLUTE_TTL_SECONDS,
        httponly=True,
        secure=SESSION_COOKIE_SECURE,
        samesite=SESSION_COOKIE_SAMESITE,
        path="/",
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        httponly=True,
        secure=SESSION_COOKIE_SECURE,
        samesite=SESSION_COOKIE_SAMESITE,
        path="/",
    )


def session_token(request: Request) -> Optional[str]:
    return request.cookies.get(SESSION_COOKIE_NAME)


def optional_user(vs_session: Optional[str] = Cookie(default=None, alias=SESSION_COOKIE_NAME)) -> Optional[User]:
    """The signed-in user, or ``None``. Never raises -- for routes that adapt."""
    record = session_store.resolve(vs_session)
    if record is None:
        return None
    return user_store.get(record.user_id)


def require_user(user: Optional[User] = Depends(optional_user)) -> User:
    """The signed-in, email-verified user. 401 if anonymous, 403 if unverified."""
    if user is None:
        raise UNAUTHENTICATED
    if not user.email_verified:
        raise UNVERIFIED
    return user
