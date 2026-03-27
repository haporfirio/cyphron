"""E2E tests for client onboarding wizard flow (OPS-01, OPS-02).

Per D-16/D-17: Validates wizard API flow end-to-end.
"""
import pytest
from unittest.mock import patch, MagicMock


@pytest.mark.asyncio
async def test_wizard_creates_active_client(async_client, auth_cookies):
    """D-17: test_e2e_onboarding -- create client via wizard API, confirm setup_status=active."""
    # Step 1+2: Create client with name, email, domains, endpoints
    create_resp = await async_client.post(
        "/api/clients/",
        json={
            "name": "Onboarding Teste",
            "email": "teste@onboarding.com.br",
            "domains": [{"domain": "onboarding.com.br"}],
            "endpoints": [{"url": "https://onboarding.com.br/health"}],
            "email_alerts_enabled": True,
            "email_report_enabled": False,
        },
        cookies=auth_cookies,
    )
    assert create_resp.status_code == 201
    client = create_resp.json()
    assert client["name"] == "Onboarding Teste"
    assert client["email"] == "teste@onboarding.com.br"
    assert client["setup_status"] == "pending"

    # Step 3: Activate client (D-04)
    with patch("app.api.clients._dispatch_initial_scans"):
        activate_resp = await async_client.post(
            f"/api/clients/{client['id']}/activate",
            cookies=auth_cookies,
        )
    assert activate_resp.status_code == 200
    assert activate_resp.json()["setup_status"] == "active"

    # Verify client is now active in the list
    list_resp = await async_client.get("/api/clients/", cookies=auth_cookies)
    assert list_resp.status_code == 200
    clients = list_resp.json()
    active_client = next(c for c in clients if c["name"] == "Onboarding Teste")
    assert active_client["setup_status"] == "active"


@pytest.mark.asyncio
async def test_wizard_validates_endpoint(async_client, auth_cookies):
    """D-17: test_e2e_onboarding -- validate endpoint accessibility via API (OPS-02)."""
    # Mock httpx to simulate reachable endpoint
    mock_response = MagicMock()
    mock_response.status_code = 200

    with patch("app.api.clients.httpx.AsyncClient") as mock_httpx:
        mock_client_instance = MagicMock()
        mock_client_instance.__aenter__ = MagicMock(return_value=mock_client_instance)
        mock_client_instance.__aexit__ = MagicMock(return_value=False)
        mock_client_instance.get = MagicMock(return_value=mock_response)
        mock_httpx.return_value = mock_client_instance

        resp = await async_client.post(
            "/api/clients/validate-endpoint",
            json={"url": "https://example.com/health"},
            cookies=auth_cookies,
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["reachable"] is True
    assert data["status_code"] == 200


@pytest.mark.asyncio
async def test_wizard_rejects_unreachable_endpoint(async_client, auth_cookies):
    """OPS-02: Unreachable endpoint returns reachable=false with error."""
    import httpx as httpx_lib

    with patch("app.api.clients.httpx.AsyncClient") as mock_httpx:
        mock_client_instance = MagicMock()
        mock_client_instance.__aenter__ = MagicMock(return_value=mock_client_instance)
        mock_client_instance.__aexit__ = MagicMock(return_value=False)
        mock_client_instance.get = MagicMock(side_effect=httpx_lib.ConnectError("Connection refused"))
        mock_httpx.return_value = mock_client_instance

        resp = await async_client.post(
            "/api/clients/validate-endpoint",
            json={"url": "https://unreachable.example.com"},
            cookies=auth_cookies,
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["reachable"] is False
    assert data["error"] is not None


@pytest.mark.asyncio
async def test_activate_rejects_already_active(async_client, auth_cookies, active_client):
    """D-04: Activating an already-active client returns 409."""
    resp = await async_client.post(
        f"/api/clients/{active_client['id']}/activate",
        cookies=auth_cookies,
    )
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_wizard_email_alerts_persisted(async_client, auth_cookies):
    """OPS-01: email_alerts_enabled and email_report_enabled are persisted on creation."""
    create_resp = await async_client.post(
        "/api/clients/",
        json={
            "name": "Email Toggle Teste",
            "email": "toggle@teste.com.br",
            "domains": [{"domain": "toggle.com.br"}],
            "endpoints": [{"url": "https://toggle.com.br"}],
            "email_alerts_enabled": True,
            "email_report_enabled": True,
        },
        cookies=auth_cookies,
    )
    assert create_resp.status_code == 201
    client = create_resp.json()

    # Fetch full client and verify toggles
    detail_resp = await async_client.get(
        f"/api/clients/{client['id']}",
        cookies=auth_cookies,
    )
    assert detail_resp.status_code == 200
    detail = detail_resp.json()
    assert detail["email_alerts_enabled"] is True
    assert detail["email_report_enabled"] is True
