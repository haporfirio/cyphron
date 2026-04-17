"""Phase 18 Wave 2 (Plan 18-05, GREEN): require_admin_aal2 dep validation.

HARD-01 + D-07 + D-10 + D-15: admin routes must require Supabase JWT with
``aal == 'aal2'`` and an email listed in ``settings.ADMIN_EMAILS``.

Covers T-18-08 (AAL2 step-up, ASVS V2.8.1) and T-18-09 (admin email
allowlist RBAC, ASVS V4.1.3).

Tests exercise ``require_admin_aal2`` directly (unit-level) using a forged
HS256 JWT signed with a test-only secret. ``monkeypatch`` flips
``settings.SUPABASE_JWT_SECRET`` + ``settings.ADMIN_EMAILS`` for each case so
env vars never leak across tests (T-18-03). No network calls — JWKS path is
never reached because the HS256 legacy branch succeeds first.
"""
import time

import jwt as pyjwt
import pytest
from fastapi import HTTPException
from starlette.requests import Request

SECRET = "test-secret-for-unit-tests"


def _make_token(aal: str, email: str, secret: str = SECRET) -> str:
    """Forge an HS256 JWT with the minimal claims require_admin_aal2 reads."""
    return pyjwt.encode(
        {
            "sub": "user-id-abc",
            "aal": aal,
            "email": email,
            "aud": "authenticated",
            "exp": int(time.time()) + 3600,
        },
        secret,
        algorithm="HS256",
    )


def _make_request_with_token(token: str) -> Request:
    """Construct a minimal ASGI Request with an Authorization header."""
    scope = {
        "type": "http",
        "method": "GET",
        "path": "/api/admin/test",
        "headers": [(b"authorization", f"Bearer {token}".encode())],
    }
    return Request(scope)


async def test_valid_aal2_admin_token_accepted(monkeypatch):
    """HARD-01 D-10: AAL2 + admin email -> passes and returns payload dict."""
    from app.config import settings
    monkeypatch.setattr(settings, "SUPABASE_JWT_SECRET", SECRET)
    monkeypatch.setattr(
        settings,
        "ADMIN_EMAILS",
        "henrique@cyphron.com,admin2@cyphron.com",
    )

    from app.api.deps import require_admin_aal2

    token = _make_token("aal2", "henrique@cyphron.com")
    request = _make_request_with_token(token)
    payload = await require_admin_aal2(request)

    assert payload["aal"] == "aal2"
    assert payload["email"] == "henrique@cyphron.com"
    assert payload["sub"] == "user-id-abc"


async def test_aal1_token_rejected_with_403(monkeypatch):
    """HARD-01 D-10 T-18-08: AAL1 -> 403 'MFA required (AAL2)'."""
    from app.config import settings
    monkeypatch.setattr(settings, "SUPABASE_JWT_SECRET", SECRET)
    monkeypatch.setattr(settings, "ADMIN_EMAILS", "henrique@cyphron.com")

    from app.api.deps import require_admin_aal2

    token = _make_token("aal1", "henrique@cyphron.com")
    request = _make_request_with_token(token)

    with pytest.raises(HTTPException) as exc:
        await require_admin_aal2(request)

    assert exc.value.status_code == 403
    assert "AAL2" in exc.value.detail


async def test_non_admin_email_rejected_with_403(monkeypatch):
    """HARD-01 D-10 T-18-09: email not in ADMIN_EMAILS -> 403 'Not an admin'."""
    from app.config import settings
    monkeypatch.setattr(settings, "SUPABASE_JWT_SECRET", SECRET)
    monkeypatch.setattr(settings, "ADMIN_EMAILS", "henrique@cyphron.com")

    from app.api.deps import require_admin_aal2

    token = _make_token("aal2", "stranger@evil.com")
    request = _make_request_with_token(token)

    with pytest.raises(HTTPException) as exc:
        await require_admin_aal2(request)

    assert exc.value.status_code == 403
    assert "admin" in exc.value.detail.lower()


async def test_missing_authorization_header_returns_401():
    """HARD-01 D-10: no Authorization header -> 401 'Not authenticated'."""
    from app.api.deps import require_admin_aal2

    scope = {
        "type": "http",
        "method": "GET",
        "path": "/api/admin/test",
        "headers": [],
    }
    request = Request(scope)

    with pytest.raises(HTTPException) as exc:
        await require_admin_aal2(request)

    assert exc.value.status_code == 401
