from __future__ import annotations

from datetime import datetime, timedelta, timezone

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import SESSION_COOKIE_NAME
from app.core.security import hash_session_token, verify_password
from app.db.models import User, UserSession
from tests.conftest import TEST_PASSWORD

EMAIL = "manny@example.com"


async def _signup(
    client: AsyncClient, email: str = EMAIL, password: str = TEST_PASSWORD
):
    return await client.post(
        "/api/v1/auth/signup",
        json={"name": "Manny", "email": email, "password": password},
    )


async def test_signup_creates_user_and_sets_hardened_cookie(
    client: AsyncClient,
) -> None:
    response = await _signup(client)
    assert response.status_code == 201, response.text

    user = response.json()["user"]
    assert user["email"] == EMAIL
    assert user["role"] == "user"
    assert user["is_active"] is True
    assert "password" not in response.text

    cookie = response.headers.get("set-cookie", "").lower()
    assert f"{SESSION_COOKIE_NAME}=" in cookie
    assert "httponly" in cookie
    assert "samesite=lax" in cookie
    assert "max-age=" in cookie
    assert "path=/" in cookie


async def test_signup_stores_scrypt_hash_not_plaintext(
    client: AsyncClient, session: AsyncSession
) -> None:
    await _signup(client)
    stored = (await session.execute(select(User))).scalar_one()

    assert stored.password_hash is not None
    assert stored.password_hash.startswith("scrypt$")
    assert TEST_PASSWORD not in stored.password_hash
    assert verify_password(TEST_PASSWORD, stored.password_hash) is True
    assert verify_password("wrong-password", stored.password_hash) is False


async def test_session_token_is_stored_hashed_only(
    user_client: AsyncClient, session: AsyncSession
) -> None:
    token = user_client.cookies.get(SESSION_COOKIE_NAME)
    assert token

    row = (await session.execute(select(UserSession))).scalar_one()
    assert row.token_hash == hash_session_token(token)
    assert row.token_hash != token
    assert row.revoked_at is None


async def test_me_returns_the_signed_in_user(user_client: AsyncClient) -> None:
    response = await user_client.get("/api/v1/auth/me")
    assert response.status_code == 200
    assert response.json()["user"]["email"] == "user@example.com"


async def test_duplicate_email_is_rejected(client: AsyncClient) -> None:
    assert (await _signup(client)).status_code == 201
    duplicate = await _signup(client, email="MANNY@example.com")
    assert duplicate.status_code == 409


async def test_email_is_normalized(client: AsyncClient) -> None:
    response = await _signup(client, email="  MANNY@Example.COM ")
    assert response.status_code == 201
    assert response.json()["user"]["email"] == EMAIL


async def test_short_password_is_rejected(client: AsyncClient) -> None:
    response = await _signup(client, password="short")
    assert response.status_code == 422


async def test_invalid_email_is_rejected(client: AsyncClient) -> None:
    response = await _signup(client, email="not-an-email")
    assert response.status_code == 422


async def test_wrong_password_and_unknown_email_look_identical(
    client: AsyncClient, second_client: AsyncClient
) -> None:
    await _signup(client)

    wrong = await client.post(
        "/api/v1/auth/login", json={"email": EMAIL, "password": "wrong-password-123"}
    )
    unknown = await second_client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@example.com", "password": "wrong-password-123"},
    )

    assert wrong.status_code == 401
    assert unknown.status_code == 401
    assert wrong.json()["detail"] == unknown.json()["detail"]


async def test_login_after_logout_works(client: AsyncClient) -> None:
    await _signup(client)
    assert (await client.post("/api/v1/auth/logout")).status_code == 200
    assert (await client.get("/api/v1/auth/me")).status_code == 401

    login = await client.post(
        "/api/v1/auth/login", json={"email": EMAIL, "password": TEST_PASSWORD}
    )
    assert login.status_code == 200
    assert login.json()["user"]["email"] == EMAIL
    assert (await client.get("/api/v1/auth/me")).status_code == 200


async def test_logout_revokes_the_session_row(
    user_client: AsyncClient, session: AsyncSession
) -> None:
    assert (await user_client.post("/api/v1/auth/logout")).status_code == 200

    row = (await session.execute(select(UserSession))).scalar_one()
    assert row.revoked_at is not None
    assert (await user_client.get("/api/v1/auth/me")).status_code == 401


async def test_protected_endpoints_require_login(client: AsyncClient) -> None:
    assert (await client.get("/api/v1/automations")).status_code == 401
    assert (await client.get("/api/v1/overview")).status_code == 401
    assert (await client.get("/api/v1/auth/me")).status_code == 401
    assert (
        await client.patch("/api/v1/automations/SAFETY", json={"enabled": True})
    ).status_code == 401


async def test_garbage_cookie_is_rejected(client: AsyncClient) -> None:
    client.cookies.set(SESSION_COOKIE_NAME, "not-a-real-token")
    assert (await client.get("/api/v1/auth/me")).status_code == 401


async def test_expired_session_is_rejected(
    user_client: AsyncClient, session: AsyncSession
) -> None:
    token = user_client.cookies.get(SESSION_COOKIE_NAME)
    row = (await session.execute(select(UserSession))).scalar_one()
    row.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    await session.commit()

    response = await user_client.get("/api/v1/auth/me")
    assert response.status_code == 401
    assert token


async def test_disabled_user_cannot_login_or_use_a_session(
    user_client: AsyncClient, session: AsyncSession
) -> None:
    user = (await session.execute(select(User))).scalar_one()
    user.is_active = False
    await session.commit()

    assert (await user_client.get("/api/v1/auth/me")).status_code == 401
    login = await user_client.post(
        "/api/v1/auth/login", json={"email": user.email, "password": TEST_PASSWORD}
    )
    assert login.status_code == 403
