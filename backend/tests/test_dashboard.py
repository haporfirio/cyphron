import pytest


@pytest.mark.skip(reason="API not implemented yet")
async def test_dashboard_clients(async_client, auth_helper, sample_client, sample_alerts):
    """DASH-01: Dashboard endpoint returns clients with status indicators."""
    # Login first
    login_response = await async_client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": auth_helper["password"]},
    )
    cookies = login_response.cookies

    response = await async_client.get("/api/dashboard", cookies=cookies)
    assert response.status_code == 200
    data = response.json()
    assert "clients" in data
    assert isinstance(data["clients"], list)
    assert len(data["clients"]) >= 1

    client_data = data["clients"][0]
    assert "name" in client_data
    assert "status" in client_data or "indicators" in client_data
