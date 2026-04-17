"""Phase 18 Wave 0: CF Access path scoped to /api/admin/* — D-23.

RED até Plan 18-08 inverter ``EXEMPT_PATHS`` → ``PROTECTED_PREFIXES`` em
``backend/app/middleware/cf_access.py`` (ver 18-PATTERNS.md §cf_access.py).

GREEN expectations:
- /health passa (sem JWT) → 200
- /api/auth/login passa (sem CF JWT) → 401/429 mas nunca 403 "CF Access"
- /api/admin/clients/ sem CF JWT → 403 "CF Access"

Threat T-18-03 mitigation: o fixture autouse abaixo usa ``monkeypatch.setattr``
para setar ``settings.CF_AUD_TAG`` só durante os testes deste arquivo, evitando
vazamento para outros módulos de teste.
"""
import pytest


@pytest.fixture(autouse=True)
def _force_cf_aud_tag(monkeypatch):
    """Força CF_AUD_TAG ativo em settings durante estes testes.

    Usa ``monkeypatch`` (function-scope) em vez de ``os.environ`` direto para
    não vazar entre testes (T-18-03 mitigation).
    """
    from app.config import settings

    monkeypatch.setattr(settings, "CF_AUD_TAG", "fake-aud-for-test", raising=False)
    monkeypatch.setattr(settings, "CF_TEAM_DOMAIN", "fake-team", raising=False)
    yield


@pytest.mark.asyncio
async def test_health_passes_without_jwt(async_client):
    """D-23: /health é exempt — sempre 200."""
    r = await async_client.get("/health")
    assert r.status_code == 200


@pytest.mark.asyncio
async def test_client_route_passes_without_cf_jwt(async_client):
    """D-23: /api/auth/login NÃO é protegido por CF Access (path-scoped).

    Espera 401 (bad creds) ou 429 (rate), NÃO 403 de CF Access.
    Em RED (antes de 18-08), o middleware ainda protege tudo e este teste
    falha com 403 — esse é o sinal esperado.
    """
    r = await async_client.post(
        "/api/auth/login",
        json={"email": "x@x.com", "password": "y"},
    )
    assert r.status_code != 403


@pytest.mark.asyncio
async def test_admin_route_rejected_without_cf_jwt(async_client):
    """D-23: /api/admin/* requer CF Access JWT."""
    r = await async_client.get("/api/admin/clients/")
    assert r.status_code == 403
