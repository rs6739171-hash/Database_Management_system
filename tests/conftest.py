import sqlite3
import uuid
from unittest.mock import AsyncMock, patch

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlmodel import SQLModel

sqlite3.register_adapter(uuid.UUID, lambda u: str(u))

from app.database.session import get_session, seed_tags
from main import app

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
test_async_session = async_sessionmaker(
    bind=test_engine, class_=AsyncSession, expire_on_commit=False
)


@pytest_asyncio.fixture(autouse=True)
async def init_test_db():
    with (
        patch("app.api.dependencies.is_jti_blacklisted", new_callable=AsyncMock) as mock_bl,
        patch("app.api.routers.sellers.add_jti_to_blacklist", new_callable=AsyncMock) as mock_add_bl,
        patch("app.api.routers.delivery_partner.add_jti_to_blacklist", new_callable=AsyncMock) as mock_partner_bl,
        patch("main.write_access_log") as mock_log,
    ):
        mock_bl.return_value = False
        mock_add_bl.return_value = None
        mock_partner_bl.return_value = None
        mock_log.return_value = None

        async with test_engine.begin() as conn:
            await conn.run_sync(SQLModel.metadata.create_all)
        async with test_async_session() as session:
            await seed_tags(session)
        yield
        async with test_engine.begin() as conn:
            await conn.run_sync(SQLModel.metadata.drop_all)


async def override_get_session():
    async with test_async_session() as session:
        yield session


app.dependency_overrides[get_session] = override_get_session


@pytest_asyncio.fixture
async def client():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac


@pytest_asyncio.fixture
async def partner_token(client: AsyncClient) -> str:
    await client.post(
        "/delivery-partner/signup",
        json={
            "name": "Default Rider",
            "email": "defaultrider@example.com",
            "password": "riderpassword123",
            "serviceable_zip_codes": [110001],
            "max_handling_capacity": 10,
        },
    )
    login_res = await client.post(
        "/delivery-partner/login",
        data={"username": "defaultrider@example.com", "password": "riderpassword123"},
    )
    return login_res.json()["access_token"]


@pytest_asyncio.fixture
async def auth_client(client: AsyncClient, partner_token: str):
    # Ensure a delivery partner covering default destination 110001 exists
    _ = partner_token
    await client.post(
        "/seller/signup",
        json={
            "name": "Auth Seller",
            "email": "authseller@example.com",
            "password": "password123",
            "zip_code": 110001,
        },
    )
    login_res = await client.post(
        "/seller/login",
        data={"username": "authseller@example.com", "password": "password123"},
    )
    token = login_res.json()["access_token"]
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
        headers={"Authorization": f"Bearer {token}"},
    ) as auth_ac:
        yield auth_ac
