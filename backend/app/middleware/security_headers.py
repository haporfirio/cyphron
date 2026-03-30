import logging
import traceback

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from app.config import settings

logger = logging.getLogger(__name__)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    _DOCS_PATHS = {"/docs", "/redoc", "/openapi.json"}

    async def dispatch(self, request: Request, call_next):
        if request.url.path in self._DOCS_PATHS:
            return await call_next(request)
        try:
            response = await call_next(request)
        except Exception as exc:
            # Catch unhandled exceptions that propagate through call_next
            # so the generic error handler works even with BaseHTTPMiddleware (HARD-10)
            logger.error(
                "Unhandled exception on %s %s: %s\n%s",
                request.method,
                request.url.path,
                str(exc),
                traceback.format_exc(),
            )
            response = JSONResponse(
                status_code=500,
                content={"detail": "Internal server error"},
            )

        # Always set these headers (D-12)
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = (
            "camera=(), microphone=(), geolocation=(), payment=()"
        )

        is_prod = not settings.BACKEND_URL.startswith("http://localhost")

        # HSTS only in production to avoid breaking dev (Pitfall 6 from RESEARCH)
        if is_prod:
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000; includeSubDomains"
            )

        # CSP: moderate in prod, relaxed in dev for Vite HMR (D-11)
        if is_prod:
            response.headers["Content-Security-Policy"] = (
                "default-src 'self'; "
                "script-src 'self'; "
                "style-src 'self' 'unsafe-inline'; "
                "img-src 'self' data:; "
                "font-src 'self'; "
                "connect-src 'self'; "
                "frame-ancestors 'none'"
            )
        else:
            # Dev: allow Vite HMR websocket and inline scripts
            response.headers["Content-Security-Policy"] = (
                "default-src 'self' http://localhost:*; "
                "script-src 'self' 'unsafe-inline' http://localhost:*; "
                "style-src 'self' 'unsafe-inline'; "
                "img-src 'self' data:; "
                "font-src 'self'; "
                "connect-src 'self' ws://localhost:* http://localhost:*; "
                "frame-ancestors 'none'"
            )

        return response
