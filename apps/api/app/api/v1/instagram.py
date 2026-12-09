"""Instagram account connection.

The account is connected with a Meta-issued access token (the system-user token
from the Unified Login setup). We resolve which professional account the token
controls, encrypt the token, and store the account for the signed-in owner.

Nothing here invents a connection: if Meta does not confirm the account, the
request fails and the dashboard still shows "not connected".
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.crypto import get_cipher
from app.db.models import IgAccount, PermissionState, User
from app.db.session import get_session
from app.integrations import graph
from app.integrations.graph import GraphError

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/instagram", tags=["instagram"])

# Scopes this product needs. Meta's naming differs between the classic Instagram
# API and the Facebook-Login variant, so both spellings are accepted.
REQUIRED_SCOPES = [
    "instagram_basic",
    "instagram_manage_comments",
    "instagram_manage_messages",
]
_SCOPE_ALIASES = {
    "instagram_business_basic": "instagram_basic",
    "instagram_business_manage_comments": "instagram_manage_comments",
    "instagram_business_manage_messages": "instagram_manage_messages",
}


class ConnectPayload(BaseModel):
    # Optional: the deployment can hold the token in META_ACCESS_TOKEN instead.
    access_token: str | None = None
    ig_user_id: str | None = None


def _serialize(account: IgAccount, permissions: list[PermissionState]) -> dict:
    return {
        "id": account.id,
        "ig_user_id": account.ig_user_id,
        "username": account.username,
        "account_type": account.account_type,
        "status": account.status,
        "connected_at": account.connected_at.isoformat(),
        "token_expires_at": (
            account.token_expires_at.isoformat() if account.token_expires_at else None
        ),
        "scopes": account.scopes,
        "permissions": [
            {"scope": row.scope, "state": row.state, "checked_at": row.checked_at.isoformat()}
            for row in permissions
        ],
    }


def _permission_states(granted: list[str]) -> list[tuple[str, str]]:
    granted_set = {_SCOPE_ALIASES.get(scope, scope) for scope in granted}
    rows: list[tuple[str, str]] = []
    for scope in REQUIRED_SCOPES:
        # Empty scope list means "Meta did not tell us", so stay honest.
        state = "granted" if scope in granted_set else "pending"
        rows.append((scope, state))
    return rows


@router.get("/account")
async def get_account(
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
) -> dict:
    account = (
        await session.execute(
            select(IgAccount).where(
                IgAccount.user_id == user.id, IgAccount.status == "active"
            )
        )
    ).scalars().first()
    if account is None:
        return {"connected": False, "account": None}

    permissions = (
        await session.execute(
            select(PermissionState).where(PermissionState.ig_account_id == account.id)
        )
    ).scalars().all()
    return {"connected": True, "account": _serialize(account, list(permissions))}


@router.post("/connect")
async def connect_account(
    payload: ConnectPayload | None = None,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
) -> dict:
    settings = get_settings()
    token = (payload.access_token if payload else None) or settings.meta_access_token
    if not token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Koi Meta access token nahi mila. Meta dashboard me token banao, "
                "ya Render me META_ACCESS_TOKEN set karo."
            ),
        )

    try:
        found = await graph.resolve_account(token, payload.ig_user_id if payload else None)
    except GraphError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=exc.message) from exc

    existing = (
        await session.execute(
            select(IgAccount).where(IgAccount.ig_user_id == found["ig_user_id"])
        )
    ).scalar_one_or_none()
    if existing is not None and existing.user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ye Instagram account pehle se kisi doosre user se juda hai.",
        )

    scopes: list[str] = []
    try:
        scopes = await graph.token_scopes(token)
    except GraphError as exc:  # never block a real connection on this
        logger.info("instagram: scope lookup failed: %s", exc.message)

    cipher = get_cipher(settings)
    now = datetime.now(timezone.utc)

    account = existing
    if account is None:
        account = IgAccount(
            user_id=user.id,
            ig_user_id=found["ig_user_id"],
            username=found["username"],
            account_type=found["account_type"],
            access_token_enc=cipher.encrypt(token),
            token_expires_at=None,  # system-user tokens do not expire
            scopes=scopes,
            status="active",
            connected_at=now,
        )
        session.add(account)
    else:
        account.username = found["username"]
        account.account_type = found["account_type"]
        account.access_token_enc = cipher.encrypt(token)
        account.scopes = scopes
        account.status = "active"
        account.connected_at = now

    try:
        await session.flush()
    except Exception as exc:  # pragma: no cover - surfaced as a 409
        await session.rollback()
        logger.warning("instagram: could not save account: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Account save nahi ho paya. Dobara try karo.",
        ) from exc

    # Replace the permission rows so they always describe the current token.
    for row in (
        await session.execute(
            select(PermissionState).where(PermissionState.ig_account_id == account.id)
        )
    ).scalars():
        await session.delete(row)

    for scope, state in _permission_states(scopes):
        session.add(
            PermissionState(ig_account_id=account.id, scope=scope, state=state, checked_at=now)
        )

    await session.commit()
    await session.refresh(account)

    permissions = (
        await session.execute(
            select(PermissionState).where(PermissionState.ig_account_id == account.id)
        )
    ).scalars().all()
    return {"connected": True, "account": _serialize(account, list(permissions))}


@router.post("/disconnect")
async def disconnect_account(
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
) -> dict:
    account = (
        await session.execute(
            select(IgAccount).where(
                IgAccount.user_id == user.id, IgAccount.status == "active"
            )
        )
    ).scalars().first()
    if account is None:
        return {"connected": False}

    await session.delete(account)
    await session.commit()
    return {"connected": False}
