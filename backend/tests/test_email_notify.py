"""Tests for POST /api/alerts/{alert_id}/notify endpoint.

Validates manual incident notification emails sent by the operator to clients.
"""
from unittest.mock import patch, AsyncMock

from sqlalchemy.ext.asyncio import async_sessionmaker, AsyncSession
from sqlalchemy import select

from app.models import Client, Alert, AlertSeverity, AlertStatus
from app.models.email_log import EmailLog, EmailType, EmailStatus


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------


async def _login(async_client, auth_helper) -> dict:
    """Login and return cookies dict."""
    resp = await async_client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": auth_helper["password"]},
    )
    assert resp.status_code == 200, f"Login failed: {resp.text}"
    return resp.cookies


async def _create_client_with_email(test_engine, email: str = "cliente@teste.com.br"):
    """Insert a client with the given email directly into the DB."""
    factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        client = Client(name=f"Cliente {email}", email=email)
        session.add(client)
        await session.commit()
        await session.refresh(client)
    return client


async def _create_client_no_email(test_engine):
    """Insert a client with no email address."""
    factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        client = Client(name="Cliente Sem Email", email="")
        session.add(client)
        await session.commit()
        await session.refresh(client)
    return client


async def _create_alert_for_client(test_engine, client_id: int, severity=AlertSeverity.CRITICAL):
    """Insert an alert linked to the given client."""
    factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        alert = Alert(
            client_id=client_id,
            severity=severity,
            status=AlertStatus.UNREAD,
            alert_type="uptime_down",
            title="Endpoint fora do ar",
            description="O endpoint https://teste.com.br/health retornou 503.",
            recommended_action="Verificar o servidor.",
            technical_data={"url": "https://teste.com.br/health", "status_code": 503},
        )
        session.add(alert)
        await session.commit()
        await session.refresh(alert)
    return alert


# ---------------------------------------------------------------------------
# tests
# ---------------------------------------------------------------------------


@patch("app.api.alerts.send_incident_notification", new_callable=AsyncMock)
async def test_notify_happy_path(
    mock_send, async_client, auth_helper, test_engine
):
    """POST /api/alerts/{id}/notify -- happy path returns 200 with status=sent."""
    cookies = await _login(async_client, auth_helper)
    client = await _create_client_with_email(test_engine)
    alert = await _create_alert_for_client(test_engine, client.id)

    resp = await async_client.post(
        f"/api/alerts/{alert.id}/notify",
        json={"message": "Prezado cliente, identificamos uma indisponibilidade."},
        cookies=cookies,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "sent"
    assert "email_log_id" in data

    # Verify send was called
    mock_send.assert_awaited_once()
    call_kwargs = mock_send.call_args
    assert call_kwargs.kwargs["recipient_email"] == client.email

    # Verify email_log was persisted
    factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        log = await session.get(EmailLog, data["email_log_id"])
        assert log is not None
        assert log.status == EmailStatus.SENT
        assert log.alert_id == alert.id
        assert log.type == EmailType.INCIDENT_NOTIFICATION


@patch("app.api.alerts.send_incident_notification", new_callable=AsyncMock)
async def test_notify_alert_not_found(mock_send, async_client, auth_helper, test_engine):
    """POST /api/alerts/99999/notify -- returns 404 when alert does not exist."""
    cookies = await _login(async_client, auth_helper)

    resp = await async_client.post(
        "/api/alerts/99999/notify",
        json={"message": "Teste"},
        cookies=cookies,
    )
    assert resp.status_code == 404
    mock_send.assert_not_awaited()


@patch("app.api.alerts.send_incident_notification", new_callable=AsyncMock)
async def test_notify_client_no_email(mock_send, async_client, auth_helper, test_engine):
    """POST notify when client has no email -- returns 422."""
    cookies = await _login(async_client, auth_helper)
    client = await _create_client_no_email(test_engine)
    alert = await _create_alert_for_client(test_engine, client.id)

    resp = await async_client.post(
        f"/api/alerts/{alert.id}/notify",
        json={"message": "Teste"},
        cookies=cookies,
    )
    assert resp.status_code == 422
    mock_send.assert_not_awaited()


@patch("app.api.alerts.send_incident_notification", new_callable=AsyncMock)
async def test_notify_already_sent_returns_409(
    mock_send, async_client, auth_helper, test_engine
):
    """POST notify twice on same alert -- second call returns 409."""
    cookies = await _login(async_client, auth_helper)
    client = await _create_client_with_email(test_engine)
    alert = await _create_alert_for_client(test_engine, client.id)

    # First notification succeeds
    resp1 = await async_client.post(
        f"/api/alerts/{alert.id}/notify",
        json={"message": "Primeira notificacao."},
        cookies=cookies,
    )
    assert resp1.status_code == 200

    # Second notification is a conflict
    resp2 = await async_client.post(
        f"/api/alerts/{alert.id}/notify",
        json={"message": "Segunda notificacao."},
        cookies=cookies,
    )
    assert resp2.status_code == 409
    # send should only have been called once (the first time)
    assert mock_send.await_count == 1


@patch("app.api.alerts.send_incident_notification", new_callable=AsyncMock)
async def test_notify_message_too_long_returns_422(
    mock_send, async_client, auth_helper, test_engine
):
    """POST notify with message > 2000 chars -- returns 422 (validation error)."""
    cookies = await _login(async_client, auth_helper)
    client = await _create_client_with_email(test_engine)
    alert = await _create_alert_for_client(test_engine, client.id)

    long_message = "A" * 2001
    resp = await async_client.post(
        f"/api/alerts/{alert.id}/notify",
        json={"message": long_message},
        cookies=cookies,
    )
    assert resp.status_code == 422
    mock_send.assert_not_awaited()


@patch("app.api.alerts.send_incident_notification", new_callable=AsyncMock)
async def test_notify_smtp_failure_returns_500(
    mock_send, async_client, auth_helper, test_engine
):
    """POST notify when SMTP fails -- returns 500, creates FAILED email_log."""
    mock_send.side_effect = Exception("SMTP connection refused")

    cookies = await _login(async_client, auth_helper)
    client = await _create_client_with_email(test_engine)
    alert = await _create_alert_for_client(test_engine, client.id)

    resp = await async_client.post(
        f"/api/alerts/{alert.id}/notify",
        json={"message": "Teste de falha SMTP."},
        cookies=cookies,
    )
    assert resp.status_code == 500

    # Verify a FAILED email_log was created
    factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        result = await session.execute(
            select(EmailLog).where(
                EmailLog.alert_id == alert.id,
                EmailLog.status == EmailStatus.FAILED,
            )
        )
        log = result.scalar_one_or_none()
        assert log is not None
        assert "SMTP connection refused" in log.error_message


@patch("app.api.alerts.send_incident_notification", new_callable=AsyncMock)
async def test_get_alert_shows_notification_sent_false(
    mock_send, async_client, auth_helper, test_engine
):
    """GET /api/alerts/{id} includes notification_sent=False before notification."""
    cookies = await _login(async_client, auth_helper)
    client = await _create_client_with_email(test_engine)
    alert = await _create_alert_for_client(test_engine, client.id)

    resp = await async_client.get(
        f"/api/alerts/{alert.id}",
        cookies=cookies,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["notification_sent"] is False
    assert data["client_has_email"] is True
    assert data["client_email"] == client.email


@patch("app.api.alerts.send_incident_notification", new_callable=AsyncMock)
async def test_get_alert_shows_notification_sent_true_after_notify(
    mock_send, async_client, auth_helper, test_engine
):
    """GET /api/alerts/{id} shows notification_sent=True after successful notification."""
    cookies = await _login(async_client, auth_helper)
    client = await _create_client_with_email(test_engine)
    alert = await _create_alert_for_client(test_engine, client.id)

    # Send notification
    resp = await async_client.post(
        f"/api/alerts/{alert.id}/notify",
        json={"message": "Notificacao enviada."},
        cookies=cookies,
    )
    assert resp.status_code == 200

    # Now GET should show notification_sent=True
    resp2 = await async_client.get(
        f"/api/alerts/{alert.id}",
        cookies=cookies,
    )
    assert resp2.status_code == 200
    data = resp2.json()
    assert data["notification_sent"] is True
