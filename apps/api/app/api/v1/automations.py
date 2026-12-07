"""Automation settings, per user.

Each of the six automation types has a catalog entry (presentation copy) and one
row per user in `automations` holding its enabled flag and mode. Until that
user's Instagram account is connected the rows are workspace defaults
(`ig_account_id IS NULL`); they are applied to the account when it links.

Every query filters on `Automation.user_id`, so one user can never read or
change another user's automation settings.
"""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.models import Automation, User
from app.db.session import get_session

router = APIRouter()

AutomationType = Literal[
    "SAFETY",
    "PRODUCT_LINK",
    "FOLLOW_UNLOCK",
    "DM_ANYTHING",
    "COMMENT_REPLY_ONLY",
    "AI_BOOKING",
]

CATALOG: list[dict] = [
    {
        "type": "SAFETY",
        "label": "Safety Mode",
        "tag": "Protection",
        "icon": "shield",
        "description": "Spam aur abusive comments ko filter karta hai, taaki koi galat reply na jaaye.",
    },
    {
        "type": "PRODUCT_LINK",
        "label": "AutoDM Product Links",
        "tag": "Earn commission",
        "icon": "link",
        "description": "Keyword pe DM mein product link bhejta hai — affiliate commission ke liye.",
    },
    {
        "type": "FOLLOW_UNLOCK",
        "label": "Follow Unlock",
        "tag": "Grow followers",
        "icon": "users",
        "description": "Follow karne wale users ko exclusive content ya link unlock karta hai.",
    },
    {
        "type": "DM_ANYTHING",
        "label": "DM Anything",
        "tag": "Links & PDFs",
        "icon": "send",
        "description": "Links, PDFs ya saved messages DM mein bhejta hai, keyword pe trigger.",
    },
    {
        "type": "COMMENT_REPLY_ONLY",
        "label": "Comment Reply Only",
        "tag": "Public only",
        "icon": "message",
        "description": "Sirf public comment reply karta hai — koi DM nahi bhejta.",
    },
    {
        "type": "AI_BOOKING",
        "label": "AI Booking Assistant",
        "tag": "Bookings",
        "icon": "calendar",
        "description": "Booking enquiry samajh kar date, location aur event type poochta hai.",
    },
]

CATALOG_BY_TYPE = {entry["type"]: entry for entry in CATALOG}


class AutomationUpdate(BaseModel):
    enabled: bool | None = None
    mode: Literal["approval", "automatic"] | None = None


def _serialize(automation: Automation | None, entry: dict) -> dict:
    return {
        **entry,
        "enabled": bool(automation.enabled) if automation else False,
        "mode": automation.mode if automation else "approval",
        "config": (automation.config or {}) if automation else {},
        "updated_at": automation.created_at.isoformat() if automation else None,
    }


def _default_row_statement(user_id: str, automation_type: str):
    return select(Automation).where(
        Automation.user_id == user_id,
        Automation.ig_account_id.is_(None),
        Automation.type == automation_type,
    )


async def _load_default_row(
    session: AsyncSession, user_id: str, automation_type: str
) -> Automation | None:
    rows = (await session.execute(_default_row_statement(user_id, automation_type))).scalars()
    # `.first()` rather than `scalar_one_or_none()`: a partial unique index keeps
    # this to one row, but a legacy duplicate must never return a 500.
    return rows.first()


async def _load_defaults(session: AsyncSession, user_id: str) -> dict[str, Automation]:
    rows = (
        await session.execute(
            select(Automation).where(
                Automation.user_id == user_id,
                Automation.ig_account_id.is_(None),
            )
        )
    ).scalars()
    return {row.type: row for row in rows}


@router.get("/automations", tags=["automations"])
async def list_automations(
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
) -> dict:
    existing = await _load_defaults(session, user.id)
    return {
        "items": [_serialize(existing.get(entry["type"]), entry) for entry in CATALOG],
        "enabled_count": sum(
            1 for entry in CATALOG if entry["type"] in existing and existing[entry["type"]].enabled
        ),
        "total_count": len(CATALOG),
    }


@router.patch("/automations/{automation_type}", tags=["automations"])
async def update_automation(
    automation_type: AutomationType,
    payload: AutomationUpdate,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
) -> dict:
    if payload.enabled is None and payload.mode is None:
        raise HTTPException(status_code=422, detail="nothing to update")

    entry = CATALOG_BY_TYPE[automation_type]
    automation = await _load_default_row(session, user.id, automation_type)

    if automation is None:
        automation = Automation(
            user_id=user.id,
            ig_account_id=None,
            type=automation_type,
            enabled=False,
            mode="approval",
            config={},
        )
        session.add(automation)
        try:
            await session.flush()
        except IntegrityError:
            # A parallel request created the row first: use that one.
            await session.rollback()
            automation = await _load_default_row(session, user.id, automation_type)
            if automation is None:
                raise HTTPException(
                    status_code=409, detail="Automation could not be saved. Try again."
                ) from None

    if payload.enabled is not None:
        automation.enabled = payload.enabled
    if payload.mode is not None:
        automation.mode = payload.mode

    await session.commit()
    await session.refresh(automation)
    return _serialize(automation, entry)
