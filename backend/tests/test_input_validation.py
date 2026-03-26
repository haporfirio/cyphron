"""Tests for Pydantic input validation hardening (HARD-04)."""


async def _login(client, auth_helper) -> dict:
    """Helper to login and return cookies."""
    resp = await client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": auth_helper["password"]},
    )
    return resp.cookies


async def test_client_name_too_long(async_client, auth_helper):
    """HARD-04: Client name exceeding 255 chars is rejected."""
    cookies = await _login(async_client, auth_helper)
    response = await async_client.post(
        "/api/clients/",
        json={"name": "A" * 256, "contact_email": "test@example.com"},
        cookies=cookies,
    )
    assert response.status_code == 422


async def test_client_name_empty(async_client, auth_helper):
    """HARD-04: Empty client name is rejected."""
    cookies = await _login(async_client, auth_helper)
    response = await async_client.post(
        "/api/clients/",
        json={"name": "", "contact_email": "test@example.com"},
        cookies=cookies,
    )
    assert response.status_code == 422


async def test_domain_invalid_pattern(async_client, auth_helper):
    """HARD-04: Invalid domain names are rejected by regex pattern."""
    cookies = await _login(async_client, auth_helper)
    response = await async_client.post(
        "/api/clients/",
        json={
            "name": "Test",
            "contact_email": "test@example.com",
            "domains": [{"domain": "not a valid domain!!!"}],
        },
        cookies=cookies,
    )
    assert response.status_code == 422


async def test_endpoint_url_must_be_http(async_client, auth_helper):
    """HARD-04: Endpoint URLs must start with http:// or https://."""
    cookies = await _login(async_client, auth_helper)
    response = await async_client.post(
        "/api/clients/",
        json={
            "name": "TestURL",
            "contact_email": "test@example.com",
            "endpoints": [{"url": "ftp://invalid.com/path"}],
        },
        cookies=cookies,
    )
    assert response.status_code == 422


async def test_endpoint_url_too_long(async_client, auth_helper):
    """HARD-04: Endpoint URLs exceeding 2048 chars are rejected."""
    cookies = await _login(async_client, auth_helper)
    long_url = "https://example.com/" + "a" * 2030
    response = await async_client.post(
        "/api/clients/",
        json={
            "name": "TestLongURL",
            "contact_email": "test@example.com",
            "endpoints": [{"url": long_url}],
        },
        cookies=cookies,
    )
    assert response.status_code == 422


async def test_too_many_domains_rejected(async_client, auth_helper):
    """HARD-04: More than 50 domains per client is rejected."""
    cookies = await _login(async_client, auth_helper)
    domains = [{"domain": f"test{i}.example.com"} for i in range(51)]
    response = await async_client.post(
        "/api/clients/",
        json={"name": "TooManyDomains", "contact_email": "test@example.com", "domains": domains},
        cookies=cookies,
    )
    assert response.status_code == 422


async def test_login_password_too_long(async_client, auth_helper):
    """HARD-04: Login password exceeding 128 chars is rejected."""
    response = await async_client.post(
        "/api/auth/login",
        json={"email": "test@example.com", "password": "x" * 129},
    )
    assert response.status_code == 422


async def test_reset_token_too_long(async_client):
    """HARD-04: Reset token exceeding 1024 chars is rejected."""
    response = await async_client.post(
        "/api/auth/reset-password",
        json={"token": "x" * 1025, "new_password": "ValidPass123!"},
    )
    assert response.status_code == 422


async def test_valid_client_creation_still_works(async_client, auth_helper):
    """Sanity: Valid client creation with proper inputs still works."""
    cookies = await _login(async_client, auth_helper)
    response = await async_client.post(
        "/api/clients/",
        json={
            "name": "Valid Client",
            "contact_email": "valid@example.com",
            "domains": [{"domain": "example.com.br"}],
            "endpoints": [{"url": "https://example.com.br/health"}],
        },
        cookies=cookies,
    )
    assert response.status_code == 201
