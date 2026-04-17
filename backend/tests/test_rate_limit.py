"""Phase 18 Wave 0: Rate limit HARD-01 + D-27.

Client login (if endpoint survives): 7/15min
Forgot-password (owned-code proxy for admin-hardening literal 5/15min): 5/15min
RED até Plan 18-09 aplicar @limiter.limit("5/15minutes") em /api/auth/forgot-password.

W1 revision note: o segundo teste originalmente apontava para /api/admin/login,
endpoint que não existe pós Plan 18-07 (admin login migrou para Supabase direto).
Renomeado para forgot-password que é endpoint owned e recebe o decorador 5/15min
em 18-09. Ver 18-09-PLAN.md §<note> "Admin login via Supabase Auth nativo" para
racional completo + configuração complementar no Supabase dashboard.
"""
import pytest


@pytest.mark.asyncio
async def test_client_login_limit_7_per_15min(async_client, auth_helper):
    """HARD-01 D-27: Client /api/auth/login limita em 7/15min.

    NOTA: se Plan 18-07 remover completamente /api/auth/login, este teste vira
    skip — o rate limit cliente passa a ser responsabilidade do Supabase Auth
    nativo (documentado em 18-09 Task 3). Enquanto o endpoint sobrevive, o
    decorador @limiter.limit("7/15minutes") mantém o literal em owned code.
    """
    for _ in range(7):
        await async_client.post(
            "/api/auth/login",
            json={"email": auth_helper["email"], "password": "wrong"},
        )
    response = await async_client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": "wrong"},
    )
    assert response.status_code == 429


@pytest.mark.asyncio
async def test_forgot_password_limit_5_per_15min(async_client):
    """HARD-01 D-27 + ROADMAP §Phase 18 Success Criterion #4 (W1 fix):
    /api/auth/forgot-password limita em 5/15min — owned-code proxy para
    admin-hardening 5/15min literal.

    Endpoint existe em backend/app/api/auth.py:106-107 (atualmente
    @limiter.limit("3/15minutes")); Plan 18-09 Task 2 altera para
    @limiter.limit("5/15minutes"). Admin login (Supabase signInWithPassword
    direto) é protegido pelo rate limit nativo Supabase configurado em
    18-09 Task 3 (checkpoint dashboard).
    """
    for _ in range(5):
        await async_client.post(
            "/api/auth/forgot-password",
            json={"email": "test@example.com"},
        )
    response = await async_client.post(
        "/api/auth/forgot-password",
        json={"email": "test@example.com"},
    )
    assert response.status_code == 429
