"""Tests for audit logging on mutating operations (HARD-05)."""
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, AsyncSession


async def _login(client, auth_helper) -> dict:
    """Helper to login and return cookies."""
    resp = await client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": auth_helper["password"]},
    )
    return resp.cookies


async def _count_audit_logs(test_engine, **filters) -> int:
    """Count audit log entries matching filters."""
    session_factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        query = "SELECT COUNT(*) FROM audit_logs WHERE 1=1"
        params = {}
        for key, value in filters.items():
            query += f" AND {key} = :{key}"
            params[key] = value
        result = await session.execute(text(query), params)
        return result.scalar()


@pytest.mark.asyncio
async def test_login_creates_audit_log(async_client, auth_helper, test_engine):
    """HARD-05: Login generates audit log entry."""
    await async_client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": auth_helper["password"]},
    )

    count = await _count_audit_logs(test_engine, action="login", resource_type="session")
    assert count >= 1


@pytest.mark.asyncio
async def test_logout_creates_audit_log(async_client, auth_helper, test_engine):
    """HARD-05: Logout generates audit log entry."""
    login_resp = await async_client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": auth_helper["password"]},
    )
    cookies = login_resp.cookies

    await async_client.delete("/api/auth/session", cookies=cookies)

    count = await _count_audit_logs(test_engine, action="logout", resource_type="session")
    assert count >= 1


@pytest.mark.asyncio
async def test_create_client_creates_audit_log(async_client, auth_helper, test_engine):
    """HARD-05: Creating a client generates audit log entry with action='create'."""
    cookies = await _login(async_client, auth_helper)

    await async_client.post(
        "/api/clients/",
        json={"name": "AuditTestClient", "contact_email": "audit@test.com"},
        cookies=cookies,
    )

    count = await _count_audit_logs(test_engine, action="create", resource_type="client")
    assert count >= 1


@pytest.mark.asyncio
async def test_delete_client_creates_audit_log(async_client, auth_helper, test_engine, sample_client):
    """HARD-05: Deleting a client generates audit log entry."""
    cookies = await _login(async_client, auth_helper)

    await async_client.delete(f"/api/clients/{sample_client.id}", cookies=cookies)

    count = await _count_audit_logs(test_engine, action="delete", resource_type="client")
    assert count >= 1


@pytest.mark.asyncio
async def test_update_alert_creates_audit_log(async_client, auth_helper, test_engine, sample_alerts):
    """HARD-05: Updating an alert generates audit log entry."""
    cookies = await _login(async_client, auth_helper)

    await async_client.patch(
        f"/api/alerts/{sample_alerts[0].id}",
        json={"status": "read"},
        cookies=cookies,
    )

    count = await _count_audit_logs(test_engine, action="update", resource_type="alert")
    assert count >= 1


@pytest.mark.asyncio
async def test_audit_log_contains_ip_address(async_client, auth_helper, test_engine):
    """HARD-05: Audit log entry contains IP address."""
    cookies = await _login(async_client, auth_helper)

    await async_client.post(
        "/api/clients/",
        json={"name": "IPAuditTest", "contact_email": "ip@test.com"},
        cookies=cookies,
    )

    session_factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        result = await session.execute(
            text("SELECT ip_address FROM audit_logs WHERE action = 'create' AND resource_type = 'client' LIMIT 1")
        )
        ip = result.scalar()
        assert ip is not None
        assert ip != "unknown"


@pytest.mark.asyncio
async def test_read_operations_do_not_create_audit_log(async_client, auth_helper, test_engine):
    """D-02: Read operations should NOT generate audit logs."""
    cookies = await _login(async_client, auth_helper)

    # Clear any login audit log by counting before read
    pre_count = await _count_audit_logs(test_engine)

    # Perform read operations
    await async_client.get("/api/clients/", cookies=cookies)
    await async_client.get("/api/alerts/", cookies=cookies)

    post_count = await _count_audit_logs(test_engine)
    # No new audit logs should be created by read operations
    assert post_count == pre_count
