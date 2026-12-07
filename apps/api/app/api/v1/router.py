"""v1 API router."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.admin import router as admin_router
from app.api.v1.auth import router as auth_router
from app.api.v1.automations import router as automations_router
from app.api.v1.overview import router as overview_router
from app.core.config import get_settings

router = APIRouter()

REQUIRED_SCOPES = [
    "instagram_business_basic",
    "instagram_business_manage_comments",
    "instagram_business_manage_messages",
]


@router.get("/status", tags=["system"])
async def status() -> dict:
    """Honest connection status: what is configured, what is still pending.

    Public on purpose: it contains no account data, only whether the server has
    Meta/AI configuration. The dashboard still requires a session.
    """
    settings = get_settings()
    return {
        "instagram": {
            "account_connected": False,
            "connected_username": None,
            "meta_app_configured": settings.meta_configured,
            "webhook_configured": settings.webhook_configured,
            "redirect_uri": settings.meta_redirect_uri,
            "permissions": [
                {"scope": scope, "state": "pending"} for scope in REQUIRED_SCOPES
            ],
            "note": (
                "No Instagram account is connected and no Meta permission has been "
                "granted yet. This endpoint reports real state, never assumptions."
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
