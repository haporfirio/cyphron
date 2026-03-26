"""Tests for rate limiting on sensitive endpoints (HARD-02, HARD-03)."""


async def _login(client, auth_helper) -> dict:
    """Helper to login and return cookies."""
    resp = await client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": auth_helper["password"]},
    )
    return resp.cookies


async def test_client_create_rate_limited(async_client, auth_helper):
    """HARD-03: POST /api/clients/ is rate-limited at 60/minute."""
    cookies = await _login(async_client, auth_helper)

    # Make 60 requests (should all succeed or return 4xx business errors)
    for i in range(60):
        await async_client.post(
            "/api/clients/",
            json={"name": f"RateTestClient{i}", "contact_email": f"test{i}@example.com"},
            cookies=cookies,
        )

    # 61st request should be rate limited
    response = await async_client.post(
        "/api/clients/",
        json={"name": "RateTestClient61", "contact_email": "test61@example.com"},
        cookies=cookies,
    )
    assert response.status_code == 429


async def test_alert_update_rate_limited(async_client, auth_helper, sample_alerts):
    """HARD-03: PATCH /api/alerts/{id} is rate-limited."""
    cookies = await _login(async_client, auth_helper)
    alert_id = sample_alerts[0].id

    # Exhaust rate limit
    for _ in range(60):
        await async_client.patch(
            f"/api/alerts/{alert_id}",
            json={"status": "read"},
            cookies=cookies,
        )

    response = await async_client.patch(
        f"/api/alerts/{alert_id}",
        json={"status": "read"},
        cookies=cookies,
    )
    assert response.status_code == 429


async def test_auth_rate_limit_preserved(async_client, auth_helper):
    """HARD-02: Auth rate limits are stricter than 60/min -- login is 5/15min."""
    for _ in range(5):
        await async_client.post(
            "/api/auth/login",
            json={"email": auth_helper["email"], "password": "wrong"},
        )

    response = await async_client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": "wrong"},
    )
    assert response.status_code == 429


async def test_read_endpoints_not_rate_limited(async_client, auth_helper):
    """D-08: Read endpoints should NOT be individually rate-limited."""
    cookies = await _login(async_client, auth_helper)

    # Make 65+ requests to a read endpoint -- should all succeed
    for _ in range(65):
        response = await async_client.get("/api/clients/", cookies=cookies)
        # Should be 200, not 429
        assert response.status_code == 200
