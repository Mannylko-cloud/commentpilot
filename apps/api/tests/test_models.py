from __future__ import annotations

from datetime import datetime, timezone

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import (
    Action,
    AuditLog,
    Automation,
    Booking,
    Event,
    IgAccount,
    KeywordRule,
    PermissionState,
    User,
)

EXPECTED_TABLES = {
    "users",
    "user_sessions",
    "ig_accounts",
    "permission_states",
    "automations",
    "keyword_rules",
    "events",
    "actions",
    "bookings",
    "audit_log",
}


async def test_schema_creates_expected_tables(engine) -> None:
    from sqlalchemy import inspect

    async with engine.connect() as connection:
        tables = await connection.run_sync(lambda conn: inspect(conn).get_table_names())
    assert EXPECTED_TABLES.issubset(set(tables))


async def test_user_account_automation_flow(session: AsyncSession) -> None:
    user = User(email="manny@example.com")
    session.add(user)
    await session.flush()

    account = IgAccount(
        user_id=user.id,
        ig_user_id="17841400000000000",
        username="deejaymannyofficial",
        account_type="BUSINESS",
        access_token_enc=b"ciphertext-placeholder",
        scopes=["instagram_business_basic"],
    )
    session.add(account)
    await session.flush()

    session.add(
        PermissionState(
            ig_account_id=account.id,
            scope="instagram_business_basic",
            state="standard_access",
        )
    )
    automation = Automation(
        user_id=user.id, ig_account_id=account.id, type="AI_BOOKING", enabled=True
    )
    session.add(automation)
    await session.flush()
    session.add(
        KeywordRule(
            automation_id=automation.id,
            keyword="booking",
            public_reply="Thanks for your interest!",
        )
    )
    session.add(
        Booking(
            ig_account_id=account.id,
            ig_user_id="999",
            event_type="wedding",
            status="new",
            transcript=[],
        )
    )
    session.add(AuditLog(action="account.connect", outcome="success"))
    await session.commit()

    stored = (await session.execute(select(IgAccount))).scalar_one()
    assert stored.username == "deejaymannyofficial"
    assert stored.scopes == ["instagram_business_basic"]
    assert stored.created_at is not None


async def test_duplicate_event_external_id_is_rejected(session: AsyncSession) -> None:
    session.add(Event(source="webhook", kind="comment", external_id="comment-1", payload={}))
    await session.commit()

    session.add(Event(source="webhook", kind="comment", external_id="comment-1", payload={}))
    with pytest.raises(IntegrityError):
        await session.commit()
    await session.rollback()


async def test_action_records_skip_reason(session: AsyncSession) -> None:
    user = User(email="owner@example.com")
    session.add(user)
    await session.flush()
    account = IgAccount(
        user_id=user.id,
        ig_user_id="1",
        username="dj",
        access_token_enc=b"x",
    )
    session.add(account)
    await session.flush()

    session.add(
        Action(
            ig_account_id=account.id,
            action_type="private_reply",
            status="skipped",
            reason="private_reply_already_used",
            created_at=datetime.now(timezone.utc),
        )
    )
    await session.commit()

    action = (await session.execute(select(Action))).scalar_one()
    assert action.status == "skipped"
    assert action.reason == "private_reply_already_used"
