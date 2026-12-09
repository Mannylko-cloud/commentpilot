from __future__ import annotations

from httpx import AsyncClient


async def test_health_reports_ok_with_database(client: AsyncClient) -> None:
    response = await client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"
    assert body["app"] == "CommentPilot"
    assert body["env"] == "test"


async def test_status_reports_honest_pending_state(client: AsyncClient) -> None:
    response = await client.get("/api/v1/status")
    assert response.status_code == 200
    body = response.json()

    instagram = body["instagram"]
    assert instagram["account_connected"] is False
    assert instagram["meta_app_configured"] is False
    states = {item["scope"]: item["state"] for item in instagram["permissions"]}
    assert states == {
        "instagram_basic": "pending",
        "instagram_manage_comments": "pending",
        "instagram_manage_messages": "pending",
    }
    assert instagram["token_present"] is False
    assert body["ai"]["provider"] == "stub"
    assert body["ai"]["configured"] is True


async def test_docs_available_outside_production(client: AsyncClient) -> None:
    response = await client.get("/openapi.json")
    assert response.status_code == 200
    paths = response.json()["paths"]
    assert "/health" in paths
    assert "/api/v1/status" in paths
