"""D-13 regression tests: activate endpoint must tolerate per-scan dispatch failures.

Phase 14, Plan 14-03. Before this plan, `activate_client` called
`_dispatch_initial_scans(client_id)` which issued raw `.delay()` calls. Any
broker failure would propagate and 500 the operator UI, blocking activation.

Per D-13 the activation flow is "ephemeral-monitoring tolerant": even if a
scan fails to dispatch, the client is always flipped to `active`, and the
response exposes a `warnings: [{scan, reason}]` list so the operator can see
which scans need retrying. T-14-03-B mandates that we NEVER leak raw exception
strings to the operator — only the generic string "dispatch failed".
"""
from unittest.mock import patch

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, AsyncSession

from app.models import Client


async def _login(async_client, auth_helper):
    resp = await async_client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": auth_helper["password"]},
    )
    assert resp.status_code == 200
    return resp.cookies


@pytest.fixture
async def pending_client(test_engine):
    """Seed a client in pending state and return its id."""
    session_factory = async_sessionmaker(
        test_engine, class_=AsyncSession, expire_on_commit=False
    )
    async with session_factory() as session:
        client = Client(
            name="PendingCo",
            email="pending@example.com",
            setup_status="pending",
        )
        session.add(client)
        await session.commit()
        await session.refresh(client)
        return client.id


async def test_activate_happy_path_all_scans_dispatched(
    async_client, auth_helper, pending_client
):
    """Baseline: when every scan dispatch succeeds, endpoint returns
    scans_dispatched populated and warnings empty."""
    cookies = await _login(async_client, auth_helper)

    # Patch all .delay / .apply_async targets so no real Celery broker is hit.
    with (
        patch("app.monitors.uptime.check_client_endpoints.delay") as uptime,
        patch("app.monitors.ssl_monitor.check_client_certificates.delay") as ssl,
        patch("app.monitors.domain_monitor.check_client_domains.delay") as dom,
        patch("app.monitors.blacklist.check_client_ips.delay") as bl,
        patch("app.monitors.cve_scanner.scan_single_client.delay") as cve,
        patch("app.monitors.score_calculator.calculate_all_scores.apply_async") as score,
    ):
        resp = await async_client.post(
            f"/api/clients/{pending_client}/activate",
            cookies=cookies,
        )

    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["setup_status"] == "active"
    assert set(data["scans_dispatched"]) == {
        "uptime",
        "ssl",
        "domain",
        "blacklist",
        "cve",
        "score",
    }
    assert data["warnings"] == []
    # Every dispatch mock was called exactly once with the client id / scheduling.
    uptime.assert_called_once_with(pending_client)
    ssl.assert_called_once_with(pending_client)
    dom.assert_called_once_with(pending_client)
    bl.assert_called_once_with(pending_client)
    cve.assert_called_once_with(pending_client)
    score.assert_called_once_with(countdown=30)


async def test_activate_sets_status_active_even_if_celery_broker_down(
    async_client, auth_helper, pending_client
):
    """D-13 core guarantee: broker failure must not 500 the operator UI.

    Simulate broker unreachable by making the first scan's .delay() raise.
    The endpoint must still return 200 with status=active (the client was
    flipped successfully) and expose the warning in the response payload.
    """
    cookies = await _login(async_client, auth_helper)

    with patch(
        "app.monitors.uptime.check_client_endpoints.delay",
        side_effect=Exception("Broker unreachable: /var/run/redis.sock"),
    ):
        resp = await async_client.post(
            f"/api/clients/{pending_client}/activate",
            cookies=cookies,
        )

    assert resp.status_code == 200, (
        f"Activation must tolerate scan dispatch failure (D-13). "
        f"Got {resp.status_code}: {resp.text}"
    )
    data = resp.json()
    assert data["setup_status"] == "active"
    # uptime scan is in warnings because its dispatch raised.
    warning_scans = {w["scan"] for w in data["warnings"]}
    assert "uptime" in warning_scans
    # uptime NOT in dispatched list.
    assert "uptime" not in data["scans_dispatched"]


async def test_activate_returns_warnings_field_when_cve_dispatch_fails(
    async_client, auth_helper, pending_client
):
    """D-13 + T-14-03-B: warnings field is a list of {scan, reason} with a
    generic "dispatch failed" reason, never a raw exception string."""
    cookies = await _login(async_client, auth_helper)

    with patch(
        "app.monitors.cve_scanner.scan_single_client.delay",
        side_effect=Exception(
            "sensitive internal path /etc/secrets/broker.pem with password=hunter2"
        ),
    ):
        resp = await async_client.post(
            f"/api/clients/{pending_client}/activate",
            cookies=cookies,
        )

    assert resp.status_code == 200
    data = resp.json()
    assert "warnings" in data
    assert len(data["warnings"]) >= 1
    cve_warnings = [w for w in data["warnings"] if w["scan"] == "cve"]
    assert len(cve_warnings) == 1
    # T-14-03-B: reason must be the generic placeholder, not the raw exception.
    assert cve_warnings[0]["reason"] == "dispatch failed"
    assert "hunter2" not in str(data["warnings"])
    assert "/etc/secrets" not in str(data["warnings"])


async def test_activate_multiple_dispatch_failures_all_surfaced(
    async_client, auth_helper, pending_client
):
    """When several scans fail to dispatch, every failure shows up in warnings
    and the rest still dispatch. The client is always flipped to active."""
    cookies = await _login(async_client, auth_helper)

    with (
        patch(
            "app.monitors.ssl_monitor.check_client_certificates.delay",
            side_effect=Exception("ssl broker error"),
        ),
        patch(
            "app.monitors.blacklist.check_client_ips.delay",
            side_effect=Exception("blacklist broker error"),
        ),
    ):
        resp = await async_client.post(
            f"/api/clients/{pending_client}/activate",
            cookies=cookies,
        )

    assert resp.status_code == 200
    data = resp.json()
    assert data["setup_status"] == "active"
    warning_scans = {w["scan"] for w in data["warnings"]}
    assert warning_scans == {"ssl", "blacklist"}
    # Remaining scans still dispatched.
    assert "uptime" in data["scans_dispatched"]
    assert "domain" in data["scans_dispatched"]
    assert "cve" in data["scans_dispatched"]
    assert "score" in data["scans_dispatched"]
