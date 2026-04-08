"""Tests for domain validation service (Phase 11).

Tests DNS resolution, SSRF protection, and HTTP reachability.
"""
import socket
from unittest.mock import patch, AsyncMock, MagicMock

import httpx
import pytest

from app.services.domain_validation_service import validate_domain_reachability


@pytest.mark.asyncio
async def test_reachable_domain():
    """Domain with valid DNS and reachable HTTPS should return (True, None)."""
    fake_addr_info = [
        (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 0)),
    ]

    mock_response = MagicMock()
    mock_response.status_code = 200

    with patch("app.services.domain_validation_service.socket.getaddrinfo", return_value=fake_addr_info):
        with patch("app.services.domain_validation_service.httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_client.get = AsyncMock(return_value=mock_response)
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=False)
            mock_client_cls.return_value = mock_client

            reachable, error = await validate_domain_reachability("example.com")

    assert reachable is True
    assert error is None


@pytest.mark.asyncio
async def test_unreachable_dns():
    """Domain that fails DNS resolution should return appropriate error."""
    with patch(
        "app.services.domain_validation_service.socket.getaddrinfo",
        side_effect=socket.gaierror("Name resolution failed"),
    ):
        reachable, error = await validate_domain_reachability("naoexiste.invalid")

    assert reachable is False
    assert "DNS" in error


@pytest.mark.asyncio
async def test_ssrf_protection_private_ip():
    """Domain resolving to 127.0.0.1 should be rejected (SSRF protection)."""
    fake_addr_info = [
        (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", 0)),
    ]

    with patch("app.services.domain_validation_service.socket.getaddrinfo", return_value=fake_addr_info):
        reachable, error = await validate_domain_reachability("evil.local")

    assert reachable is False
    assert "privado" in error.lower() or "reservado" in error.lower()


@pytest.mark.asyncio
async def test_ssrf_protection_10_network():
    """Domain resolving to 10.x.x.x should be rejected."""
    fake_addr_info = [
        (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.0.0.1", 0)),
    ]

    with patch("app.services.domain_validation_service.socket.getaddrinfo", return_value=fake_addr_info):
        reachable, error = await validate_domain_reachability("internal.corp")

    assert reachable is False
    assert "privado" in error.lower() or "reservado" in error.lower()


@pytest.mark.asyncio
async def test_ssrf_protection_192_168_network():
    """Domain resolving to 192.168.x.x should be rejected."""
    fake_addr_info = [
        (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("192.168.1.1", 0)),
    ]

    with patch("app.services.domain_validation_service.socket.getaddrinfo", return_value=fake_addr_info):
        reachable, error = await validate_domain_reachability("home.local")

    assert reachable is False
    assert "privado" in error.lower() or "reservado" in error.lower()
