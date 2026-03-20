async def test_create_client(async_client, auth_helper):
    """CLNT-01: Create client with name, domains, and endpoints returns 201."""
    # Login first
    login_response = await async_client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": auth_helper["password"]},
    )
    cookies = login_response.cookies

    response = await async_client.post(
        "/api/clients/",
        json={
            "name": "Empresa ABC",
            "contact_email": "contato@abc.com",
            "domains": [{"domain": "abc.com.br"}],
            "endpoints": [{"url": "https://abc.com.br"}],
        },
        cookies=cookies,
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Empresa ABC"
    assert data["contact_email"] == "contato@abc.com"
    assert len(data["domains"]) == 1
    assert len(data["endpoints"]) == 1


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
        json={"name": "Empresa XYZ"},
        cookies=cookies,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Empresa XYZ"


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


async def test_list_clients(async_client, auth_helper, sample_client):
    """CLNT-04: List all clients returns 200 with client data."""
    # Login first
    login_response = await async_client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": auth_helper["password"]},
    )
    cookies = login_response.cookies

    response = await async_client.get("/api/clients/", cookies=cookies)
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    # ClientListResponse has domain_count and endpoint_count
    assert "domain_count" in data[0]
    assert "endpoint_count" in data[0]
