"""Cloudflare Access JWT validation middleware (INFRA-05).

Validates the Cf-Access-Jwt-Assertion header on every request using
RS256 public keys from the CF Access certs endpoint. Skips validation
when CF_AUD_TAG is empty (dev mode) or for exempt paths (/health).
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

EXEMPT_PATHS = {"/health"}
EXEMPT_PREFIXES = ("/api/client/",)  # Client endpoints use Supabase Auth, not CF Access (D-03)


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
    """Validate CF Access JWT on all requests except exempt paths.

    When CF_AUD_TAG is empty (dev mode), all requests are passed through.
    """

    async def dispatch(self, request: Request, call_next):
        # Skip validation in dev (no CF_AUD_TAG) or for exempt paths
        if not settings.CF_AUD_TAG or request.url.path in EXEMPT_PATHS:
            return await call_next(request)

        # Exempt client API routes (authenticated by Supabase JWT instead) -- T-09-05
        if any(request.url.path.startswith(p) for p in EXEMPT_PREFIXES):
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
