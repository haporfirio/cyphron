async def test_dashboard_clients(async_client, auth_helper, sample_client, sample_alerts):
    """DASH-01: Dashboard endpoint returns clients with live health status indicators."""
    # Login first
    login_response = await async_client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": auth_helper["password"]},
    )
    cookies = login_response.cookies

    response = await async_client.get("/api/dashboard/", cookies=cookies)
    assert response.status_code == 200
    data = response.json()
    assert "clients" in data
    assert isinstance(data["clients"], list)
    assert len(data["clients"]) >= 1

    client_data = data["clients"][0]
    assert "name" in client_data
    assert "health_status" in client_data

    # Verify all 4 indicators exist with status and label fields
    health = client_data["health_status"]
    for indicator_name in ["Uptime", "SSL", "CVE", "Blacklist"]:
        assert indicator_name in health
        assert "status" in health[indicator_name]
        assert "label" in health[indicator_name]
        assert health[indicator_name]["status"] in ("ok", "warn", "crit", "pending")

    # CVE is Phase 3 -- always pending for now
    assert health["CVE"]["status"] == "pending"
    assert health["CVE"]["label"] == "Aguardando"

    # Without monitor results, uptime/ssl/blacklist should be pending
    assert health["Uptime"]["status"] == "pending"
    assert health["SSL"]["status"] == "pending"
    assert health["Blacklist"]["status"] == "pending"

    # Verify sparkline key exists (empty list if no uptime data)
    assert "sparkline" in client_data
    assert isinstance(client_data["sparkline"], list)

    # Verify alert summary exists
    assert "alert_summary" in client_data
    assert "recent_alerts" in client_data
