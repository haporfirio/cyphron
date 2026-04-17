"""Phase 18 Wave 0: CORS strict allowlist HARD-02 + D-28.

RED até Plan 18-08 remover ``https://cyphron.vercel.app`` de
``backend/app/main.py`` (linhas 34-40 + 92-104) e endurecer a allowlist.

GREEN expectations:
- Origin ``https://cyphronsec.com`` → devolve ``Access-Control-Allow-Origin`` match
- Origin ``https://evil.com`` → header ACAO ausente ou não-match (browser bloqueia)
- Origin ``https://cyphron.vercel.app`` → NÃO devolve ACAO (fallback removido em D-28)
"""
import pytest


@pytest.mark.asyncio
async def test_cors_good_origin_allowed(async_client):
    """HARD-02: OPTIONS preflight de cyphronsec.com devolve ACAO match."""
    response = await async_client.options(
        "/api/auth/login",
        headers={
            "Origin": "https://cyphronsec.com",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert response.headers.get("access-control-allow-origin") == "https://cyphronsec.com"


@pytest.mark.asyncio
async def test_cors_evil_origin_rejected(async_client):
    """HARD-02: OPTIONS preflight de evil.com não devolve ACAO=evil.com."""
    response = await async_client.options(
        "/api/auth/login",
        headers={
            "Origin": "https://evil.com",
            "Access-Control-Request-Method": "POST",
        },
    )
    # Browser blocks because no ACAO match; backend may still return 200 but
    # without echoing the hostile origin.
    assert response.headers.get("access-control-allow-origin") != "https://evil.com"


@pytest.mark.asyncio
async def test_cors_vercel_preview_rejected(async_client):
    """HARD-02 D-28: fallback cyphron.vercel.app removido da allowlist."""
    response = await async_client.options(
        "/api/auth/login",
        headers={
            "Origin": "https://cyphron.vercel.app",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert response.headers.get("access-control-allow-origin") != "https://cyphron.vercel.app"
