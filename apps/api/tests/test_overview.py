from __future__ import annotations

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Action, Booking, Event, IgAccount


async def test_overview_is_zero_without_data(user_client: AsyncClient) -> None:
    response = await user_client.get("/api/v1/overview")
    assert response.status_code == 200
    body = response.json()

    assert body["stats"] == {
        "total_comments": 0,
        "auto_replies": 0,
        "total_dms": 0,
        "bookings": 0,
        "awaiting_approval": 0,
        "enabled_automations": 0,
        "connected_accounts": 0,
    }
    assert body["recent_activity"] == []


async def test_overview_counts_real_rows(
    user_client: AsyncClient, session: AsyncSession
) -> None:
    me = (await user_client.get("/api/v1/auth/me")).json()["user"]
    account = IgAccount(
        user_id=me["id"],
        ig_user_id="42",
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
            external_id="c1",
            payload={},
        )
    )
    session.add(
        Event(
            ig_account_id=account.id,
            source="webhook",
            kind="comment",
            external_id="c2",
            payload={},
        )
    )
    session.add(
        Action(
            ig_account_id=account.id,
            action_type="public_reply",
            status="sent",
            sent_text="hi",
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
    session.add(
        Action(
            ig_account_id=account.id,
            action_type="private_reply",
            status="awaiting_approval",
            draft_text="draft",
        )
    )
    session.add(Booking(ig_account_id=account.id, event_type="wedding"))
    await session.commit()

    body = (await user_client.get("/api/v1/overview")).json()
    assert body["stats"]["total_comments"] == 2
    assert body["stats"]["auto_replies"] == 1
    assert body["stats"]["total_dms"] == 1
    assert body["stats"]["bookings"] == 1
    assert body["stats"]["awaiting_approval"] == 1
    assert body["stats"]["connected_accounts"] == 1
    assert len(body["recent_activity"]) == 3
