"""Cloudflare Access JWT validation middleware (Phase 18 D-23).

Validates the ``Cf-Access-Jwt-Assertion`` header using RS256 public keys
from the CF Access certs endpoint. Applies ONLY to paths under
``/api/admin/*`` (D-23 path-scoped). Skips validation when
``CF_AUD_TAG`` is empty (dev mode) or when the request path is not
under ``/api/admin`` (``/health``, ``/api/auth/*``, ``/api/client/*``
all flow through untouched). This preserves the Phase 17 fix that
unblocked the public SaaS login flow while reinstating zero-trust for
the admin surface.
"""
import json
import logging

import jwt
import httpx
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from app.config import settings

logger = logging.getLogger(__name__)

# In-memory cache for CF Access public keys (refreshed on rotation failure)
_cached_public_keys: list = []

# D-23: Only paths under these prefixes require a CF Access JWT.
# Everything else (``/health``, ``/api/auth/*``, ``/api/client/*``, ``/``,
# ``/docs`` in dev) flows through untouched. tuple because ``str.startswith``
# accepts a tuple of prefixes natively.
PROTECTED_PREFIXES = ("/api/admin",)


def _get_public_keys() -> list:
    """Fetch CF Access public keys from the certs endpoint."""
    global _cached_public_keys
    certs_url = f"{settings.CF_TEAM_DOMAIN}/cdn-cgi/access/certs"
    resp = httpx.get(certs_url, timeout=10)
    resp.raise_for_status()
    jwk_set = resp.json()
    keys = []
    for key_dict in jwk_set.get("keys", []):
        public_key = jwt.algorithms.RSAAlgorithm.from_jwk(json.dumps(key_dict))
        keys.append(public_key)
    _cached_public_keys = keys
    return keys


class CloudflareAccessMiddleware(BaseHTTPMiddleware):
    """Validate CF Access JWT on requests under ``PROTECTED_PREFIXES``.

    When ``CF_AUD_TAG`` is empty (dev mode), all requests pass through.
    When ``CF_AUD_TAG`` is set, only paths starting with a prefix in
    ``PROTECTED_PREFIXES`` (currently ``/api/admin``) are validated; all
    other routes (``/health``, ``/api/auth/*``, ``/api/client/*``, ``/``)
    flow through without inspection (D-23).
    """

    async def dispatch(self, request: Request, call_next):
        # Dev mode: CF_AUD_TAG unset → middleware is a no-op.
        if not settings.CF_AUD_TAG:
            return await call_next(request)
        # D-23 path-scope: CF Access only guards /api/admin/*. Client and
        # auth routes are protected by the WAF + rate limit layer only.
        if not request.url.path.startswith(PROTECTED_PREFIXES):
            return await call_next(request)

        # Extract token from header (API/proxy) or cookie (browser)
        token = request.headers.get("Cf-Access-Jwt-Assertion", "")
        if not token:
            token = request.cookies.get("CF_Authorization", "")
        if not token:
            return JSONResponse(
                status_code=403,
                content={"detail": "Missing CF Access token"},
            )

        # Try cached keys first
        keys = _cached_public_keys or _get_public_keys()
        validated = _try_validate(token, keys)
        if validated == "ok":
            return await call_next(request)
        if validated == "expired":
            return JSONResponse(
                status_code=401,
                content={"detail": "CF Access token expired"},
            )

        # Keys may have rotated -- refresh once and retry (Pitfall 6 from RESEARCH)
        try:
            keys = _get_public_keys()
        except Exception:
            logger.exception("Failed to refresh CF Access public keys")
            return JSONResponse(
                status_code=503,
                content={"detail": "Cannot validate CF Access token"},
            )

        validated = _try_validate(token, keys)
        if validated == "ok":
            return await call_next(request)
        if validated == "expired":
            return JSONResponse(
                status_code=401,
                content={"detail": "CF Access token expired"},
            )

        return JSONResponse(
            status_code=403,
            content={"detail": "Invalid CF Access token"},
        )


def _try_validate(token: str, keys: list) -> str:
    """Try to validate token against a list of public keys.

    Returns: "ok", "expired", or "invalid".
    """
    for key in keys:
        try:
            jwt.decode(
                token,
                key=key,
                audience=settings.CF_AUD_TAG,
                algorithms=["RS256"],
            )
            return "ok"
        except jwt.ExpiredSignatureError:
            return "expired"
        except jwt.InvalidTokenError:
            continue
    return "invalid"
