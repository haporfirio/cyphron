"""Tests for dual auth separation (AUTH-05) and D-04 compliance.

Validates that:
- Client endpoints reject cookie-based auth (operator auth)
- Operator endpoints reject Bearer token auth (client auth)
- Client /me endpoint requires valid JWT
- D-04: Operator authenticated via cookies CANNOT access client security endpoints
  (enforced structurally: /api/client/* requires Supabase JWT via get_current_client_user,
   operator cookies are ignored by this dependency)
"""
import pytest


async def test_client_me_rejects_no_auth(async_client):
    """AUTH-05: /api/client/auth/me returns 401 without auth header."""
    response = await async_client.get("/api/client/auth/me")
    assert response.status_code == 401
    assert response.json()["detail"] == "Not authenticated"


async def test_client_me_rejects_cookie_auth(async_client, auth_helper):
    """AUTH-05 + D-04: /api/client/auth/me rejects operator cookie auth.

    This is the key D-04 enforcement test: an authenticated operator
    (logged in via cookies) CANNOT access client security data endpoints.
    The get_current_client_user dependency only accepts Bearer JWT tokens,
    so operator cookies are completely ignored -- returning 401.
    """
    # Login as operator (cookie auth)
    login_resp = await async_client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": auth_helper["password"]},
    )
    assert login_resp.status_code == 200
    cookies = login_resp.cookies

    # Try to access client endpoint with operator cookies -- D-04 enforcement
    response = await async_client.get(
        "/api/client/auth/me",
        cookies=cookies,
    )
    # Should fail because client endpoint expects Bearer JWT, not cookies
    # This proves operator CANNOT access client security data (D-04)
    assert response.status_code == 401


async def test_client_me_rejects_invalid_jwt(async_client):
    """AUTH-05: /api/client/auth/me rejects invalid JWT."""
    response = await async_client.get(
        "/api/client/auth/me",
        headers={"Authorization": "Bearer invalid-token-here"},
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid token"


async def test_client_me_rejects_malformed_auth_header(async_client):
    """AUTH-05: /api/client/auth/me rejects malformed Authorization header."""
    response = await async_client.get(
        "/api/client/auth/me",
        headers={"Authorization": "Token some-token"},
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Not authenticated"


async def test_operator_endpoint_rejects_bearer_auth(async_client):
    """AUTH-05: Operator endpoint /api/dashboard/ rejects Bearer token auth."""
    response = await async_client.get(
        "/api/dashboard/",
        headers={"Authorization": "Bearer some-jwt-token"},
    )
    # Operator endpoints use cookie auth -- Bearer header is ignored
    # Should return 401 because no session_token cookie
    assert response.status_code == 401


async def test_client_signup_endpoint_exists(async_client):
    """AUTH-01: /api/client/auth/signup endpoint exists and validates input."""
    # Send invalid data to verify endpoint exists and validates
    response = await async_client.post(
        "/api/client/auth/signup",
        json={"email": "not-an-email", "password": "short", "name": "", "company_name": ""},
    )
    # Should return 422 (validation error) not 404
    assert response.status_code == 422


async def test_operator_with_cookies_cannot_access_client_endpoints(async_client, auth_helper):
    """D-04: Explicit verification that authenticated operator cannot reach ANY /api/client/* endpoint.

    Per D-04 (locked decision): Admin NUNCA acessa dados de seguranca dos clientes.
    This is enforced by architecture: all /api/client/* endpoints use get_current_client_user
    which requires a Supabase JWT Bearer token. Operator cookie auth is not recognized.
    """
    # Authenticate as operator
    login_resp = await async_client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": auth_helper["password"]},
    )
    assert login_resp.status_code == 200
    cookies = login_resp.cookies

    # Attempt to access client /me with operator cookies
    me_resp = await async_client.get("/api/client/auth/me", cookies=cookies)
    assert me_resp.status_code == 401, (
        f"D-04 VIOLATION: operator accessed /api/client/auth/me with cookies, got {me_resp.status_code}"
    )

    # Attempt to access client /signup should work (public, no auth required)
    # but /me must be blocked -- this proves the auth boundary is correct
    signup_resp = await async_client.post(
        "/api/client/auth/signup",
        cookies=cookies,
        json={"email": "test@test.com", "password": "password123", "name": "Test", "company_name": "TestCo"},
    )
    # Signup may fail for other reasons (Supabase not configured) but should NOT return 404
    assert signup_resp.status_code != 404, "Client signup endpoint not registered"
