"""Phase 13 Cross-Tenant Pentest: simulated penetration test for RLS isolation.

SEC-01 SC1: "usuario A tentando acessar dados do usuario B falha em todos os cenarios"

These tests verify that:
1. All client_api endpoints reject unauthenticated requests (no JWT)
2. Operator session cookies cannot access client_api endpoints (auth boundary)
3. Client endpoints derive tenant scope from JWT only, never from request params
4. Source code patterns enforce per-tenant data access

The test infrastructure uses SQLite in-memory so Supabase JWT flows cannot be
fully simulated. Tests that require two real tenants with Supabase JWTs are
documented below with source code inspection as a substitute verification.
"""
import inspect
import os
import glob
import importlib

import pytest


# ---------------------------------------------------------------------------
# Test: Unauthenticated access rejected on all client_api endpoints
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_unauthenticated_client_api_rejected(async_client):
    """SEC-01/SC1: All client_api endpoints reject unauthenticated requests.

    No Authorization header = must get 401/403/404, never 200/data.
    """
    client_endpoints = [
        ("GET", "/api/client/dashboard/overview"),
        ("GET", "/api/client/alerts"),
        ("GET", "/api/client/reports"),
        ("GET", "/api/client/lgpd"),
        ("GET", "/api/client/ai-summaries/daily"),
        ("GET", "/api/client/ai-summaries/monthly-advisor"),
        ("GET", "/api/client/settings/profile"),
        ("GET", "/api/client/settings/notifications"),
        ("GET", "/api/client/auth/me"),
    ]
    for method, endpoint in client_endpoints:
        if method == "GET":
            resp = await async_client.get(endpoint)
        else:
            resp = await async_client.post(endpoint)
        assert resp.status_code in (401, 403, 404, 405, 422), \
            f"Endpoint {method} {endpoint} returned {resp.status_code} without auth " \
            f"(expected 401/403/404)"


@pytest.mark.asyncio
async def test_invalid_bearer_token_rejected(async_client):
    """SEC-01/SC1: Invalid/malformed JWT in Authorization header is rejected.

    Note: In test environment SUPABASE_URL is empty, so after HS256 decode fails
    the JWKS fetch also fails, resulting in 500 from the generic error handler.
    In production with valid SUPABASE_URL this returns 401. Both cases prevent
    data access -- the key invariant is that status is NOT 200.
    """
    endpoints = [
        "/api/client/dashboard/overview",
        "/api/client/alerts",
        "/api/client/reports",
    ]
    for endpoint in endpoints:
        resp = await async_client.get(
            endpoint,
            headers={"Authorization": "Bearer invalid.token.here"},
        )
        assert resp.status_code != 200, \
            f"Endpoint {endpoint} returned 200 with invalid Bearer token (data leak!)"
        assert resp.status_code in (401, 403, 500), \
            f"Endpoint {endpoint} returned unexpected {resp.status_code} with invalid token"


@pytest.mark.asyncio
async def test_operator_cookie_cannot_access_client_api(async_client, auth_helper):
    """SEC-01/SC1: Operator cookie session cannot access client_api endpoints.

    Verifies auth boundary: operator auth (cookie-based get_current_user) is a
    separate dependency from client auth (JWT-based get_current_client_user).
    An operator session token in cookies must NOT grant access to client_api.
    """
    # Login as operator (cookie session)
    login_resp = await async_client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": auth_helper["password"]},
    )
    assert login_resp.status_code == 200
    cookies = login_resp.cookies

    # Try to access client_api endpoints with operator cookie
    client_endpoints = [
        "/api/client/dashboard/overview",
        "/api/client/alerts",
        "/api/client/reports",
        "/api/client/lgpd",
        "/api/client/ai-summaries/daily",
        "/api/client/settings/profile",
        "/api/client/auth/me",
    ]
    for endpoint in client_endpoints:
        resp = await async_client.get(endpoint, cookies=cookies)
        assert resp.status_code in (401, 403, 404), \
            f"Operator cookie accessed client endpoint {endpoint} (status {resp.status_code})"


# ---------------------------------------------------------------------------
# Source code inspection: cross-tenant isolation patterns
# ---------------------------------------------------------------------------

def test_all_client_api_queries_use_client_id_from_auth():
    """SEC-01/SC1: All client_api data queries must scope by client_user.client_id.

    Source code inspection verifies that every data-fetching module in client_api
    derives client_id from the authenticated client_user, not from request params.
    """
    modules_to_check = ["dashboard", "alerts", "reports", "lgpd", "ai_summaries", "settings"]
    for module_name in modules_to_check:
        mod = importlib.import_module(f"app.api.client_api.{module_name}")
        source = inspect.getsource(mod)
        assert "get_current_client_user" in source, \
            f"client_api/{module_name}.py missing get_current_client_user dependency"
        assert "client_user.client_id" in source or "client_user.client" in source, \
            f"client_api/{module_name}.py does not use client_user for tenant scoping"


def test_client_api_auth_module_has_no_cross_tenant_data_access():
    """SEC-01/SC1: Auth module (signup, activate) must not query another tenant's data.

    The auth module handles signup (creates new tenant) and activate (invitations).
    Neither should allow accessing data from an existing tenant without proper auth.
    """
    from app.api.client_api import auth
    source = inspect.getsource(auth)
    # No raw SQL or client_id from URL
    assert "/{client_id}" not in source, \
        "client_api/auth.py exposes client_id in URL (IDOR risk)"
    # Signup creates new data, does not query existing tenant data
    # Activate uses invitation token, not client_id parameter
    assert "token" in source.lower(), \
        "Activate endpoint should use token-based validation"


def test_report_pdf_download_verifies_ownership():
    """SEC-01/SC1: PDF download must verify report.client_id == authenticated client_id.

    This is the most critical IDOR check: a client with a valid JWT must not
    be able to download another tenant's report by guessing report_id.
    """
    from app.api.client_api import reports
    source = inspect.getsource(reports)
    # Must have the ownership check
    assert "report.client_id != client_user.client_id" in source or \
           "report.client_id == client_user.client_id" in source, \
        "Reports PDF download must verify ownership (report.client_id vs client_user.client_id)"
    # Must return 404, not 403 (prevents enumeration)
    # Find the IDOR check section
    if "report.client_id != client_user.client_id" in source:
        idx = source.index("report.client_id != client_user.client_id")
        nearby = source[idx:idx + 200]
        assert "404" in nearby, \
            "IDOR check must return 404 to prevent tenant enumeration"


def test_rls_defense_in_depth_via_db_tenant():
    """SEC-01/SC1: get_db_tenant dependency sets PostgreSQL session-level tenant context.

    Even if application-level checks fail, RLS policies in PostgreSQL
    prevent cross-tenant data access. Verifies the defense-in-depth layer.
    """
    from app.api import deps
    source = inspect.getsource(deps)
    assert "get_db_tenant" in source, \
        "deps.py must provide get_db_tenant for RLS defense-in-depth"
    assert "set_config" in source, \
        "get_db_tenant must call set_config to set tenant context"
    assert "app.current_tenant" in source, \
        "get_db_tenant must use 'app.current_tenant' setting key"
    # Must be transaction-local (true parameter)
    assert "true" in source.lower().split("set_config")[1][:100], \
        "set_config must use transaction-local=true to prevent cross-connection leaks"


def test_supabase_jwt_validates_email_verification():
    """SEC-01/SC1: Client JWT validation must check email_confirmed_at.

    Prevents unverified email accounts from accessing client data.
    """
    from app.api import deps
    source = inspect.getsource(deps)
    assert "email_confirmed" in source or "email_verified" in source, \
        "Client JWT validation must check email verification status"
    assert "403" in source, \
        "Unverified email must return 403"
