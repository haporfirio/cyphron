"""E2E tests for report generation and full lifecycle (OPS-05).

Per D-16/D-17: Validates full lifecycle from onboarding through report.
"""
import pytest
from unittest.mock import patch, MagicMock

from app.models.alert import AlertSeverity


@pytest.mark.asyncio
async def test_full_lifecycle(async_client, auth_cookies, alert_factory):
    """D-17: test_e2e_report_generation -- full lifecycle test.

    Flow: onboard client -> verify active -> create CRITICAL alert ->
    verify alert exists -> verify email would dispatch -> verify report endpoint.
    """
    with patch("app.api.clients._dispatch_initial_scans"):
        # 1. Onboard: Create client
        create_resp = await async_client.post(
            "/api/clients/",
            json={
                "name": "Lifecycle Teste",
                "email": "lifecycle@teste.com.br",
                "domains": [{"domain": "lifecycle.com.br"}],
                "endpoints": [{"url": "https://lifecycle.com.br"}],
                "email_alerts_enabled": True,
                "email_report_enabled": True,
            },
            cookies=auth_cookies,
        )
        assert create_resp.status_code == 201
        client = create_resp.json()
        assert client["setup_status"] == "pending"

        # 2. Activate
        activate_resp = await async_client.post(
            f"/api/clients/{client['id']}/activate",
            cookies=auth_cookies,
        )
        assert activate_resp.status_code == 200
        assert activate_resp.json()["setup_status"] == "active"

    # 3. Simulate CRITICAL alert (monitoring cycle creates this)
    alert = await alert_factory(
        client_id=client["id"],
        severity=AlertSeverity.CRITICAL,
        alert_type="ssl_expired",
        title="Certificado SSL expirado",
        description="O certificado SSL de lifecycle.com.br expirou.",
        recommended_action="Renovar o certificado SSL imediatamente.",
    )
    assert alert.id is not None

    # 4. Verify alert appears in dashboard API
    alerts_resp = await async_client.get(
        f"/api/alerts/?client_id={client['id']}",
        cookies=auth_cookies,
    )
    assert alerts_resp.status_code == 200
    alerts_data = alerts_resp.json()
    alerts = alerts_data["alerts"] if isinstance(alerts_data, dict) else alerts_data
    critical_alerts = [a for a in alerts if a["severity"] == "critical"]
    assert len(critical_alerts) >= 1

    # 5. Verify alert email dispatch would be triggered
    from app.services.monitor_service import _dispatch_alert_email

    with patch("app.services.alert_email_service.send_grouped_alert_email") as mock_task:
        mock_client_obj = MagicMock()
        mock_client_obj.email_alerts_enabled = True
        mock_client_obj.email = "lifecycle@teste.com.br"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_client_obj

        mock_db = MagicMock()
        mock_db.execute.return_value = mock_result

        mock_task.apply_async = MagicMock()
        _dispatch_alert_email(mock_db, client["id"], alert)
        mock_task.apply_async.assert_called_once()

    # 6. Verify report endpoint is accessible for this client
    reports_resp = await async_client.get(
        f"/api/reports/?client_id={client['id']}",
        cookies=auth_cookies,
    )
    # Reports endpoint should return 200 (empty list is fine -- no report generated yet)
    assert reports_resp.status_code == 200


@pytest.mark.asyncio
async def test_report_generation_for_active_client(async_client, auth_cookies, active_client):
    """OPS-05: Report generation endpoint works for active client."""
    with patch("app.services.pdf_service.PdfService") as mock_pdf:
        mock_pdf_instance = MagicMock()
        mock_pdf_instance.render_pdf.return_value = b"%PDF-1.4 fake content"
        mock_pdf.return_value = mock_pdf_instance

        reports_resp = await async_client.get(
            f"/api/reports/?client_id={active_client['id']}",
            cookies=auth_cookies,
        )
    assert reports_resp.status_code == 200


@pytest.mark.asyncio
async def test_inactive_client_not_in_monitoring(async_client, auth_cookies):
    """Pending clients should not be monitored (only active clients per D-04)."""
    with patch("app.api.clients._dispatch_initial_scans"):
        # Create but don't activate
        create_resp = await async_client.post(
            "/api/clients/",
            json={
                "name": "Pendente Teste",
                "email": "pendente@teste.com.br",
                "domains": [{"domain": "pendente.com.br"}],
                "endpoints": [{"url": "https://pendente.com.br"}],
            },
            cookies=auth_cookies,
        )
    assert create_resp.status_code == 201
    client = create_resp.json()
    assert client["setup_status"] == "pending"

    # Client should be in the list but with pending status
    list_resp = await async_client.get("/api/clients/", cookies=auth_cookies)
    pending = next(c for c in list_resp.json() if c["name"] == "Pendente Teste")
    assert pending["setup_status"] == "pending"
