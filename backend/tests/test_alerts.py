import pytest


@pytest.mark.skip(reason="API not implemented yet")
async def test_list_alerts(async_client, auth_helper, sample_alerts):
    """DASH-03: List alerts returns alert data with severity, status, and client info."""
    # Login first
    login_response = await async_client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": auth_helper["password"]},
    )
    cookies = login_response.cookies

    response = await async_client.get("/api/alerts", cookies=cookies)
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 3

    # Verify alert structure
    alert = data[0]
    assert "severity" in alert
    assert "status" in alert
    assert "title" in alert
    assert "client_id" in alert


@pytest.mark.skip(reason="API not implemented yet")
async def test_mark_alert_read(async_client, auth_helper, sample_alerts):
    """DASH-03: Mark alert as read sets read_at timestamp."""
    # Login first
    login_response = await async_client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": auth_helper["password"]},
    )
    cookies = login_response.cookies

    # Find the critical unread alert
    unread_alert = sample_alerts[0]  # CRITICAL alert, UNREAD

    response = await async_client.patch(
        f"/api/alerts/{unread_alert.id}",
        json={"status": "read"},
        cookies=cookies,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "read"
    assert data["read_at"] is not None


@pytest.mark.skip(reason="API not implemented yet")
async def test_filter_alerts(async_client, auth_helper, sample_client, sample_alerts):
    """DASH-04: Filter alerts by client and severity returns filtered results."""
    # Login first
    login_response = await async_client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": auth_helper["password"]},
    )
    cookies = login_response.cookies

    # Filter by client and severity
    response = await async_client.get(
        f"/api/alerts?client_id={sample_client.id}&severity=critical",
        cookies=cookies,
    )
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    for alert in data:
        assert alert["severity"] == "critical"
        assert alert["client_id"] == sample_client.id
