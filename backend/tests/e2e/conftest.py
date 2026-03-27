"""E2E test fixtures for Phase 8 integration tests.

Inherits base fixtures from tests/conftest.py (test_engine, async_client, auth_helper).
Adds E2E-specific fixtures: authenticated cookies, alert factories, email mocks.
"""
import datetime
from unittest.mock import patch, MagicMock, AsyncMock

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, AsyncSession

from app.models import Client, Domain, Endpoint, Alert, AlertSeverity, AlertStatus


@pytest.fixture
async def auth_cookies(async_client, auth_helper):
    """Get authentication cookies by logging in. Used for all authenticated requests."""
    response = await async_client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": auth_helper["password"]},
    )
    assert response.status_code == 200, f"Login failed: {response.text}"
    return response.cookies


@pytest.fixture
async def active_client(test_engine, auth_cookies, async_client):
    """Create a fully active client through the wizard API flow.

    Uses the same API endpoints the wizard would call:
    1. POST /api/clients/ (create with pending status)
    2. POST /api/clients/{id}/activate (transition to active)
    """
    # Mock _dispatch_initial_scans for both create and activate to avoid Celery dependency
    with patch("app.api.clients._dispatch_initial_scans"):
        # Create client via API
        create_response = await async_client.post(
            "/api/clients/",
            json={
                "name": "Cliente E2E Teste",
                "email": "cliente@e2eteste.com.br",
                "domains": [{"domain": "e2eteste.com.br"}],
                "endpoints": [{"url": "https://e2eteste.com.br/health"}],
                "email_alerts_enabled": True,
                "email_report_enabled": True,
            },
            cookies=auth_cookies,
        )
        assert create_response.status_code == 201, f"Create failed: {create_response.text}"
        client_data = create_response.json()

        # Activate client
        activate_response = await async_client.post(
            f"/api/clients/{client_data['id']}/activate",
            cookies=auth_cookies,
        )
        assert activate_response.status_code == 200

    return client_data


@pytest.fixture
async def alert_factory(test_engine):
    """Factory fixture for creating alerts with custom parameters.

    Returns a callable that creates an Alert directly in the database.
    Useful for simulating CRITICAL alerts without running the full monitor pipeline.
    """
    session_factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)

    async def _create_alert(
        client_id: int,
        severity: AlertSeverity = AlertSeverity.CRITICAL,
        alert_type: str = "uptime_down",
        title: str = "Endpoint fora do ar",
        description: str = "O endpoint https://e2eteste.com.br/health retornou 503.",
        recommended_action: str = "Verificar o servidor de aplicacao e reiniciar se necessario.",
        status: AlertStatus = AlertStatus.UNREAD,
    ) -> Alert:
        async with session_factory() as session:
            alert = Alert(
                client_id=client_id,
                severity=severity,
                status=status,
                alert_type=alert_type,
                title=title,
                description=description,
                recommended_action=recommended_action,
                technical_data={"url": "https://e2eteste.com.br/health", "status_code": 503},
            )
            session.add(alert)
            await session.commit()
            await session.refresh(alert)
        return alert

    return _create_alert


@pytest.fixture
def mock_email_send():
    """Mock email sending to avoid SMTP dependency in tests."""
    with patch("app.utils.email.FastMail") as mock_fm:
        mock_instance = MagicMock()
        mock_instance.send_message = AsyncMock(return_value=None)
        mock_fm.return_value = mock_instance
        yield mock_instance


@pytest.fixture
def mock_smtp_config():
    """Mock SMTP configuration to be 'configured' without real server."""
    with patch("app.utils.email._get_mail_config") as mock_config:
        mock_config.return_value = MagicMock()
        mock_config.return_value.TEMPLATE_FOLDER = None
        yield mock_config


@pytest.fixture
def mock_openrouter():
    """Mock OpenRouter API calls to avoid external dependency."""
    with patch("app.services.alert_email_service._get_openrouter_client") as mock_client:
        mock_ai = MagicMock()
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = (
            "Recomendamos verificar a disponibilidade do seu sistema e entrar em contato "
            "com a equipe tecnica para garantir que os servicos estejam funcionando normalmente."
        )
        mock_ai.chat.completions.create.return_value = mock_response
        mock_client.return_value = mock_ai
        yield mock_ai


@pytest.fixture
def mock_celery_task():
    """Mock Celery task dispatch to avoid Redis/broker dependency."""
    with patch("app.services.alert_email_service.send_grouped_alert_email") as mock_task:
        mock_task.apply_async = MagicMock()
        mock_task.delay = MagicMock()
        yield mock_task
