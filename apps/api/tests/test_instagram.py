"""Instagram connect flow tests. The Graph API is replaced with a stub."""

from __future__ import annotations

import pytest
from httpx import AsyncClient

from app.api.v1 import instagram as instagram_module
from app.core.config import get_settings

ACCOUNT = {
    "ig_user_id": "17841400000000001",
    "username": "deejaymannyofficial",
    "account_type": "PROFESSIONAL",
}


@pytest.fixture
def graph_stub(monkeypatch):
    calls: dict[str, int] = {"resolve": 0, "scopes": 0}

    async def fake_resolve(access_token, ig_user_id=None):
        calls["resolve"] += 1
        return dict(ACCOUNT)

    async def fake_scopes(access_token):
        calls["scopes"] += 1
        return ["instagram_basic", "instagram_manage_comments"]

    monkeypatch.setattr(instagram_module.graph, "resolve_account", fake_resolve)
    monkeypatch.setattr(instagram_module.graph, "token_scopes", fake_scopes)
    return calls


@pytest.mark.asyncio
async def test_connect_requires_login(client: AsyncClient) -> None:
    response = await client.post("/api/v1/instagram/connect", json={})
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_connect_without_token_is_rejected(user_client: AsyncClient) -> None:
    response = await user_client.post("/api/v1/instagram/connect", json={})
    assert response.status_code == 400
    assert "token" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_connect_saves_account_and_reports_real_state(
    user_client: AsyncClient, graph_stub
) -> None:
    response = await user_client.post(
        "/api/v1/instagram/connect", json={"access_token": "EAAB-test-token"}
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["connected"] is True
    assert body["account"]["username"] == ACCOUNT["username"]

    account = await user_client.get("/api/v1/instagram/account")
    assert account.status_code == 200
    assert account.json()["account"]["ig_user_id"] == ACCOUNT["ig_user_id"]

    # Only the scopes Meta confirmed are marked granted; the missing one is
    # honestly reported as pending.
    states = {row["scope"]: row["state"] for row in body["account"]["permissions"]}
    assert states["instagram_basic"] == "granted"
    assert states["instagram_manage_comments"] == "granted"
    assert states["instagram_manage_messages"] == "pending"

    status = await user_client.get("/api/v1/status")
    payload = status.json()["instagram"]
    assert payload["account_connected"] is True
    assert payload["connected_username"] == ACCOUNT["username"]
    assert graph_stub["resolve"] == 1


@pytest.mark.asyncio
async def test_second_user_cannot_take_the_same_account(
    user_client: AsyncClient, second_client: AsyncClient, graph_stub
) -> None:
    first = await user_client.post(
        "/api/v1/instagram/connect", json={"access_token": "EAAB-test-token"}
    )
    assert first.status_code == 200

    signup = await second_client.post(
        "/api/v1/auth/signup",
        json={"email": "other@example.com", "password": "another-good-password"},
    )
    assert signup.status_code == 201

    second = await second_client.post(
        "/api/v1/instagram/connect", json={"access_token": "EAAB-test-token"}
    )
    assert second.status_code == 409


@pytest.mark.asyncio
async def test_disconnect_removes_the_account(
    user_client: AsyncClient, graph_stub
) -> None:
    await user_client.post(
        "/api/v1/instagram/connect", json={"access_token": "EAAB-test-token"}
    )
    response = await user_client.post("/api/v1/instagram/disconnect")
    assert response.status_code == 200
    assert response.json()["connected"] is False

    account = await user_client.get("/api/v1/instagram/account")
    assert account.json()["connected"] is False


@pytest.mark.asyncio
async def test_env_token_is_used_when_the_form_is_empty(
    user_client: AsyncClient, graph_stub, monkeypatch
) -> None:
    monkeypatch.setattr(get_settings(), "meta_access_token", "EAAB-env-token")
    response = await user_client.post("/api/v1/instagram/connect", json={})
    assert response.status_code == 200, response.text
