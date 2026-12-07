"""Email + password authentication with server-side sessions.

Security choices:
- scrypt password hashing, never plaintext or reversible encryption.
- Opaque session tokens; only their SHA-256 digest is stored.
- HttpOnly, SameSite=Lax cookie (Secure in production), so JavaScript cannot
  read the token and cross-site form posts do not carry it.
- One generic error for "no such account" and "wrong password" so the API does
  not reveal which emails are registered.
- JSON-only request bodies: a cross-site HTML form cannot produce this content
  type, which blocks classic CSRF even without a separate CSRF token.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, field_validator
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    SESSION_COOKIE_NAME,
    clear_session_cookie,
    get_current_user,
    public_user,
    set_session_cookie,
    start_session,
)
from app.core.config import get_settings
from app.core.security import (
    DUMMY_PASSWORD_HASH,
    hash_password,
    hash_session_token,
    password_problem,
    verify_password,
)
from app.db.models import User, UserSession
from app.db.session import get_session

router = APIRouter(prefix="/auth", tags=["auth"])

_EMAIL_RE = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,255}\.[A-Za-z]{2,}$")

INVALID_CREDENTIALS = "Email ya password galat hai."


def _normalize_email(value: str) -> str:
    email = value.strip().lower()
    if not _EMAIL_RE.match(email):
        raise ValueError("Valid email address daalo.")
    return email


class SignupPayload(BaseModel):
    name: str | None = None
    email: str
    password: str

    @field_validator("email")
    @classmethod
    def _email(cls, value: str) -> str:
        return _normalize_email(value)

    @field_validator("name")
    @classmethod
    def _name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if len(cleaned) > 80:
            raise ValueError("Name 80 characters se lamba nahi ho sakta.")
        return cleaned or None

    @field_validator("password")
    @classmethod
    def _password(cls, value: str) -> str:
        problem = password_problem(value)
        if problem:
            raise ValueError(problem)
        return value


class LoginPayload(BaseModel):
    email: str
    password: str

    @field_validator("email")
    @classmethod
    def _email(cls, value: str) -> str:
        return _normalize_email(value)


@router.post("/signup", status_code=status.HTTP_201_CREATED)
async def signup(
    payload: SignupPayload,
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_session),
) -> dict:
    existing = (
        await session.execute(select(User).where(func.lower(User.email) == payload.email))
    ).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Is email se account pehle se bana hua hai.",
        )

    settings = get_settings()
    role = "admin" if payload.email in settings.admin_email_set else "user"
    now = datetime.now(timezone.utc)
    user = User(
        email=payload.email,
        name=payload.name,
        password_hash=hash_password(payload.password),
        role=role,
        is_active=True,
        last_login_at=now,
    )
    session.add(user)
    try:
        await session.flush()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Is email se account pehle se bana hua hai.",
        ) from None

    token = await start_session(session, user, request)
    await session.commit()
    await session.refresh(user)

    set_session_cookie(response, token)
    return {"user": public_user(user)}


@router.post("/login")
async def login(
    payload: LoginPayload,
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_session),
) -> dict:
    user = (
        await session.execute(select(User).where(func.lower(User.email) == payload.email))
    ).scalar_one_or_none()

    if user is None or not user.password_hash:
        # Same work as a real check, so unknown emails are not detectable.
        verify_password(payload.password, DUMMY_PASSWORD_HASH)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail=INVALID_CREDENTIALS
        )

    if not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail=INVALID_CREDENTIALS
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Ye account admin ne disable kar diya hai.",
        )

    now = datetime.now(timezone.utc)
    user.last_login_at = now
    token = await start_session(session, user, request)
    await session.commit()
    await session.refresh(user)

    set_session_cookie(response, token)
    return {"user": public_user(user)}


@router.post("/logout")
async def logout(
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_session),
) -> dict:
    token = request.cookies.get(SESSION_COOKIE_NAME)
    if token:
        row = (
            await session.execute(
                select(UserSession).where(
                    UserSession.token_hash == hash_session_token(token)
                )
            )
        ).scalar_one_or_none()
        if row is not None and row.revoked_at is None:
            row.revoked_at = datetime.now(timezone.utc)
            await session.commit()

    clear_session_cookie(response)
    return {"detail": "Logged out."}


@router.get("/me")
async def me(user: User = Depends(get_current_user)) -> dict:
    return {"user": public_user(user)}
