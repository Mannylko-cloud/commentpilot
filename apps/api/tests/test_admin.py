from __future__ import annotations

from httpx import AsyncClient

from tests.conftest import TEST_PASSWORD


async def _make_user(second_client: AsyncClient, email: str) -> dict:
    response = await second_client.post(
        "/api/v1/auth/signup",
        json={"name": "Second", "email": email, "password": TEST_PASSWORD},
    )
    assert response.status_code == 201, response.text
    return response.json()["user"]


async def test_admin_role_comes_from_admin_emails(admin_client: AsyncClient) -> None:
    me = (await admin_client.get("/api/v1/auth/me")).json()["user"]
    assert me["role"] == "admin"


async def test_regular_user_cannot_use_admin_endpoints(user_client: AsyncClient) -> None:
    assert (await user_client.get("/api/v1/admin/users")).status_code == 403
    assert (
        await user_client.patch(
            "/api/v1/admin/users/someone", json={"role": "admin"}
        )
    ).status_code == 403


async def test_admin_lists_users(admin_client: AsyncClient) -> None:
    response = await admin_client.get("/api/v1/admin/users")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["email"] == "boss@example.com"
    assert "password_hash" not in response.text


async def test_admin_can_promote_a_user(
    admin_client: AsyncClient, second_client: AsyncClient
) -> None:
    user = await _make_user(second_client, "promote@example.com")

    response = await admin_client.patch(
        f"/api/v1/admin/users/{user['id']}", json={"role": "admin"}
    )
    assert response.status_code == 200
    assert response.json()["user"]["role"] == "admin"

    # The promoted user's own session now sees admin access.
    assert (await second_client.get("/api/v1/admin/users")).status_code == 200


async def test_admin_cannot_demote_or_disable_self(admin_client: AsyncClient) -> None:
    me = (await admin_client.get("/api/v1/auth/me")).json()["user"]

    demote = await admin_client.patch(
        f"/api/v1/admin/users/{me['id']}", json={"role": "user"}
    )
    disable = await admin_client.patch(
        f"/api/v1/admin/users/{me['id']}", json={"is_active": False}
    )
    assert demote.status_code == 400
    assert disable.status_code == 400

    still = (await admin_client.get("/api/v1/auth/me")).json()["user"]
    assert still["role"] == "admin"
    assert still["is_active"] is True


async def test_disabling_a_user_revokes_their_sessions(
    admin_client: AsyncClient, second_client: AsyncClient
) -> None:
    user = await _make_user(second_client, "blocked@example.com")
    assert (await second_client.get("/api/v1/auth/me")).status_code == 200

    response = await admin_client.patch(
        f"/api/v1/admin/users/{user['id']}", json={"is_active": False}
    )
    assert response.status_code == 200
    assert response.json()["user"]["is_active"] is False

    assert (await second_client.get("/api/v1/auth/me")).status_code == 401
    login = await second_client.post(
        "/api/v1/auth/login",
        json={"email": "blocked@example.com", "password": TEST_PASSWORD},
    )
    assert login.status_code == 403


async def test_unknown_user_returns_404(admin_client: AsyncClient) -> None:
    response = await admin_client.patch(
        "/api/v1/admin/users/does-not-exist", json={"is_active": False}
    )
    assert response.status_code == 404


async def test_empty_admin_patch_is_rejected(admin_client: AsyncClient) -> None:
    me = (await admin_client.get("/api/v1/auth/me")).json()["user"]
    response = await admin_client.patch(
        f"/api/v1/admin/users/{me['id']}", json={}
    )
    assert response.status_code == 422
