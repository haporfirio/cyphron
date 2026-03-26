"""Tests for log ingest API endpoint."""

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from app.models import Base, Client
from app.main import app
from app.database import get_db
from app.services.encryption_service import hash_value, encrypt_value


NGINX_LINE_VALID = '192.168.1.1 - - [10/Oct/2024:13:55:36 +0000] "GET /index.html HTTP/1.1" 200 612 "-" "Mozilla/5.0"'
NGINX_LINE_INVALID = "this is not a valid log line"
API_KEY = "test-api-key-12345678901234567890123456789012"


@pytest.fixture
async def log_client():
    """Create an httpx AsyncClient with test DB and a client with API key."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async def override_get_db():
        async with session_factory() as session:
            try:
                yield session
            finally:
                await session.close()

    app.dependency_overrides[get_db] = override_get_db

    # Create a client with an API key (use hash+encrypted fields since api_key is a property)
    async with session_factory() as session:
        client = Client(
            name="Test Client",
            email="test@example.com",
            api_key_hash=hash_value(API_KEY),
            api_key_encrypted=encrypt_value(API_KEY),
            expected_countries=["BR", "US"],
        )
        session.add(client)
        await session.commit()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()


@pytest.mark.asyncio
async def test_ingest_valid_api_key(log_client):
    """POST /api/logs/ingest with valid API key returns 200 with accepted count."""
    response = await log_client.post(
        "/api/logs/ingest",
        json={"format": "nginx", "lines": [NGINX_LINE_VALID]},
        headers={"X-Api-Key": API_KEY},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["accepted"] == 1
    assert data["skipped"] == 0
    assert data["total"] == 1


@pytest.mark.asyncio
async def test_ingest_invalid_api_key(log_client):
    """POST /api/logs/ingest with invalid API key returns 401."""
    response = await log_client.post(
        "/api/logs/ingest",
        json={"format": "nginx", "lines": [NGINX_LINE_VALID]},
        headers={"X-Api-Key": "bad-key"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_ingest_missing_api_key(log_client):
    """POST /api/logs/ingest with missing X-Api-Key header returns 422."""
    response = await log_client.post(
        "/api/logs/ingest",
        json={"format": "nginx", "lines": [NGINX_LINE_VALID]},
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_ingest_invalid_format(log_client):
    """POST /api/logs/ingest with invalid format returns 422."""
    response = await log_client.post(
        "/api/logs/ingest",
        json={"format": "syslog", "lines": [NGINX_LINE_VALID]},
        headers={"X-Api-Key": API_KEY},
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_ingest_mixed_parseable_unparseable(log_client):
    """POST with parseable + unparseable lines returns correct accepted/skipped counts."""
    response = await log_client.post(
        "/api/logs/ingest",
        json={
            "format": "nginx",
            "lines": [NGINX_LINE_VALID, NGINX_LINE_INVALID, NGINX_LINE_VALID],
        },
        headers={"X-Api-Key": API_KEY},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["accepted"] == 2
    assert data["skipped"] == 1
    assert data["total"] == 3
