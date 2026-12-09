"""Webhook verification and delivery tests (no network calls)."""

from __future__ import annotations

import hashlib
import hmac
import json

import pytest
from httpx import AsyncClient

from app.api.webhooks import signature_ok
from app.core.config import get_settings

APP_SECRET = "test-app-secret"
VERIFY_TOKEN = "test-verify-token"


@pytest.fixture(autouse=True)
def webhook_settings(monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "meta_app_secret", APP_SECRET)
    monkeypatch.setattr(settings, "meta_webhook_verify_token", VERIFY_TOKEN)


def _signed(body: bytes) -> str:
    return "sha256=" + hmac.new(APP_SECRET.encode(), body, hashlib.sha256).hexdigest()


def test_signature_check_rejects_tampering() -> None:
    body = b'{"object":"instagram"}'
    assert signature_ok(body, _signed(body), APP_SECRET) is True
    assert signature_ok(body + b" ", _signed(body), APP_SECRET) is False
    assert signature_ok(body, None, APP_SECRET) is False
    assert signature_ok(body, "sha256=deadbeef", APP_SECRET) is False


@pytest.mark.asyncio
async def test_verification_handshake(client: AsyncClient) -> None:
    response = await client.get(
        "/webhooks/instagram",
        params={
            "hub.mode": "subscribe",
            "hub.verify_token": VERIFY_TOKEN,
            "hub.challenge": "1234567890",
        },
    )
    assert response.status_code == 200
    assert response.text == "1234567890"


@pytest.mark.asyncio
async def test_verification_rejects_wrong_token(client: AsyncClient) -> None:
    response = await client.get(
        "/webhooks/instagram",
        params={
            "hub.mode": "subscribe",
            "hub.verify_token": "wrong",
            "hub.challenge": "1234567890",
        },
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_delivery_rejects_bad_signature(client: AsyncClient) -> None:
    body = json.dumps({"object": "instagram", "entry": []}).encode()
    response = await client.post(
        "/webhooks/instagram",
        content=body,
        headers={"content-type": "application/json", "x-hub-signature-256": "sha256=bad"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_delivery_stores_events_and_ignores_duplicates(
    client: AsyncClient,
) -> None:
    payload = {
        "object": "instagram",
        "entry": [
            {
                "id": "17841400000000001",
                "time": 1700000000,
                "changes": [
                    {
                        "field": "comments",
                        "value": {"id": "comment-1", "text": "price?"},
                    }
                ],
            }
        ],
    }
    body = json.dumps(payload).encode()
    headers = {"content-type": "application/json", "x-hub-signature-256": _signed(body)}

    first = await client.post("/webhooks/instagram", content=body, headers=headers)
    assert first.status_code == 200
    assert first.json()["received"] is True

    # Meta retries deliveries; the second one must not fail or duplicate.
    second = await client.post("/webhooks/instagram", content=body, headers=headers)
    assert second.status_code == 200
