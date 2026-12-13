"""FastAPI dependencies for authenticated requests.

``require_user`` guards anything that must only ever serve the caller their own
data. ``require_admin`` builds on it: admin is a property of the signed-in
account, not a header anyone can present, so the two checks share one path and
an admin route is always also an authenticated route.
"""

from __future__ import annotations

from typing import Optional

from fastapi import Cookie, Depends, HTTPException, Request, Response, status

from app.config import (
    SESSION_ABSOLUTE_TTL_SECONDS,
    SESSION_COOKIE_NAME,
    SESSION_COOKIE_SAMESITE,
    SESSION_COOKIE_SECURE,
    is_owner_email,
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

# 403 and not 404: the caller is known, and hiding the route's existence from a
# signed-in founder buys nothing when the client is open source.
NOT_ADMIN = HTTPException(
    status_code=status.HTTP_403_FORBIDDEN,
    detail="This area is for VentureSim administrators.",
)

NOT_OWNER = HTTPException(
    status_code=status.HTTP_403_FORBIDDEN,
    detail="Only the VentureSim admin account can manage who holds admin.",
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


def require_admin(user: User = Depends(require_user)) -> User:
    """The signed-in, verified user, who must also be an admin.

    Anonymous callers get 401 from ``require_user`` and a signed-in founder
    gets 403 here, so "who are you" and "may you" stay separate answers.
    """
    if not user.is_admin:
        raise NOT_ADMIN
    return user


def require_owner(user: User = Depends(require_admin)) -> User:
    """The admin account itself, not merely an account holding admin.

    Editing the questionnaire and deciding who may edit it are different
    powers. An admin granted by someone else gets the first and not the
    second, so admin cannot spread sideways: every grant traces back to the
    one account the deployment owner controls.

    Ownership is read from configuration, so there is no request that can
    confer it -- nothing changes an account's address.
    """
    if not is_owner_email(user.email):
        raise NOT_OWNER
    return user
