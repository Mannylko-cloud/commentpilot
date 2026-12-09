"""FastAPI application entrypoint."""

from __future__ import annotations

import logging

from fastapi import Depends, FastAPI
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.router import router as v1_router
from app.api.webhooks import router as webhooks_router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.db.session import get_session

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    # Settings are read here so a misconfigured deployment fails at import time.
    settings = get_settings()
    configure_logging()

    app = FastAPI(
        title=settings.app_name,
        version=settings.api_version,
        docs_url="/docs" if settings.app_env != "production" else None,
        redoc_url=None,
    )

    @app.middleware("http")
    async def security_headers(request, call_next):
        response = await call_next(request)
        # Personalised API answers must never be stored by a proxy or browser.
        if request.url.path.startswith("/api/v1"):
            response.headers.setdefault("Cache-Control", "no-store")
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        return response

    @app.get("/health", tags=["system"])
    async def health(session: AsyncSession = Depends(get_session)) -> JSONResponse:
        database = "ok"
        try:
            await session.execute(text("SELECT 1"))
        except Exception as exc:  # noqa: BLE001 - health must never raise
            logger.error("health: database check failed: %s", exc)
            database = "error"

        payload = {
            "status": "ok" if database == "ok" else "degraded",
            "app": settings.app_name,
            "version": settings.api_version,
            "env": settings.app_env,
            "database": database,
        }
        return JSONResponse(payload, status_code=200 if database == "ok" else 503)

    app.include_router(v1_router, prefix="/api/v1")
    # Meta calls these exact paths; keep them outside the versioned prefix.
    app.include_router(webhooks_router)
    return app


app = create_app()
