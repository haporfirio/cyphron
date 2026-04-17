"""Shared pytest fixtures for the Cyphron backend test suite.

Phase 18 Wave 0 (Plan 18-02) note: the Wave 0 test files
(test_sentry_init.py, test_rate_limit.py, test_cors_strict.py,
test_cf_access_path_scope.py, test_supabase_jwt_validation.py,
test_schema_cleanup_regression.py) reuse the existing fixtures below
unchanged — specifically ``async_client``, ``auth_helper``, and the autouse
``_reset_rate_limiter``. No new fixture is required; Wave 0 tests that need
transient env vars use ``monkeypatch`` (function-scope) to avoid leakage
(T-18-03 mitigation).
"""
import asyncio
import datetime

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from app.models import Base, User, Client, Domain, Endpoint, Alert, AlertSeverity, AlertStatus
from app.main import app
from app.database import get_db
from app.utils.security import hash_password


@pytest.fixture(autouse=True)
def _reset_rate_limiter():
    """Reset slowapi rate limiter state before and after tests to prevent leakage.

    Phase 18 Plan 18-09: limiter now uses Upstash Redis in production
    (storage_uri=settings.REDIS_URL). In the test env there is no Redis,
    so swap the storage to an in-memory one for the duration of the suite
    and tolerate ConnectionError on reset (mirrors swallow_errors=True
    runtime behavior).
    """
    from limits.storage import MemoryStorage
    from limits.strategies import FixedWindowRateLimiter
    from app.limiter import limiter

    # Swap to MemoryStorage so tests never depend on a running Redis instance.
    # Preserve original refs to restore after the test.
    original_storage = limiter._storage
    original_inner = limiter._limiter
    memory_storage = MemoryStorage()
    limiter._storage = memory_storage
    limiter._limiter = FixedWindowRateLimiter(memory_storage)

    try:
        limiter.reset()
    except Exception:
        pass
    yield
    try:
        limiter.reset()
    except Exception:
        pass

    # Restore production-like storage so module-level state isn't mutated
    # across unrelated tests that import app.limiter directly.
    limiter._storage = original_storage
    limiter._limiter = original_inner


@pytest.fixture(scope="session")
def event_loop():
    """Create an event loop for the test session."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
async def test_engine():
    """Create an in-memory SQLite async engine for tests."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    yield engine
    await engine.dispose()


@pytest.fixture
async def test_session(test_engine):
    """Create tables, yield a session, and drop tables after test."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        yield session

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def async_client(test_engine):
    """Create an httpx AsyncClient connected to the FastAPI app with test DB."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)

    async def override_get_db():
        async with session_factory() as session:
            try:
                yield session
            finally:
                await session.close()

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client

    app.dependency_overrides.clear()

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def auth_helper(async_client, test_engine):
    """Create a test operator and return a helper with user info.

    Creates user: operator@cyphron.com / TestPass123!
    Returns a dict with user info. Use login endpoint to get cookies.
    """
    session_factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)

    async with session_factory() as session:
        hashed = hash_password("TestPass123!")
        user = User(
            email="operator@cyphron.com",
            name="Test Operator",
            password_hash=hashed,
            is_active=True,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)

    return {
        "email": "operator@cyphron.com",
        "password": "TestPass123!",
        "user_id": user.id,
        "name": "Test Operator",
    }


@pytest.fixture
async def sample_client(test_engine):
    """Create a test client with 2 domains and 2 endpoints."""
    session_factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)

    async with session_factory() as session:
        client = Client(
            name="Empresa Teste",
            email="contato@empresateste.com",
        )
        session.add(client)
        await session.flush()

        domain1 = Domain(client_id=client.id, domain="empresateste.com.br")
        domain2 = Domain(client_id=client.id, domain="loja.empresateste.com.br")
        endpoint1 = Endpoint(client_id=client.id, url="https://empresateste.com.br/api/health")
        endpoint2 = Endpoint(client_id=client.id, url="https://loja.empresateste.com.br/status")

        session.add_all([domain1, domain2, endpoint1, endpoint2])
        await session.commit()
        await session.refresh(client)

    return client


@pytest.fixture
async def sample_alerts(test_engine, sample_client):
    """Create 3 test alerts: 1 CRITICAL, 1 HIGH, 1 INFO."""
    session_factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)

    async with session_factory() as session:
        alert_critical = Alert(
            client_id=sample_client.id,
            severity=AlertSeverity.CRITICAL,
            status=AlertStatus.UNREAD,
            alert_type="ssl_expired",
            title="Certificado SSL expirado",
            description="O certificado SSL de empresateste.com.br expirou em 2026-03-15.",
            technical_data={"domain": "empresateste.com.br", "expiry": "2026-03-15"},
            recommended_action="Renovar o certificado SSL imediatamente.",
        )
        alert_high = Alert(
            client_id=sample_client.id,
            severity=AlertSeverity.HIGH,
            status=AlertStatus.UNREAD,
            alert_type="uptime_down",
            title="Endpoint fora do ar",
            description="O endpoint https://empresateste.com.br/api/health retornou 503.",
            technical_data={"url": "https://empresateste.com.br/api/health", "status_code": 503},
            recommended_action="Verificar o servidor de aplicacao.",
        )
        alert_info = Alert(
            client_id=sample_client.id,
            severity=AlertSeverity.INFO,
            status=AlertStatus.READ,
            alert_type="ssl_expiring_soon",
            title="Certificado SSL expira em 30 dias",
            description="O certificado SSL de loja.empresateste.com.br expira em 30 dias.",
            technical_data={"domain": "loja.empresateste.com.br", "days_remaining": 30},
            recommended_action="Agendar renovacao do certificado.",
            read_at=datetime.datetime(2026, 3, 18, 10, 0, 0),
        )

        session.add_all([alert_critical, alert_high, alert_info])
        await session.commit()
        await session.refresh(alert_critical)
        await session.refresh(alert_high)
        await session.refresh(alert_info)

    return [alert_critical, alert_high, alert_info]
