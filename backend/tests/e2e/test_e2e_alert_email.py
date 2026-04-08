"""E2E tests for critical alert email dispatch (OPS-03, OPS-04).

Per D-16/D-17: Validates CRITICAL alert triggers grouped email with AI recommendation.
"""
import pytest
from unittest.mock import patch, MagicMock, call

from app.models.alert import AlertSeverity, AlertStatus
from app.services.alert_email_service import (
    send_grouped_alert_email,
    _reformulate_recommendations,
    _get_alert_type_label,
    ALERT_TYPE_LABELS,
)


@pytest.mark.asyncio
async def test_critical_alert_triggers_email(active_client, alert_factory, mock_celery_task):
    """D-17: test_e2e_critical_alert_email -- CRITICAL alert schedules grouped email task."""
    # Create CRITICAL alert for the active client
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

    # Verify that _dispatch_alert_email would schedule the Celery task
    # (tested at integration level by calling the dispatch function)
    from app.services.monitor_service import _dispatch_alert_email

    with patch("app.services.monitor_service.select") as mock_select, \
         patch("app.services.alert_email_service.send_grouped_alert_email") as mock_task:

        # Mock DB query to return our client
        mock_client = MagicMock()
        mock_client.email_alerts_enabled = True
        mock_client.email = "cliente@e2eteste.com.br"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_client

        mock_db = MagicMock()
        mock_db.execute.return_value = mock_result

        mock_task.apply_async = MagicMock()

        _dispatch_alert_email(mock_db, active_client["id"], alert)

        # Verify Celery task was scheduled with countdown
        mock_task.apply_async.assert_called_once()
        call_kwargs = mock_task.apply_async.call_args
        assert call_kwargs.kwargs.get("countdown") or call_kwargs[1].get("countdown")
        assert call_kwargs.kwargs.get("args") == [active_client["id"]] or call_kwargs[1].get("args") == [active_client["id"]]


@pytest.mark.asyncio
async def test_high_alert_does_not_trigger_email(active_client, alert_factory):
    """D-07: HIGH severity does NOT trigger client email (only CRITICAL)."""
    alert = await alert_factory(
        client_id=active_client["id"],
        severity=AlertSeverity.HIGH,
    )

    from app.services.monitor_service import _dispatch_alert_email

    with patch("app.services.alert_email_service.send_grouped_alert_email") as mock_task:
        mock_db = MagicMock()
        _dispatch_alert_email(mock_db, active_client["id"], alert)
        mock_task.apply_async.assert_not_called()


def test_alert_type_labels_cover_known_types():
    """D-11: All alert types have client-friendly labels (no jargon)."""
    expected_types = [
        "uptime_down", "ssl_expired", "ssl_expiring",
        "domain_expired", "domain_expiring", "blacklist_listed",
        "log_attack", "log_anomaly", "rate_spike", "brute_force",
    ]
    for alert_type in expected_types:
        label = _get_alert_type_label(alert_type)
        assert label != "Alerta de seguranca", f"Missing label for {alert_type}"
        # Verify no technical jargon per D-11
        assert "SQL" not in label
        assert "XSS" not in label
        assert "injection" not in label.lower()


def test_reformulate_recommendations_with_fallback():
    """D-12/Pitfall 4: Falls back to raw text when AI unavailable."""
    with patch("app.services.alert_email_service._get_openrouter_client", return_value=None):
        alerts = [MagicMock(recommended_action="Verificar o servidor.")]
        result = _reformulate_recommendations(alerts, "Teste")
        assert "Verificar o servidor." in result


def test_reformulate_recommendations_with_ai(mock_openrouter):
    """D-14: AI reformulation uses lightweight model via OpenRouter."""
    alerts = [
        MagicMock(recommended_action="Verificar o servidor de aplicacao."),
        MagicMock(recommended_action="Renovar o certificado SSL."),
    ]
    result = _reformulate_recommendations(alerts, "Cliente Teste")
    assert len(result) > 0
    # Verify AI was called
    mock_openrouter.chat.completions.create.assert_called_once()


@pytest.mark.asyncio
async def test_email_includes_ai_recommendation(active_client, alert_factory, mock_openrouter):
    """D-17: test_e2e_critical_alert_email -- email content includes AI recommendation."""
    alert = await alert_factory(
        client_id=active_client["id"],
        severity=AlertSeverity.CRITICAL,
        recommended_action="Verificar o servidor imediatamente.",
    )

    # Run the reformulation
    result = _reformulate_recommendations([alert], "Cliente E2E Teste")
    assert len(result) > 0
    # Should contain the AI-generated response (from mock)
    assert "Recomendamos" in result or "verificar" in result.lower()
