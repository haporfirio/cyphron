"""SlowAPI Limiter com storage compartilhado Upstash Redis.

Phase 18 Plan 18-09 (D-27 + HARD-01 + T-18-18):
- `storage_uri=settings.REDIS_URL` (Upstash TLS `rediss://`) para contadores compartilhados
  entre réplicas/workers Fly (sem isso, 2 workers = 2x vazamento de limite).
- `swallow_errors=True` permite fallback em memoria se Redis blipar (degradacao graciosa).
- Validacao de prefix `redis://` / `rediss://` previne ConnectionError silencioso por URL
  malformada (RESEARCH Pitfall 9 — Upstash exige TLS).
"""
import ipaddress
import logging

from starlette.requests import Request
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.config import settings

logger = logging.getLogger(__name__)


def _get_real_ip(request: Request) -> str:
    """Use CF-Connecting-IP when behind Cloudflare, fallback to remote address.

    Only trusts CF-Connecting-IP when the CF Access JWT header is also present
    (already validated by CloudflareAccessMiddleware), preventing spoofing
    from requests that bypass Cloudflare. Post-Phase 18 path-scoping (D-23),
    client/auth routes no longer receive Cf-Access-Jwt-Assertion; they fall
    through to Fly-Proxy-forwarded remote_address (still accurate).
    """
    cf_jwt = request.headers.get("Cf-Access-Jwt-Assertion")
    cf_ip = request.headers.get("CF-Connecting-IP")
    if cf_jwt and cf_ip:
        # Validate IP format to prevent header injection
        try:
            ipaddress.ip_address(cf_ip.strip())
            return cf_ip.strip()
        except ValueError:
            pass
    return get_remote_address(request)


# Use Upstash Redis for shared counter across Fly replicas/workers.
# swallow_errors=True falls back to in-memory if Redis blips (non-fatal).
# Prefix validation guards against malformed URLs silently becoming ConnectionError loops.
# Upstash TLS requires `rediss://` (double-s) per RESEARCH Pitfall 9.
_storage_uri: str | None = settings.REDIS_URL or None
if _storage_uri and not (
    _storage_uri.startswith("redis://") or _storage_uri.startswith("rediss://")
):
    logger.warning(
        "REDIS_URL=%r doesn't look like a valid Redis URI (expected redis:// or rediss://); "
        "falling back to in-memory limiter",
        _storage_uri,
    )
    _storage_uri = None

limiter = Limiter(
    key_func=_get_real_ip,
    storage_uri=_storage_uri,
    swallow_errors=True,
    default_limits=[],
)
