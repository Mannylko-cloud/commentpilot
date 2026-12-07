"""Dashboard overview, scoped to the signed-in user.

Every number is a real COUNT over rows that belong to this user's Instagram
accounts. With nothing connected the counts are zero — the dashboard shows
zeros rather than invented activity, and never another tenant's numbers.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.models import Action, Automation, Booking, Event, IgAccount, User
from app.db.session import get_session

router = APIRouter()


async def _count(session: AsyncSession, stmt) -> int:
    return int((await session.execute(stmt)).scalar_one())


async def _account_ids(session: AsyncSession, user_id: str) -> list[str]:
    rows = (
        await session.execute(select(IgAccount.id).where(IgAccount.user_id == user_id))
    ).scalars()
    return list(rows)


@router.get("/overview", tags=["dashboard"])
async def overview(
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
) -> dict:
    account_ids = await _account_ids(session, user.id)

    total_comments = await _count(
        session,
        select(func.count(Event.id)).where(
            Event.kind == "comment", Event.ig_account_id.in_(account_ids)
        ),
    )
    auto_replies = await _count(
        session,
        select(func.count(Action.id)).where(
            Action.ig_account_id.in_(account_ids),
            Action.status == "sent",
            Action.action_type.in_(["public_reply", "private_reply"]),
        ),
    )
    total_dms = await _count(
        session,
        select(func.count(Action.id)).where(
            Action.ig_account_id.in_(account_ids),
            Action.status == "sent",
            Action.action_type == "dm",
        ),
    )
    bookings = await _count(
        session,
        select(func.count(Booking.id)).where(Booking.ig_account_id.in_(account_ids)),
    )
    awaiting_approval = await _count(
        session,
        select(func.count(Action.id)).where(
            Action.ig_account_id.in_(account_ids),
            Action.status == "awaiting_approval",
        ),
    )
    enabled_automations = await _count(
        session,
        select(func.count(Automation.id)).where(
            Automation.user_id == user.id, Automation.enabled.is_(True)
        ),
    )
    connected_accounts = await _count(
        session,
        select(func.count(IgAccount.id)).where(
            IgAccount.user_id == user.id, IgAccount.status == "active"
        ),
    )

    recent_rows = (
        await session.execute(
            select(Action)
            .where(Action.ig_account_id.in_(account_ids))
            .order_by(Action.created_at.desc(), Action.id.desc())
            .limit(5)
        )
    ).scalars()

    recent = [
        {
            "id": row.id,
            "action_type": row.action_type,
            "status": row.status,
            "reason": row.reason,
            "text": (row.sent_text or row.draft_text or "")[:160] or None,
            "created_at": row.created_at.isoformat(),
        }
        for row in recent_rows
    ]

    return {
        "stats": {
            "total_comments": total_comments,
            "auto_replies": auto_replies,
            "total_dms": total_dms,
            "bookings": bookings,
            "awaiting_approval": awaiting_approval,
            "enabled_automations": enabled_automations,
            "connected_accounts": connected_accounts,
        },
        "recent_activity": recent,
        "honest_note": (
            "All counters are live database counts for your own account. With no "
            "Instagram account connected and no Meta permission approved, they stay "
            "at zero."
        ),
    }
