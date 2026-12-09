"""Authentication dependencies: session cookie, current user, admin guard."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import get_settings
from app.core.security import hash_session_token, new_session_token
from app.db.models import User, UserSession
from app.db.session import get_session

SESSION_COOKIE_NAME = "djmanny_session"

# last_seen_at is refreshed at most this often, to avoid a write per request.
_LAST_SEEN_REFRESH = timedelta(minutes=5)


def _aware(value: datetime) -> datetime:
    """SQLite returns naive datetimes; treat everything as UTC."""
    return value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)


def _client_ip(request: Request) -> str | None:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()[:64] or None
    return request.client.host[:64] if request.client else None


def set_session_cookie(response: Response, token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        max_age=settings.session_ttl_hours * 3600,
        httponly=True,
        samesite="lax",
        secure=settings.session_cookie_secure,
        path="/",
    )


def clear_session_cookie(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        path="/",
        httponly=True,
        samesite="lax",
        secure=settings.session_cookie_secure,
    )


async def start_session(
    session: AsyncSession, user: User, request: Request
) -> str:
    """Create a session row and return the raw token for the cookie."""
    settings = get_settings()
    now = datetime.now(timezone.utc)

    # Opportunistic cleanup of this user's expired sessions.
    existing = (
        await session.execute(
            select(UserSession).where(UserSession.user_id == user.id)
        )
    ).scalars()
    for row in existing:
        if row.revoked_at is None and _aware(row.expires_at) <= now:
            row.revoked_at = now

    token = new_session_token()
    session.add(
        UserSession(
            user_id=user.id,
            token_hash=hash_session_token(token),
            expires_at=now + timedelta(hours=settings.session_ttl_hours),
            last_seen_at=now,
            ip=_client_ip(request),
            user_agent=(request.headers.get("user-agent") or "")[:255] or None,
        )
    )
    return token


def _unauthorized() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Login required.",
        headers={"WWW-Authenticate": "Session"},
    )


async def get_current_user(
    request: Request, session: AsyncSession = Depends(get_session)
) -> User:
    token = request.cookies.get(SESSION_COOKIE_NAME)
    if not token:
        raise _unauthorized()

    session_row = (
        await session.execute(
            select(UserSession)
            .options(selectinload(UserSession.user))
            .where(UserSession.token_hash == hash_session_token(token))
        )
    ).scalar_one_or_none()

    if session_row is None or session_row.revoked_at is not None:
        raise _unauthorized()

    now = datetime.now(timezone.utc)
    if _aware(session_row.expires_at) <= now:
        session_row.revoked_at = now
        await session.commit()
        raise _unauthorized()

    user = session_row.user
    if user is None or not user.is_active:
        raise _unauthorized()

    if _aware(session_row.last_seen_at) + _LAST_SEEN_REFRESH < now:
        session_row.last_seen_at = now
        await session.commit()

    request.state.user_id = user.id
    request.state.session_id = session_row.id
    return user


async def get_optional_user(
    request: Request, session: AsyncSession = Depends(get_session)
) -> User | None:
    """The signed-in user, or None. For endpoints that are public but richer
    when a session is present (the status card on the dashboard)."""
    try:
        return await get_current_user(request, session)
    except HTTPException:
        return None


async def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin role required.",
        )
    return user


def public_user(user: User) -> dict:
    """Fields safe to return to a browser. Never includes the password hash."""
    return {
        "id": user.id,
        "email": user.email,
        "name": user.name,
        "role": user.role,
        "is_active": user.is_active,
        "created_at": user.created_at.isoformat() if user.created_at else None,
        "last_login_at": user.last_login_at.isoformat() if user.last_login_at else None,
    }
