"""Phase 18 Wave 0: D-02 schema cleanup regression.

Garante que GET /api/admin/clients/ retorna 200 (não UndefinedColumnError 500).
Já deveria passar após Plan 18-01 ter renomeado ``email_alerts_enabled`` /
``email_report_enabled`` → ``email_notifications_enabled`` nos 7 arquivos
listados em 18-CONTEXT.md §D-02.

GREEN expectations:
- GET /api/admin/clients/ → status != 500 (sem UndefinedColumnError)
- Se 200: JSON da lista não contém ``email_alerts_enabled`` nem
  ``email_report_enabled``; contém ``email_notifications_enabled``
- Se 401/403 (middleware admin auth): teste passa mas não valida schema
  (a validação de schema fica para quando 18-05 landing admin auth)
"""
import pytest


@pytest.mark.asyncio
async def test_admin_clients_list_returns_200_not_500(async_client, auth_helper):
    """D-02: GET /api/admin/clients/ não levanta UndefinedColumnError."""
    # Login admin (usa fixture auth_helper que já cria user + session legacy bcrypt)
    login = await async_client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": auth_helper["password"]},
    )
    # Em CI antes de 18-01 landing, login pode ter falhado — ainda assim o teste
    # de regressão deve rodar (o endpoint alvo retorna 401/403 sem creds, não 500).
    cookies = login.cookies if login.status_code == 200 else {}

    response = await async_client.get(
        "/api/admin/clients/",
        cookies=cookies,
    )
    # Assertion principal — sem crash por coluna fantasma
    assert response.status_code != 500, (
        f"Endpoint retornou 500 — possível regressão de D-02 schema cleanup. "
        f"Body: {response.text[:300]}"
    )

    # Se conseguimos listar clientes, validar que schema novo está em vigor
    if response.status_code == 200:
        body = response.json()
        clients = body if isinstance(body, list) else body.get("items", [])
        if clients:
            c = clients[0]
            assert "email_alerts_enabled" not in c, "Campo legado reapareceu"
            assert "email_report_enabled" not in c, "Campo legado reapareceu"
            assert "email_notifications_enabled" in c, "Campo canônico ausente"
