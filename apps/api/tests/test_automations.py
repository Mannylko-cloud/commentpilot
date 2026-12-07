from __future__ import annotations

from httpx import AsyncClient


async def test_catalog_lists_six_automations_all_off(user_client: AsyncClient) -> None:
    response = await user_client.get("/api/v1/automations")
    assert response.status_code == 200
    body = response.json()

    assert body["total_count"] == 6
    assert body["enabled_count"] == 0
    assert len(body["items"]) == 6
    assert [item["type"] for item in body["items"]] == [
        "SAFETY",
        "PRODUCT_LINK",
        "FOLLOW_UNLOCK",
        "DM_ANYTHING",
        "COMMENT_REPLY_ONLY",
        "AI_BOOKING",
    ]
    for item in body["items"]:
        assert item["enabled"] is False
        assert item["mode"] == "approval"
        assert item["label"] and item["description"]


async def test_toggle_persists(user_client: AsyncClient) -> None:
    first = await user_client.patch("/api/v1/automations/AI_BOOKING", json={"enabled": True})
    assert first.status_code == 200
    assert first.json()["enabled"] is True
    assert first.json()["type"] == "AI_BOOKING"

    listed = (await user_client.get("/api/v1/automations")).json()
    ai = next(item for item in listed["items"] if item["type"] == "AI_BOOKING")
    assert ai["enabled"] is True
    assert listed["enabled_count"] == 1

    off = await user_client.patch("/api/v1/automations/AI_BOOKING", json={"enabled": False})
    assert off.status_code == 200
    assert off.json()["enabled"] is False

    listed_again = (await user_client.get("/api/v1/automations")).json()
    assert listed_again["enabled_count"] == 0


async def test_mode_can_be_switched(user_client: AsyncClient) -> None:
    response = await user_client.patch(
        "/api/v1/automations/SAFETY", json={"enabled": True, "mode": "automatic"}
    )
    assert response.status_code == 200
    assert response.json()["mode"] == "automatic"


async def test_unknown_type_is_rejected(user_client: AsyncClient) -> None:
    response = await user_client.patch("/api/v1/automations/NOT_REAL", json={"enabled": True})
    assert response.status_code == 422


async def test_empty_patch_is_rejected(user_client: AsyncClient) -> None:
    response = await user_client.patch("/api/v1/automations/SAFETY", json={})
    assert response.status_code == 422


async def test_invalid_mode_is_rejected(user_client: AsyncClient) -> None:
    response = await user_client.patch(
        "/api/v1/automations/SAFETY", json={"mode": "always_on"}
    )
    assert response.status_code == 422
