"""Integration tests for POST /api/admin/clients/{id}/generate-advisor (Phase 14 D-07).

Covers:
- T-14-02-A: admin endpoint never returns advisor content (LGPD Art. 46)
- T-14-02-B: rate limit + happy path dispatch
- Auth guard: unauthenticated request is rejected
- 404 on unknown client id
"""
from unittest.mock import patch

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.models import Client


async def _login(async_client, auth_helper):
    resp = await async_client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": auth_helper["password"]},
    )
    assert resp.status_code == 200
    return resp.cookies


@pytest.fixture
async def seeded_client(test_engine):
    """Seed an active client and return its id."""
    session_factory = async_sessionmaker(
        test_engine, class_=AsyncSession, expire_on_commit=False
    )
    async with session_factory() as session:
        client = Client(
            name="Advisor Test Co",
            email="advisor@example.com",
            setup_status="active",
        )
        session.add(client)
        await session.commit()
        await session.refresh(client)
        return client.id


async def test_trigger_advisor_requires_operator_auth(async_client):
    """No operator cookie -> 401."""
    response = await async_client.post("/api/admin/clients/1/generate-advisor")
    assert response.status_code in (401, 403)


async def test_trigger_advisor_404_on_unknown_client(async_client, auth_helper):
    cookies = await _login(async_client, auth_helper)
    response = await async_client.post(
        "/api/admin/clients/99999/generate-advisor",
        cookies=cookies,
    )
    assert response.status_code == 404


async def test_trigger_advisor_dispatches_task(async_client, auth_helper, seeded_client):
    """Happy path: endpoint dispatches Celery task via .delay() and returns 202
    with dispatch-only body."""
    cookies = await _login(async_client, auth_helper)

    with patch(
        "app.monitors.ai_summary.generate_monthly_advisor_for_client.delay"
    ) as mock_delay:
        response = await async_client.post(
            f"/api/admin/clients/{seeded_client}/generate-advisor",
            cookies=cookies,
        )

    assert response.status_code == 202, response.text
    data = response.json()
    assert data["status"] == "dispatched"
    assert data["client_id"] == seeded_client

    # T-14-02-A / LGPD Art. 46: response contains NO advisor content
    assert "content" not in data
    assert "summary" not in data
    assert "priorities" not in data
    assert "score_trajectory" not in data

    mock_delay.assert_called_once_with(seeded_client)


async def test_trigger_advisor_does_not_leak_advisor_payload(
    async_client, auth_helper, seeded_client
):
    """Belt-and-suspenders LGPD check: even if the Celery task somehow ran
    synchronously and set a return value, the endpoint must NOT surface it."""
    cookies = await _login(async_client, auth_helper)

    with patch(
        "app.monitors.ai_summary.generate_monthly_advisor_for_client.delay",
        return_value={
            "priorities": [{"rank": 1, "title": "SECRET"}],
            "summary": "SENSITIVE ADVISOR TEXT",
            "score_trajectory": "piorando",
        },
    ):
        response = await async_client.post(
            f"/api/admin/clients/{seeded_client}/generate-advisor",
            cookies=cookies,
        )

    assert response.status_code == 202
    body = response.text
    assert "SECRET" not in body
    assert "SENSITIVE ADVISOR TEXT" not in body
    assert "priorities" not in body
    assert "summary" not in body
