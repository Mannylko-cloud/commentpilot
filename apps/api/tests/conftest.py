"""Shared test fixtures.

Environment variables are set before any app module is imported, because
app.core.config caches settings on first use. Every test gets its own SQLite
file so tests never leak rows into each other.
"""

from __future__ import annotations

import os
import uuid
from collections.abc import AsyncIterator
from pathlib import Path

import pytest
import pytest_asyncio
from cryptography.fernet import Fernet
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

os.environ["APP_ENV"] = "test"
os.environ["SESSION_SECRET"] = "test-session-secret-value-0123456789"
os.environ["TOKEN_ENCRYPTION_KEY"] = Fernet.generate_key().decode()
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./test-placeholder.db"
os.environ["ADMIN_EMAILS"] = "boss@example.com"

from app.db.models import Base  # noqa: E402
from app.db.session import get_session  # noqa: E402
from app.main import app  # noqa: E402

TEST_PASSWORD = "correct-horse-battery"


@pytest_asyncio.fixture
async def engine(tmp_path: Path):
    url = f"sqlite+aiosqlite:///{tmp_path / f'{uuid.uuid4().hex}.db'}"
    test_engine = create_async_engine(url, future=True)
    async with test_engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield test_engine
    await test_engine.dispose()


@pytest_asyncio.fixture
async def session(engine) -> AsyncIterator[AsyncSession]:
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as db_session:
        yield db_session


@pytest_asyncio.fixture
async def client(engine) -> AsyncIterator[AsyncClient]:
    factory = async_sessionmaker(engine, expire_on_commit=False)

    async def override_get_session() -> AsyncIterator[AsyncSession]:
        async with factory() as db_session:
            yield db_session

    app.dependency_overrides[get_session] = override_get_session
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as http:
        yield http
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def user_client(client: AsyncClient) -> AsyncClient:
    """A browser-like client already signed in as a normal user."""
    response = await client.post(
        "/api/v1/auth/signup",
        json={
            "name": "Test User",
            "email": "user@example.com",
            "password": TEST_PASSWORD,
        },
    )
    assert response.status_code == 201, response.text
    return client


@pytest_asyncio.fixture
async def admin_client(client: AsyncClient) -> AsyncClient:
    """Signed in as an admin (ADMIN_EMAILS promotes the first signup)."""
    response = await client.post(
        "/api/v1/auth/signup",
        json={
            "name": "Boss",
            "email": "boss@example.com",
            "password": TEST_PASSWORD,
        },
    )
    assert response.status_code == 201, response.text
    assert response.json()["user"]["role"] == "admin"
    return client


@pytest_asyncio.fixture
async def second_client(client: AsyncClient) -> AsyncIterator[AsyncClient]:
    """An extra anonymous client sharing the same test database."""
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as http:
        yield http


@pytest.fixture
def fernet_key() -> str:
    return Fernet.generate_key().decode()
