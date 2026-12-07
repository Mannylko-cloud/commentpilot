"""Multi-user isolation: one user must never see another user's data."""

from __future__ import annotations

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Action, Event, IgAccount

from tests.conftest import TEST_PASSWORD


async def _signup_other(client: AsyncClient, email: str = "other@example.com") -> dict:
    response = await client.post(
        "/api/v1/auth/signup",
        json={"name": "Other", "email": email, "password": TEST_PASSWORD},
    )
    assert response.status_code == 201, response.text
    return response.json()["user"]


async def test_automation_settings_are_isolated(
    user_client: AsyncClient, second_client: AsyncClient
) -> None:
    await user_client.patch(
        "/api/v1/automations/SAFETY", json={"enabled": True, "mode": "automatic"}
    )

    await _signup_other(second_client)
    other = (await second_client.get("/api/v1/automations")).json()
    assert other["enabled_count"] == 0
    safety = next(item for item in other["items"] if item["type"] == "SAFETY")
    assert safety["enabled"] is False
    assert safety["mode"] == "approval"

    # The second user's write must not touch the first user's row either.
    await second_client.patch(
        "/api/v1/automations/SAFETY", json={"enabled": False, "mode": "automatic"}
    )
    mine = (await user_client.get("/api/v1/automations")).json()
    my_safety = next(item for item in mine["items"] if item["type"] == "SAFETY")
    assert my_safety["enabled"] is True
    assert my_safety["mode"] == "automatic"


async def test_overview_counts_are_isolated(
    user_client: AsyncClient,
    second_client: AsyncClient,
    session: AsyncSession,
) -> None:
    me = (await user_client.get("/api/v1/auth/me")).json()["user"]
    account = IgAccount(
        user_id=me["id"],
        ig_user_id="isolated-1",
        username="deejaymannyofficial",
        access_token_enc=b"cipher",
        status="active",
    )
    session.add(account)
    await session.flush()
    session.add(
        Event(
            ig_account_id=account.id,
            source="webhook",
            kind="comment",
            external_id="isolated-comment",
            payload={},
        )
    )
    session.add(
        Action(
            ig_account_id=account.id,
            action_type="dm",
            status="sent",
            sent_text="hello",
        )
    )
    await session.commit()

    mine = (await user_client.get("/api/v1/overview")).json()["stats"]
    assert mine["total_comments"] == 1
    assert mine["total_dms"] == 1
    assert mine["connected_accounts"] == 1

    await _signup_other(second_client)
    theirs = (await second_client.get("/api/v1/overview")).json()
    assert theirs["stats"]["total_comments"] == 0
    assert theirs["stats"]["total_dms"] == 0
    assert theirs["stats"]["connected_accounts"] == 0
    assert theirs["recent_activity"] == []
