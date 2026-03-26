"""Tests for security headers on HTTP responses (HARD-01)."""


async def test_security_headers_present(async_client):
    """HARD-01: Every response includes X-Frame-Options, X-Content-Type-Options, and CSP."""
    response = await async_client.get("/")
    assert response.status_code == 200

    assert response.headers.get("x-frame-options") == "DENY"
    assert response.headers.get("x-content-type-options") == "nosniff"
    assert "content-security-policy" in response.headers

    csp = response.headers["content-security-policy"]
    assert "default-src" in csp
    assert "'unsafe-inline'" in csp  # Required for shadcn/Radix style-src
    assert "frame-ancestors 'none'" in csp


async def test_security_headers_on_api_endpoint(async_client, auth_helper):
    """HARD-01: Security headers present on authenticated API responses too."""
    # Login
    login_resp = await async_client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": auth_helper["password"]},
    )
    cookies = login_resp.cookies

    response = await async_client.get("/api/auth/me", cookies=cookies)
    assert response.headers.get("x-frame-options") == "DENY"
    assert response.headers.get("x-content-type-options") == "nosniff"
    assert "content-security-policy" in response.headers


async def test_no_hsts_on_localhost(async_client):
    """Pitfall 6: HSTS should NOT be set on localhost to avoid breaking dev."""
    response = await async_client.get("/")
    # In test mode, BACKEND_URL is http://localhost:8000, so no HSTS
    assert "strict-transport-security" not in response.headers
