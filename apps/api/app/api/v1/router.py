"""v1 API router."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_optional_user
from app.api.v1.admin import router as admin_router
from app.api.v1.auth import router as auth_router
from app.api.v1.automations import router as automations_router
from app.api.v1.instagram import REQUIRED_SCOPES
from app.api.v1.instagram import router as instagram_router
from app.api.v1.overview import router as overview_router
from app.core.config import get_settings
from app.db.models import IgAccount, PermissionState, User
from app.db.session import get_session

router = APIRouter()


@router.get("/status", tags=["system"])
async def status(
    session: AsyncSession = Depends(get_session),
    user: User | None = Depends(get_optional_user),
) -> dict:
    """Honest connection status: what is configured, what is still pending.

    Public on purpose: with no session it reports only server configuration, no
    account data. With a session it also reports that user's own account, read
    from the database (never assumed).
    """
    settings = get_settings()

    account: IgAccount | None = None
    permissions: list[PermissionState] = []
    if user is not None:
        account = (
            await session.execute(
                select(IgAccount).where(
                    IgAccount.user_id == user.id, IgAccount.status == "active"
                )
            )
        ).scalars().first()
        if account is not None:
            permissions = list(
                (
                    await session.execute(
                        select(PermissionState).where(
                            PermissionState.ig_account_id == account.id
                        )
                    )
                ).scalars()
            )

    permission_map = {row.scope: row.state for row in permissions}
    return {
        "instagram": {
            "account_connected": account is not None,
            "connected_username": account.username if account else None,
            "meta_app_configured": settings.meta_configured,
            "webhook_configured": settings.webhook_configured,
            "token_present": bool(settings.meta_access_token) or account is not None,
            "redirect_uri": settings.meta_redirect_uri,
            "permissions": [
                {
                    "scope": scope,
                    "state": permission_map.get(scope, "pending") if account else "pending",
                }
                for scope in REQUIRED_SCOPES
            ],
            "note": (
                "States come from the database and Meta's token check. A scope that "
                "Meta did not confirm stays 'pending'."
            ),
        },
        "ai": {
            "provider": settings.llm_provider,
            "configured": settings.llm_configured,
        },
        "limits": {
            "daily_send_cap": settings.daily_send_cap,
            "send_delay_min_ms": settings.send_delay_min_ms,
            "send_delay_max_ms": settings.send_delay_max_ms,
        },
    }


router.include_router(auth_router)
router.include_router(admin_router)
router.include_router(overview_router)
router.include_router(automations_router)
router.include_router(instagram_router)
