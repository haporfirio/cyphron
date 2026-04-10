"""Integration tests for admin_metrics recent signups (Phase 14 D-22).

The endpoint lives at GET /api/admin/metrics/ and returns:
    {
        "total_clients": int,
        "mrr_cents": int,
        "mrr_display": str,
        "plan_distribution": [...],
        "recent_signups_30d": int,         # count of clients created <= 30 days
        "active_plans_count": int,
        "recent_clients": [
            {
                "id": int,
                "name": str,
                "email": str,
                "created_at": iso8601,
                "setup_status": "pending"|"active"|...,
            },
            ...
        ]
    }

These tests validate D-22:
1. 30-day filter for `recent_signups_30d` count.
2. Each `recent_clients` entry exposes `setup_status` for the frontend
   SubscriptionBadge (pending = cinza "Pendente", active = verde "Ativo").
3. Clients older than 30 days are excluded from the count.
"""
from datetime import datetime, timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.models import Base, Client


async def _ensure_schema(engine):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def _login(async_client, auth_helper):
    resp = await async_client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": auth_helper["password"]},
    )
    assert resp.status_code == 200, resp.text
    return resp.cookies


async def _seed_client(
    session,
    *,
    name: str,
    email: str,
    setup_status: str,
    created_at: datetime,
) -> int:
    """Insert a Client with an explicit created_at (bypasses server_default)."""
    client = Client(
        name=name,
        email=email,
        setup_status=setup_status,
        created_at=created_at,
    )
    session.add(client)
    await session.commit()
    await session.refresh(client)
    return client.id


# ---------------------------------------------------------------------------
# D-22: 30-day filter for recent_signups_30d count
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_recent_signups_30_day_filter(async_client, auth_helper, test_engine):
    """recent_signups_30d counts only clients created in the last 30 days."""
    session_factory = async_sessionmaker(
        test_engine, class_=AsyncSession, expire_on_commit=False
    )

    now = datetime.utcnow()

    async with session_factory() as session:
        # Two clients inside the 30-day window
        await _seed_client(
            session,
            name="RecentCo-10d",
            email="recent10@test.com",
            setup_status="active",
            created_at=now - timedelta(days=10),
        )
        await _seed_client(
            session,
            name="RecentCo-29d",
            email="recent29@test.com",
            setup_status="pending",
            created_at=now - timedelta(days=29),
        )
        # One client clearly outside the window
        await _seed_client(
            session,
            name="OldCo-45d",
            email="old45@test.com",
            setup_status="active",
            created_at=now - timedelta(days=45),
        )

    cookies = await _login(async_client, auth_helper)
    response = await async_client.get("/api/admin/metrics/", cookies=cookies)
    assert response.status_code == 200, response.text
    data = response.json()

    # 30-day counter includes the 10d and 29d entries only
    assert data["recent_signups_30d"] == 2, (
        f"Expected 2 recent signups within 30 days, got {data['recent_signups_30d']}"
    )

    # recent_clients (last-10 list) includes ALL three regardless of age
    # because the endpoint returns the 10 most-recent unconditionally.
    names = {c["name"] for c in data["recent_clients"]}
    assert {"RecentCo-10d", "RecentCo-29d", "OldCo-45d"} <= names


# ---------------------------------------------------------------------------
# D-22: setup_status exposed for badge rendering (pending vs active)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_recent_clients_expose_setup_status_for_badge(
    async_client, auth_helper, test_engine
):
    """Each recent_clients entry must include setup_status so the frontend
    can render the correct SubscriptionBadge color (pending = cinza,
    active = verde)."""
    session_factory = async_sessionmaker(
        test_engine, class_=AsyncSession, expire_on_commit=False
    )

    now = datetime.utcnow()

    async with session_factory() as session:
        await _seed_client(
            session,
            name="PendingClient",
            email="pending@test.com",
            setup_status="pending",
            created_at=now - timedelta(days=5),
        )
        await _seed_client(
            session,
            name="ActiveClient",
            email="active@test.com",
            setup_status="active",
            created_at=now - timedelta(days=5),
        )

    cookies = await _login(async_client, auth_helper)
    response = await async_client.get("/api/admin/metrics/", cookies=cookies)
    assert response.status_code == 200, response.text
    data = response.json()

    by_name = {c["name"]: c for c in data["recent_clients"]}
    assert "PendingClient" in by_name
    assert "ActiveClient" in by_name

    # setup_status is the discriminator frontend uses for the badge
    assert "setup_status" in by_name["PendingClient"]
    assert by_name["PendingClient"]["setup_status"] == "pending"
    assert by_name["ActiveClient"]["setup_status"] == "active"

    # Required business fields also present
    for key in ("id", "name", "email", "created_at"):
        assert key in by_name["PendingClient"]
        assert key in by_name["ActiveClient"]


# ---------------------------------------------------------------------------
# D-22: clients older than 30 days excluded from the counter
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_recent_signups_excludes_clients_older_than_30_days(
    async_client, auth_helper, test_engine
):
    """A client created 45 days ago must NOT count in recent_signups_30d."""
    session_factory = async_sessionmaker(
        test_engine, class_=AsyncSession, expire_on_commit=False
    )

    now = datetime.utcnow()

    async with session_factory() as session:
        await _seed_client(
            session,
            name="TooOldCo",
            email="tooold@test.com",
            setup_status="active",
            created_at=now - timedelta(days=45),
        )

    cookies = await _login(async_client, auth_helper)
    response = await async_client.get("/api/admin/metrics/", cookies=cookies)
    assert response.status_code == 200, response.text
    data = response.json()

    assert data["recent_signups_30d"] == 0, (
        "Client older than 30 days must not count in recent_signups_30d."
    )
