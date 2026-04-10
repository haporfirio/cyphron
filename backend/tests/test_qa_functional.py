"""Phase 13 QA Functional: smoke tests for all critical routes.

Verifies that no route returns 500 in normal flow.
Uses async_client and auth_helper from conftest.py.

Route coverage:
  - Health endpoints (public)
  - Operator auth (login, me, logout, change-password)
  - Operator dashboard, clients, settings
  - Admin panel (metrics, clients, plans, system-health)
  - Client API auth boundary (unauthenticated returns 401/403, not 500)
"""


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

async def _login(client, auth_helper) -> dict:
    """Login operator and return cookies dict."""
    resp = await client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": auth_helper["password"]},
    )
    assert resp.status_code == 200, f"Login failed: {resp.status_code}"
    return resp.cookies


# ---------------------------------------------------------------------------
# Public / Health endpoints
# ---------------------------------------------------------------------------

async def test_health_root(async_client):
    """QA-SYS-01: Root health endpoint returns 200."""
    resp = await async_client.get("/")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"


async def test_health_dedicated(async_client):
    """QA-SYS-02: Dedicated /health endpoint returns 200."""
    resp = await async_client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"


# ---------------------------------------------------------------------------
# Operator Auth flow
# ---------------------------------------------------------------------------

async def test_operator_login(async_client, auth_helper):
    """QA-OP-01: Operator can login and receives session cookie."""
    resp = await async_client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": auth_helper["password"]},
    )
    assert resp.status_code == 200
    assert "session_token" in resp.cookies


async def test_operator_me(async_client, auth_helper):
    """QA-OP-02: Operator /me returns profile after login."""
    cookies = await _login(async_client, auth_helper)
    resp = await async_client.get("/api/auth/me", cookies=cookies)
    assert resp.status_code == 200
    data = resp.json()
    assert data["email"] == auth_helper["email"]


async def test_operator_logout(async_client, auth_helper):
    """QA-OP-03: Operator can logout via DELETE /api/auth/session."""
    cookies = await _login(async_client, auth_helper)
    resp = await async_client.delete("/api/auth/session", cookies=cookies)
    assert resp.status_code == 200


# ---------------------------------------------------------------------------
# Operator Dashboard / Clients / Settings
# ---------------------------------------------------------------------------

async def test_operator_dashboard(async_client, auth_helper, sample_client):
    """QA-OP-04: Operator dashboard returns 200 with clients data."""
    cookies = await _login(async_client, auth_helper)
    resp = await async_client.get("/api/dashboard/", cookies=cookies)
    assert resp.status_code == 200
    data = resp.json()
    assert "clients" in data


async def test_operator_clients_list(async_client, auth_helper, sample_client):
    """QA-OP-05: Operator clients list returns 200."""
    cookies = await _login(async_client, auth_helper)
    resp = await async_client.get("/api/clients/", cookies=cookies)
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) >= 1


async def test_operator_settings(async_client, auth_helper):
    """QA-OP-06: Operator settings returns 200."""
    cookies = await _login(async_client, auth_helper)
    resp = await async_client.get("/api/settings/", cookies=cookies)
    assert resp.status_code == 200


async def test_operator_alerts_list(async_client, auth_helper, sample_alerts):
    """QA-OP-07: Operator alerts list returns 200."""
    cookies = await _login(async_client, auth_helper)
    resp = await async_client.get("/api/alerts/", cookies=cookies)
    assert resp.status_code == 200
    data = resp.json()
    assert "alerts" in data


async def test_operator_alerts_summary(async_client, auth_helper, sample_alerts):
    """QA-OP-08: Operator alerts summary returns 200."""
    cookies = await _login(async_client, auth_helper)
    resp = await async_client.get("/api/alerts/summary", cookies=cookies)
    assert resp.status_code == 200


# ---------------------------------------------------------------------------
# Admin panel endpoints
# ---------------------------------------------------------------------------

async def test_admin_metrics(async_client, auth_helper):
    """QA-ADMIN-01: Admin metrics returns 200."""
    cookies = await _login(async_client, auth_helper)
    resp = await async_client.get("/api/admin/metrics/", cookies=cookies)
    assert resp.status_code == 200


async def test_admin_clients(async_client, auth_helper):
    """QA-ADMIN-02: Admin clients list returns 200."""
    cookies = await _login(async_client, auth_helper)
    resp = await async_client.get("/api/admin/clients/", cookies=cookies)
    assert resp.status_code == 200


async def test_admin_plans(async_client, auth_helper):
    """QA-ADMIN-03: Admin plans list returns 200."""
    cookies = await _login(async_client, auth_helper)
    resp = await async_client.get("/api/admin/plans/", cookies=cookies)
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)


async def test_admin_system_health(async_client, auth_helper):
    """QA-ADMIN-04: Admin system health returns 200."""
    cookies = await _login(async_client, auth_helper)
    resp = await async_client.get("/api/admin/system-health/", cookies=cookies)
    assert resp.status_code == 200


# ---------------------------------------------------------------------------
# Unauthenticated access returns 401, NOT 500
# ---------------------------------------------------------------------------

async def test_unauth_dashboard_returns_401(async_client):
    """QA-SEC-01: Dashboard without auth returns 401."""
    resp = await async_client.get("/api/dashboard/")
    assert resp.status_code == 401


async def test_unauth_clients_returns_401(async_client):
    """QA-SEC-02: Clients list without auth returns 401."""
    resp = await async_client.get("/api/clients/")
    assert resp.status_code == 401


async def test_unauth_settings_returns_401(async_client):
    """QA-SEC-03: Settings without auth returns 401."""
    resp = await async_client.get("/api/settings/")
    assert resp.status_code == 401


async def test_unauth_admin_metrics_returns_401(async_client):
    """QA-SEC-04: Admin metrics without auth returns 401."""
    resp = await async_client.get("/api/admin/metrics/")
    assert resp.status_code == 401


async def test_unauth_admin_plans_returns_401(async_client):
    """QA-SEC-05: Admin plans without auth returns 401."""
    resp = await async_client.get("/api/admin/plans/")
    assert resp.status_code == 401


async def test_unauth_alerts_returns_401(async_client):
    """QA-SEC-06: Alerts without auth returns 401."""
    resp = await async_client.get("/api/alerts/")
    assert resp.status_code == 401


# ---------------------------------------------------------------------------
# Client API without Supabase JWT - no 500
# ---------------------------------------------------------------------------

async def test_client_dashboard_no_jwt(async_client):
    """QA-CLIENT-01: Client dashboard without JWT returns 401/403 (not 500)."""
    resp = await async_client.get("/api/client/dashboard/overview")
    assert resp.status_code in (401, 403), f"Expected 401/403, got {resp.status_code}"


async def test_client_alerts_no_jwt(async_client):
    """QA-CLIENT-02: Client alerts without JWT returns 401/403 (not 500)."""
    resp = await async_client.get("/api/client/alerts")
    assert resp.status_code in (401, 403), f"Expected 401/403, got {resp.status_code}"


async def test_client_reports_no_jwt(async_client):
    """QA-CLIENT-03: Client reports without JWT returns 401/403 (not 500)."""
    resp = await async_client.get("/api/client/reports")
    assert resp.status_code in (401, 403), f"Expected 401/403, got {resp.status_code}"


async def test_client_lgpd_no_jwt(async_client):
    """QA-CLIENT-04: Client LGPD without JWT returns 401/403 (not 500)."""
    resp = await async_client.get("/api/client/lgpd")
    assert resp.status_code in (401, 403), f"Expected 401/403, got {resp.status_code}"


async def test_client_settings_no_jwt(async_client):
    """QA-CLIENT-05: Client settings without JWT returns 401/403 (not 500)."""
    resp = await async_client.get("/api/client/settings/profile")
    assert resp.status_code in (401, 403), f"Expected 401/403, got {resp.status_code}"


async def test_client_ai_summaries_no_jwt(async_client):
    """QA-CLIENT-06: Client AI summaries without JWT returns 401/403 (not 500)."""
    resp = await async_client.get("/api/client/ai-summaries/daily")
    assert resp.status_code in (401, 403), f"Expected 401/403, got {resp.status_code}"


# ---------------------------------------------------------------------------
# Operator cookie does NOT access client API (auth boundary)
# ---------------------------------------------------------------------------

async def test_operator_cookie_rejected_by_client_api(async_client, auth_helper):
    """QA-BOUNDARY-01: Operator session cookie cannot access client API."""
    cookies = await _login(async_client, auth_helper)
    resp = await async_client.get("/api/client/dashboard/overview", cookies=cookies)
    # Client API expects Bearer JWT, not session cookie
    assert resp.status_code in (401, 403), f"Expected 401/403, got {resp.status_code}"


# ---------------------------------------------------------------------------
# No route returns 500 for invalid input (robustness)
# ---------------------------------------------------------------------------

async def test_login_empty_body_no_500(async_client):
    """QA-ROBUST-01: Login with empty body returns 422, not 500."""
    resp = await async_client.post("/api/auth/login", json={})
    assert resp.status_code == 422


async def test_login_invalid_json_no_500(async_client):
    """QA-ROBUST-02: Login with invalid JSON returns 422, not 500."""
    resp = await async_client.post(
        "/api/auth/login",
        content=b"not-json",
        headers={"Content-Type": "application/json"},
    )
    assert resp.status_code == 422
