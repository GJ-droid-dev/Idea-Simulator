"""Signup, email verification, login, logout.

Account-enumeration stance, stated once:

* **Signup** always answers with the same 202 and the same wording, whether the
  address was free or already registered. A second signup for an existing
  address sends that address a notice instead of creating anything.
* **Resend verification** likewise always answers the same way.
* **Login** answers one generic "email or password is incorrect" for an unknown
  address, a wrong password, or a disabled account, and spends a bcrypt round
  either way so the timing matches.
* **Unverified login** is the one case that *does* say what is wrong -- the
  caller has already proved they know the password, so telling them to check
  their inbox leaks nothing to anyone who does not.
"""

from __future__ import annotations

import logging
from typing import Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from app.auth.dependencies import (
    clear_session_cookie,
    optional_user,
    require_user,
    session_token,
    set_session_cookie,
)
from app.auth.email_sender import email_sender, send_verification_email
from app.auth.passwords import (
    PasswordPolicyError,
    hash_password,
    policy_hints,
    validate_password,
    verify_password,
)
from app.auth.rate_limit import login_limiter, resend_limiter, signup_limiter
from app.auth.session_store import session_store
from app.auth.user_store import (
    EmailAlreadyRegistered,
    InvalidEmail,
    normalise_email,
    user_store,
)
from app.auth.verification_store import verification_store
from app.config import AUTO_VERIFY_SIGNUPS, is_owner_email
from app.models.schemas import (
    ChangePasswordRequest,
    LoginRequest,
    ResendVerificationRequest,
    SignupRequest,
    User,
    UserPublic,
    VerifyEmailRequest,
)

logger = logging.getLogger("venturesim.auth")

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])

# Deliberately identical for "created" and "already exists".
SIGNUP_READY = "Your account is ready. You can sign in now."

SIGNUP_ACCEPTED = (
    "Check your email. If that address can be registered, a confirmation link is on its way."
)

GENERIC_LOGIN_FAILURE = "That email and password combination is not recognised."

TOO_MANY_ATTEMPTS = "Too many attempts. Please wait a few minutes and try again."


def _public(user: User) -> UserPublic:
    return UserPublic(
        id=user.id,
        email=user.email,
        email_verified=user.email_verified,
        is_admin=user.is_admin,
        is_owner=is_owner_email(user.email),
        created_at=user.created_at,
    )


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def _rate_key(request: Request, email: str) -> str:
    return f"{_client_ip(request)}|{normalise_email(email)}"


@router.get("/policy")
def password_policy() -> Dict[str, object]:
    """So the signup form states exactly what the server enforces."""
    return {"hints": policy_hints()}


@router.post("/signup", status_code=status.HTTP_202_ACCEPTED)
def signup(payload: SignupRequest, request: Request) -> Dict[str, object]:
    email = normalise_email(payload.email)

    if not signup_limiter.check(_rate_key(request, email)):
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=TOO_MANY_ATTEMPTS)

    # Policy is checked before the address is looked up, so a weak password is
    # rejected identically whether or not the address exists.
    try:
        validate_password(payload.password, email=email)
    except PasswordPolicyError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    try:
        user = user_store.create(email=email, password_hash=hash_password(payload.password))
    except InvalidEmail as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except EmailAlreadyRegistered:
        existing = user_store.get_by_email(email)
        if existing and not existing.email_verified:
            # Never verified: almost always the same person trying again. Send a
            # fresh link, which also invalidates the old one.
            token = verification_store.issue(existing.id, existing.email)
            send_verification_email(email_sender, to=existing.email, token=token)
        elif existing:
            email_sender.send(
                to=existing.email,
                subject="Someone tried to sign up with your VentureSim email",
                body=(
                    "Someone just tried to create a VentureSim account with this address, "
                    "which already has one.\n\n"
                    "If that was you, sign in instead. If it was not, you can ignore this "
                    "email -- no account was created or changed."
                ),
            )
        logger.info("Signup attempt for an address that is already registered.")
        # Deliberately the same answer as a real signup, so this does not become
        # a way to ask which addresses are registered.
        return {
            "message": SIGNUP_READY if AUTO_VERIFY_SIGNUPS else SIGNUP_ACCEPTED,
            "auto_verified": AUTO_VERIFY_SIGNUPS,
        }

    if AUTO_VERIFY_SIGNUPS:
        # No provider, no link, no confirmation: the account is usable now.
        user_store.mark_verified(user.id)
        logger.warning(
            "Account %s created already confirmed (AUTO_VERIFY_SIGNUPS). The address "
            "was not proved.",
            user.id,
        )
        return {"message": SIGNUP_READY, "auto_verified": True}

    token = verification_store.issue(user.id, user.email)
    send_verification_email(email_sender, to=user.email, token=token)
    return {"message": SIGNUP_ACCEPTED, "auto_verified": False}


@router.post("/resend-verification", status_code=status.HTTP_202_ACCEPTED)
def resend_verification(payload: ResendVerificationRequest, request: Request) -> Dict[str, str]:
    email = normalise_email(payload.email)

    if not resend_limiter.check(_rate_key(request, email)):
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=TOO_MANY_ATTEMPTS)

    user = user_store.get_by_email(email)
    if user and not user.email_verified:
        token = verification_store.issue(user.id, user.email)
        send_verification_email(email_sender, to=user.email, token=token)
    return {"message": SIGNUP_ACCEPTED}


@router.post("/verify")
def verify_email(payload: VerifyEmailRequest, response: Response) -> UserPublic:
    """Spend a verification token and sign the user in.

    Signing them in here is safe: the token is single-use, expires in 24 hours,
    and only ever reached the address being confirmed.
    """
    record = verification_store.consume(payload.token)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="That confirmation link has expired or has already been used. "
            "Request a new one from the sign-in screen.",
        )

    user = user_store.mark_verified(record.user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="That confirmation link is no longer valid.",
        )

    set_session_cookie(response, session_store.create(user.id))
    return _public(user)


@router.post("/login")
def login(payload: LoginRequest, request: Request, response: Response) -> UserPublic:
    email = normalise_email(payload.email)

    if not login_limiter.check(_rate_key(request, email)):
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=TOO_MANY_ATTEMPTS)

    user = user_store.get_by_email(email)
    # verify_password(..., None) still costs a bcrypt round, so an unknown
    # address takes the same time as a known one.
    if not verify_password(payload.password, user.password_hash if user else None) or user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=GENERIC_LOGIN_FAILURE)

    if not user.email_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Confirm your email address first. We sent you a link when you signed up -- "
            "you can request a new one below.",
        )

    login_limiter.reset(_rate_key(request, email))
    set_session_cookie(response, session_store.create(user.id))
    return _public(user)


@router.post("/logout")
def logout(request: Request, response: Response) -> Dict[str, bool]:
    """Idempotent: clears the cookie and revokes the session if there was one."""
    session_store.revoke(session_token(request))
    clear_session_cookie(response)
    return {"signed_out": True}


@router.get("/me")
def me(user: Optional[User] = Depends(optional_user)) -> Dict[str, object]:
    """Who am I? Answers 200 for everyone so the SPA can boot without a 401.

    ``user`` is ``None`` when signed out, and present but ``email_verified:
    false`` for an account that has not confirmed its address yet.
    """
    return {"user": _public(user).model_dump() if user else None}


@router.post("/password")
def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    response: Response,
    user: User = Depends(require_user),
) -> Dict[str, int]:
    """Change the signed-in user's password, and sign every other device out.

    Signing the others out is the point of the endpoint as much as the new
    password is: if the old one leaked, rotating it while someone else's
    session stays live would not have fixed anything. The caller's own session
    is replaced rather than dropped, so changing a password does not log you
    out of the tab you did it in.

    Rate-limited on the same bucket as login, because the current-password
    check is an oracle for guessing it.
    """
    if not login_limiter.check(_rate_key(request, user.email)):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=TOO_MANY_ATTEMPTS
        )

    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail=GENERIC_LOGIN_FAILURE
        )

    if verify_password(payload.new_password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="That is already your password. Choose a different one.",
        )

    try:
        validate_password(payload.new_password, user.email)
    except PasswordPolicyError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc

    user_store.set_password_hash(user.id, hash_password(payload.new_password))
    login_limiter.reset(_rate_key(request, user.email))

    # Every session dies, including this one, and this device gets a fresh one.
    revoked = session_store.revoke_all_for_user(user.id)
    set_session_cookie(response, session_store.create(user.id))
    logger.info("Password changed for %s", user.id)
    return {"other_sessions_signed_out": max(0, revoked - 1)}


@router.post("/sessions/revoke-all")
def revoke_all_sessions(response: Response, user: User = Depends(require_user)) -> Dict[str, int]:
    """Sign out of every device -- the thing a JWT could not have offered."""
    revoked = session_store.revoke_all_for_user(user.id)
    clear_session_cookie(response)
    return {"revoked": revoked}
