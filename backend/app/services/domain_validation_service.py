"""Domain reachability validation with SSRF protection (Phase 11).

Validates that a domain resolves via DNS, does not point to private/reserved IPs,
and is reachable via HTTPS (with HTTP fallback).
"""
import ipaddress
import logging
import socket

import httpx

logger = logging.getLogger(__name__)


def _is_private_ip(ip_str: str) -> bool:
    """Check if an IP address is private, reserved, loopback, or link-local."""
    try:
        ip = ipaddress.ip_address(ip_str)
        return (
            ip.is_private
            or ip.is_reserved
            or ip.is_loopback
            or ip.is_link_local
            or ip.is_multicast
            or ip.is_unspecified
        )
    except ValueError:
        return True  # Invalid IP treated as private for safety


async def validate_domain_reachability(domain: str) -> tuple[bool, str | None]:
    """Validate domain is DNS-resolvable, not private, and HTTP-reachable.

    Returns:
        (True, None) on success
        (False, error_message_pt_br) on failure
    """
    # Step 1: DNS resolution
    try:
        addr_infos = socket.getaddrinfo(
            domain, None, socket.AF_UNSPEC, socket.SOCK_STREAM
        )
        if not addr_infos:
            return False, "Dominio nao resolve via DNS"
    except socket.gaierror:
        return False, "Dominio nao resolve via DNS"

    # Step 1b: SSRF protection -- reject private/reserved IPs
    for info in addr_infos:
        ip_str = info[4][0]
        if _is_private_ip(ip_str):
            return False, "Dominio resolve para IP privado/reservado"

    # Step 2: HTTPS reachability check
    try:
        async with httpx.AsyncClient(
            timeout=10.0,
            follow_redirects=True,
            headers={"User-Agent": "CyphronMonitor/1.0"},
        ) as client:
            try:
                resp = await client.get(f"https://{domain}")
                if resp.status_code < 600:
                    return True, None
            except (httpx.ConnectError, httpx.ConnectTimeout):
                # Step 3: HTTP fallback
                resp = await client.get(f"http://{domain}")
                if resp.status_code < 600:
                    return True, None
    except httpx.TimeoutException:
        return False, "Timeout ao acessar dominio"
    except Exception as exc:
        logger.warning("Domain validation failed for %s: %s", domain, exc)
        return False, "Dominio inacessivel via HTTP/HTTPS"

    return False, "Dominio inacessivel via HTTP/HTTPS"
