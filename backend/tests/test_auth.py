import pytest

# Phase 18 Plan 18-07 Task 5 (D-07): the bcrypt POST /api/auth/login endpoint
# was removed in favour of supabase.auth.signInWithPassword() on the frontend.
# Every test in this module exercises that endpoint and is therefore retired.
# A future plan should rewrite admin-auth tests against the Supabase JWT +
# require_admin_aal2 pipeline (see backend/app/api/deps.py).
pytestmark = pytest.mark.skip(
    reason="Phase 18 D-07: bcrypt login removed; rewrite against Supabase Auth"
)


async def test_login_success(async_client, auth_helper):
    """AUTH-01: Login with valid credentials returns session cookie."""
    response = await async_client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": auth_helper["password"]},
    )
    assert response.status_code == 200
    assert "session_token" in response.cookies


async def test_login_wrong_password(async_client, auth_helper):
    """AUTH-01: Login with wrong password returns 401."""
    response = await async_client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": "WrongPassword123!"},
    )
    assert response.status_code == 401


async def test_login_rate_limit(async_client, auth_helper):
    """AUTH-01: Rate limiting blocks after 10 failed login attempts (10/15min)."""
    for _ in range(10):
        await async_client.post(
            "/api/auth/login",
            json={"email": auth_helper["email"], "password": "wrong"},
        )

    response = await async_client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": "wrong"},
    )
    assert response.status_code == 429


async def test_session_persistence(async_client, auth_helper):
    """AUTH-02: Session persists across requests with valid cookie."""
    # Login first
    login_response = await async_client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": auth_helper["password"]},
    )
    assert login_response.status_code == 200

    # Use session cookie to access protected endpoint
    cookies = login_response.cookies
    response = await async_client.get("/api/auth/me", cookies=cookies)
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == auth_helper["email"]
    assert data["name"] == auth_helper["name"]


async def test_logout(async_client, auth_helper):
    """AUTH-03: Logout clears session, subsequent request returns 401."""
    # Login
    login_response = await async_client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": auth_helper["password"]},
    )
    cookies = login_response.cookies

    # Logout
    logout_response = await async_client.delete("/api/auth/session", cookies=cookies)
    assert logout_response.status_code == 200

    # Verify session is invalidated
    me_response = await async_client.get("/api/auth/me", cookies=cookies)
    assert me_response.status_code == 401
