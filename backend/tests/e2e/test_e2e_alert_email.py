"""E2E tests verifying the old automated alert email system was removed.

The automated alert email service (alert_email_service) and its dispatch function
(_dispatch_alert_email in monitor_service) have been removed. Email notifications
are now sent manually via POST /api/alerts/{id}/notify.
"""
import pytest
from unittest.mock import patch, MagicMock

from app.models.alert import AlertSeverity, AlertStatus


async def test_critical_alert_does_not_auto_send_email(
    active_client, alert_factory, test_engine
):
    """Verify that creating a CRITICAL alert does NOT trigger automated email.

    The old system would schedule a Celery task via _dispatch_alert_email when a
    CRITICAL alert was created. That path no longer exists.
    """
    from sqlalchemy.ext.asyncio import async_sessionmaker, AsyncSession
    from sqlalchemy import select
    from app.models.email_log import EmailLog

    alert = await alert_factory(
        client_id=active_client["id"],
        severity=AlertSeverity.CRITICAL,
        alert_type="uptime_down",
        title="Endpoint fora do ar ha 15 minutos",
        description="O endpoint https://e2eteste.com.br/health nao responde.",
        recommended_action="Verificar o servidor de aplicacao.",
    )
    assert alert.id is not None
    assert alert.severity == AlertSeverity.CRITICAL

    # No email_log entries should have been created automatically
    session_factory = async_sessionmaker(
        test_engine, class_=AsyncSession, expire_on_commit=False
    )
    async with session_factory() as session:
        result = await session.execute(
            select(EmailLog).where(EmailLog.alert_id == alert.id)
        )
        logs = result.scalars().all()
        assert len(logs) == 0, (
            "Creating a CRITICAL alert should not auto-create email_log entries"
        )


async def test_monitor_service_has_no_dispatch_email():
    """Verify _dispatch_alert_email was removed from monitor_service."""
    import app.services.monitor_service as ms

    assert not hasattr(ms, "_dispatch_alert_email"), (
        "_dispatch_alert_email should have been removed from monitor_service"
    )


async def test_alert_email_service_module_removed():
    """Verify the old alert_email_service module no longer exists."""
    import importlib

    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("app.services.alert_email_service")
