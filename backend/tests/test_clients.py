import pytest


@pytest.mark.skip(reason="API not implemented yet")
async def test_create_client(async_client, auth_helper):
    """CLNT-01: Create client with name, domains, and endpoints returns 201."""
    # Login first
    login_response = await async_client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": auth_helper["password"]},
    )
    cookies = login_response.cookies

    response = await async_client.post(
        "/api/clients",
        json={
            "name": "Nova Empresa",
            "contact_email": "contato@novaempresa.com",
            "domains": ["novaempresa.com.br", "loja.novaempresa.com.br"],
            "endpoints": ["https://novaempresa.com.br/api/health"],
        },
        cookies=cookies,
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Nova Empresa"
    assert data["contact_email"] == "contato@novaempresa.com"
    assert len(data["domains"]) == 2
    assert len(data["endpoints"]) == 1


@pytest.mark.skip(reason="API not implemented yet")
async def test_update_client(async_client, auth_helper, sample_client):
    """CLNT-02: Update existing client data returns 200."""
    # Login first
    login_response = await async_client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": auth_helper["password"]},
    )
    cookies = login_response.cookies

    response = await async_client.put(
        f"/api/clients/{sample_client.id}",
        json={
            "name": "Empresa Teste Atualizada",
            "contact_email": "novo@empresateste.com",
            "domains": ["empresateste.com.br"],
            "endpoints": ["https://empresateste.com.br/api/v2/health"],
        },
        cookies=cookies,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Empresa Teste Atualizada"
    assert data["contact_email"] == "novo@empresateste.com"


@pytest.mark.skip(reason="API not implemented yet")
async def test_delete_client_cascade(async_client, auth_helper, sample_client, sample_alerts):
    """CLNT-03: Delete client cascades all associated data."""
    # Login first
    login_response = await async_client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": auth_helper["password"]},
    )
    cookies = login_response.cookies

    response = await async_client.delete(
        f"/api/clients/{sample_client.id}",
        cookies=cookies,
    )
    assert response.status_code == 200

    # Verify client is gone
    get_response = await async_client.get(
        f"/api/clients/{sample_client.id}",
        cookies=cookies,
    )
    assert get_response.status_code == 404


@pytest.mark.skip(reason="API not implemented yet")
async def test_list_clients(async_client, auth_helper, sample_client):
    """CLNT-04: List all clients returns 200 with client data."""
    # Login first
    login_response = await async_client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": auth_helper["password"]},
    )
    cookies = login_response.cookies

    response = await async_client.get("/api/clients", cookies=cookies)
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    assert data[0]["name"] == "Empresa Teste"
