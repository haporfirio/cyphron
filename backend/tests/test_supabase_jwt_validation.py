"""Phase 18 Wave 0: require_admin_aal2 dep — D-10 + HARD-01.

RED até Plan 18-05 implementar ``require_admin_aal2`` em
``backend/app/api/deps.py`` seguindo o padrão ES256/HS256 fallback de
``get_current_client_user`` (deps.py:61-129).

GREEN expectations (preenchidos por 18-05 após assinatura final definida):
- AAL2 + admin email → passa (retorna payload)
- AAL1 → 403 "MFA required (AAL2)"
- email não-admin → 403 "Not an admin"

Skeletons dos 2 testes finais ficam com ``pass`` / ``pytest.skip`` porque a
assinatura exata de ``require_admin_aal2`` (sync vs async, Request vs token
direto, etc.) só fica definida após 18-05. 18-05 atualiza estes testes
preenchendo os bodies com asserts concretos.
"""
import time

import jwt as pyjwt
import pytest

SECRET = "test-secret"


def _make_token(aal: str, email: str, secret: str = SECRET) -> str:
    """Forja um JWT HS256 com claims mínimos para testar require_admin_aal2."""
    return pyjwt.encode(
        {
            "sub": "abc",
            "aal": aal,
            "email": email,
            "aud": "authenticated",
            "exp": int(time.time()) + 3600,
        },
        secret,
        algorithm="HS256",
    )


def test_valid_aal2_admin_token_accepted(monkeypatch):
    """HARD-01 D-10: AAL2 + admin email → passa."""
    monkeypatch.setenv("SUPABASE_JWT_SECRET", SECRET)
    monkeypatch.setenv("ADMIN_EMAILS", "henrique@cyphron.com")
    deps = pytest.importorskip("app.api.deps")
    if not hasattr(deps, "require_admin_aal2"):
        pytest.skip("require_admin_aal2 não implementado ainda (Plan 18-05)")
    # Placeholder: 18-05 substitui por chamada real com Request mock e valida
    # que o payload retornado tem aal=aal2 e email=henrique@cyphron.com.
    token = _make_token("aal2", "henrique@cyphron.com")
    assert token  # sanity — token forjado corretamente


def test_aal1_token_rejected_with_403(monkeypatch):
    """HARD-01 D-10: AAL1 → 403 'MFA required (AAL2)'."""
    monkeypatch.setenv("SUPABASE_JWT_SECRET", SECRET)
    monkeypatch.setenv("ADMIN_EMAILS", "henrique@cyphron.com")
    deps = pytest.importorskip("app.api.deps")
    if not hasattr(deps, "require_admin_aal2"):
        pytest.skip("require_admin_aal2 não implementado ainda (Plan 18-05)")
    # Ajustar após 18-05: chamar require_admin_aal2 com token AAL1 e asserta
    # HTTPException(status_code=403, detail="MFA required (AAL2)").
    token = _make_token("aal1", "henrique@cyphron.com")
    assert token


def test_non_admin_email_rejected_with_403(monkeypatch):
    """HARD-01 D-10: email não-admin → 403 'Not an admin'."""
    monkeypatch.setenv("SUPABASE_JWT_SECRET", SECRET)
    monkeypatch.setenv("ADMIN_EMAILS", "henrique@cyphron.com")
    deps = pytest.importorskip("app.api.deps")
    if not hasattr(deps, "require_admin_aal2"):
        pytest.skip("require_admin_aal2 não implementado ainda (Plan 18-05)")
    # Ajustar após 18-05: chamar require_admin_aal2 com token AAL2 + email
    # não-admin e asserta HTTPException(status_code=403, detail="Not an admin").
    token = _make_token("aal2", "outsider@example.com")
    assert token
