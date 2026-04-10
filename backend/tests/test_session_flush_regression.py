"""Regression test for Phase 13 bug: update endpoints must commit, not flush.

Reproduces the bug pattern where update_profile/update_notifications appeared
to succeed (200 OK) but changes vanished on reload. Root cause: session.flush()
without commit() while get_db() does not auto-commit.

This test exercises the mutation endpoints in client_api/settings.py and
verifies that changes persist across fresh sessions (not just within the
original request's session).

Phase 14 D-20: regression guard for the Phase 13 client-settings fix.
"""
import inspect

import pytest
from fastapi import Depends
from httpx import ASGITransport, AsyncClient as HttpxAsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_client_user
from app.database import get_db
from app.main import app
from app.models import Base, Client
from app.models.client_user import ClientUser, ClientUserRole


async def _ensure_schema(engine):
    """Create all tables in the test engine (SQLite in-memory, per-test)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def _seed_client_user(
    session,
    *,
    email: str,
    name: str = "Original Name",
    company_name: str = "Regression Co",
    supabase_uid: str = "persist-uid",
    email_notifications_enabled: bool = True,
    notification_severity_threshold: str = "high",
) -> int:
    """Seed a Client + ClientUser pair. Returns client_user_id."""
    client = Client(
        name=company_name,
        email=email,
        email_notifications_enabled=email_notifications_enabled,
        notification_severity_threshold=notification_severity_threshold,
    )
    session.add(client)
    await session.flush()

    client_user = ClientUser(
        supabase_uid=supabase_uid,
        client_id=client.id,
        email=email,
        name=name,
        role=ClientUserRole.OWNER,
        is_active=True,
    )
    session.add(client_user)
    await session.commit()
    return client_user.id


def _make_db_override(session_factory):
    """Return a get_db override bound to a shared session factory."""

    async def _override():
        async with session_factory() as session:
            try:
                yield session
            finally:
                await session.close()

    return _override


def _make_client_user_override(client_user_id: int):
    """Return an override that loads the ClientUser using the endpoint's own
    session (via Depends(get_db)), so refresh() / merge() work without
    'Instance not persistent' errors.

    The endpoint calls await session.refresh(client_user) after modifying it,
    which requires the object to be attached to the same session instance
    the endpoint uses. By loading inside the override with the same get_db
    dependency, FastAPI reuses the cached session for the request.
    """

    async def _override(
        session: AsyncSession = Depends(get_db),
    ) -> ClientUser:
        stmt = (
            select(ClientUser)
            .options(selectinload(ClientUser.client))
            .where(ClientUser.id == client_user_id)
        )
        result = await session.execute(stmt)
        return result.scalar_one()

    return _override


# ---------------------------------------------------------------------------
# D-20 regression: profile update must persist across sessions
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_profile_update_persists_across_sessions(test_engine):
    """PUT /api/client/settings/profile -- name change must survive reload.

    Reproduces the exact Phase 13 bug (update_profile was using session.flush()
    without commit while get_db() does not auto-commit, so changes vanished on
    the next request that opened a fresh session).
    """
    await _ensure_schema(test_engine)
    session_factory = async_sessionmaker(
        test_engine, class_=AsyncSession, expire_on_commit=False
    )

    email = "persist-profile@test.com"

    async with session_factory() as seed_session:
        client_user_id = await _seed_client_user(
            seed_session, email=email, name="Original Name"
        )

    app.dependency_overrides[get_db] = _make_db_override(session_factory)
    app.dependency_overrides[get_current_client_user] = _make_client_user_override(
        client_user_id
    )

    try:
        transport = ASGITransport(app=app)
        async with HttpxAsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.put(
                "/api/client/settings/profile",
                json={"name": "New Persisted Name"},
                headers={"Authorization": "Bearer fake-jwt"},
            )

        assert response.status_code == 200, response.text

        # Fresh session (new connection) must see the committed change.
        async with session_factory() as fresh_session:
            result = await fresh_session.execute(
                select(ClientUser).where(ClientUser.id == client_user_id)
            )
            reloaded = result.scalar_one()
            assert reloaded.name == "New Persisted Name", (
                "Phase 13 regression: profile update did not persist. "
                "Check that update_profile calls session.commit(), not session.flush()."
            )
    finally:
        app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# D-20 regression: notification preferences must persist across sessions
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_notifications_update_persists_across_sessions(test_engine):
    """PUT /api/client/settings/notifications -- threshold change must survive reload."""
    await _ensure_schema(test_engine)
    session_factory = async_sessionmaker(
        test_engine, class_=AsyncSession, expire_on_commit=False
    )

    email = "persist-notif@test.com"

    async with session_factory() as seed_session:
        client_user_id = await _seed_client_user(
            seed_session,
            email=email,
            email_notifications_enabled=True,
            notification_severity_threshold="high",
        )

    app.dependency_overrides[get_db] = _make_db_override(session_factory)
    app.dependency_overrides[get_current_client_user] = _make_client_user_override(
        client_user_id
    )

    try:
        transport = ASGITransport(app=app)
        async with HttpxAsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.put(
                "/api/client/settings/notifications",
                json={
                    "email_notifications_enabled": True,
                    "notification_severity_threshold": "medium",
                },
                headers={"Authorization": "Bearer fake-jwt"},
            )

        assert response.status_code == 200, response.text

        async with session_factory() as fresh_session:
            result = await fresh_session.execute(
                select(ClientUser)
                .options(selectinload(ClientUser.client))
                .where(ClientUser.id == client_user_id)
            )
            reloaded_user = result.scalar_one()
            reloaded_client = reloaded_user.client
            assert reloaded_client.notification_severity_threshold == "medium", (
                "Phase 13 regression: notification threshold update did not persist."
            )
            assert reloaded_client.email_notifications_enabled is True
    finally:
        app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# D-20 audit: source-code guard — all client_api settings mutations commit
# ---------------------------------------------------------------------------


def test_client_api_settings_endpoints_all_commit():
    """Source-code guard: every @router.put in client_api/settings.py must call
    session.commit(), not leave changes at session.flush() only.

    Belt-and-suspenders static check: if a future edit introduces an endpoint
    that uses only flush(), this test fires immediately without needing
    runtime coverage of the new endpoint.
    """
    from app.api.client_api import settings as settings_module

    source = inspect.getsource(settings_module)

    put_count = source.count("@router.put(")
    commit_count = source.count("await session.commit()")

    assert put_count >= 2, (
        f"Expected at least 2 @router.put endpoints in client_api/settings.py; "
        f"found {put_count}. If an endpoint was removed, update this test."
    )
    assert commit_count >= put_count, (
        f"client_api/settings.py has {put_count} @router.put endpoints but only "
        f"{commit_count} await session.commit() calls. Phase 13 bug pattern: "
        f"mutation endpoint using session.flush() without commit() — changes "
        f"will not persist across fresh sessions because get_db() does not "
        f"auto-commit."
    )


def test_no_new_flush_without_commit_in_api_layer():
    """Audit guard: backend/app/api/ must not grow new session.flush() calls
    outside of stripe_webhooks.py (which is already audited — both its
    flush() calls are followed by a session.commit() downstream in the same
    transaction handler).
    """
    import pathlib

    api_root = pathlib.Path(__file__).resolve().parents[1] / "app" / "api"
    assert api_root.exists(), f"api root missing: {api_root}"

    found = {}
    for py in api_root.rglob("*.py"):
        if "__pycache__" in py.parts:
            continue
        text = py.read_text(encoding="utf-8")
        if "session.flush(" in text:
            rel = py.relative_to(api_root.parent.parent)
            # Normalize to forward slashes so the allowlist works on Windows
            found[str(rel).replace("\\", "/")] = text.count("session.flush(")

    allowed = {"app/api/stripe_webhooks.py"}
    unexpected = {k: v for k, v in found.items() if k not in allowed}
    assert not unexpected, (
        f"Phase 14 D-20 audit: unexpected session.flush() calls detected in "
        f"backend/app/api/ — {unexpected}. Any UPDATE/DELETE endpoint must call "
        f"session.commit() (not only flush()) because get_db() does not "
        f"auto-commit. Allowlist: {sorted(allowed)}"
    )
