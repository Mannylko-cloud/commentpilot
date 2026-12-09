"""Meta webhook receiver.

GET  /webhooks/instagram  verification handshake (Meta calls it once on save)
POST /webhooks/instagram  event delivery, signature checked against App Secret

Deliveries are stored as `events` rows. `external_id` is unique, so Meta's
retries cannot duplicate a comment or message in the dashboard.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import PlainTextResponse
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.models import Event, IgAccount
from app.db.session import get_session

logger = logging.getLogger(__name__)

router = APIRouter(tags=["webhooks"])


def signature_ok(raw_body: bytes, header: str | None, app_secret: str) -> bool:
    """Constant-time check of Meta's X-Hub-Signature-256 header."""
    if not header or not header.startswith("sha256="):
        return False
    expected = hmac.new(app_secret.encode(), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(header[len("sha256=") :], expected)


@router.get("/webhooks/instagram")
async def verify_webhook(request: Request) -> PlainTextResponse:
    settings = get_settings()
    params = request.query_params
    if params.get("hub.mode") != "subscribe":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="bad mode")

    token = params.get("hub.verify_token") or ""
    expected = settings.meta_webhook_verify_token
    if not expected or not hmac.compare_digest(token, expected):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="bad verify token")

    return PlainTextResponse(params.get("hub.challenge") or "")


def _event_rows(payload: dict) -> list[dict]:
    """Flatten a webhook delivery into storeable event rows."""
    rows: list[dict] = []
    for entry in payload.get("entry") or []:
        if not isinstance(entry, dict):
            continue
        ig_user_id = str(entry.get("id") or "")

        for change in entry.get("changes") or []:
            if not isinstance(change, dict):
                continue
            field = str(change.get("field") or "")
            value = change.get("value") if isinstance(change.get("value"), dict) else {}
            if field == "comments":
                external_id = str(value.get("id") or "")
                kind = "comment"
            else:
                external_id = json.dumps(change, sort_keys=True)[:120]
                kind = field or "change"
            if not external_id:
                continue
            rows.append(
                {
                    "ig_user_id": ig_user_id,
                    "source": "instagram",
                    "kind": kind,
                    "external_id": f"{ig_user_id}:{external_id}"[:128],
                    "payload": change,
                }
            )

        for message in entry.get("messaging") or []:
            if not isinstance(message, dict):
                continue
            mid = str((message.get("message") or {}).get("mid") or "")
            if not mid:
                continue
            rows.append(
                {
                    "ig_user_id": ig_user_id,
                    "source": "instagram",
                    "kind": "message",
                    "external_id": f"{ig_user_id}:{mid}"[:128],
                    "payload": message,
                }
            )
    return rows


@router.post("/webhooks/instagram")
async def receive_webhook(
    request: Request, session: AsyncSession = Depends(get_session)
) -> dict:
    settings = get_settings()
    if not settings.meta_app_secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="META_APP_SECRET is not configured.",
        )

    raw = await request.body()
    if not signature_ok(raw, request.headers.get("x-hub-signature-256"), settings.meta_app_secret):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="bad signature")

    try:
        payload = json.loads(raw or b"{}")
    except ValueError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="bad JSON") from None
    if not isinstance(payload, dict):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="bad payload")

    accounts = {}
    for row in _event_rows(payload):
        ig_user_id = row.pop("ig_user_id")
        account_id = accounts.get(ig_user_id)
        if ig_user_id and ig_user_id not in accounts:
            account = (
                await session.execute(
                    select(IgAccount).where(IgAccount.ig_user_id == ig_user_id)
                )
            ).scalar_one_or_none()
            account_id = account.id if account else None
            accounts[ig_user_id] = account_id

        session.add(Event(ig_account_id=account_id, **row))
        try:
            await session.commit()
        except IntegrityError:
            # Duplicate delivery: Meta retried, the row is already stored.
            await session.rollback()

    return {"received": True}
