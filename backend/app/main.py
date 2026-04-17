from app.core.sentry import init_sentry

init_sentry()  # no-op when SENTRY_DSN is unset (Phase 18 OBS-01)

import logging
import traceback

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.config import settings
from app.limiter import limiter
from app.middleware.cf_access import CloudflareAccessMiddleware
from app.middleware.security_headers import SecurityHeadersMiddleware

logger = logging.getLogger(__name__)
from app.api.auth import router as auth_router
from app.api.clients import router as clients_router
from app.api.alerts import router as alerts_router
from app.api.dashboard import router as dashboard_router
from app.api.monitors import router as monitors_router
from app.api.settings import router as settings_router
from app.api.log_ingest import router as log_ingest_router
from app.api.reports import router as reports_router
from app.api.scores import router as scores_router
from app.api.client_api import router as client_api_router
from app.api.admin_invitations import router as admin_invitations_router
from app.api.admin_metrics import router as admin_metrics_router
from app.api.admin_plans import router as admin_plans_router
from app.api.admin_clients import router as admin_clients_router
from app.api.admin_system import router as admin_system_router
from app.api.client_billing import router as client_billing_router
from app.api.stripe_webhooks import router as stripe_webhooks_router

# CORS allowlist — source of truth compartilhada com CORSMiddleware abaixo
# (o generic exception handler injeta os headers manualmente, por isso o set
# precisa bater exatamente com allow_origins). Phase 18 D-28 / HARD-02:
# cyphron.vercel.app REMOVIDO da allowlist; prod aceita apenas o domínio oficial.
_PROD_CORS_ORIGINS = {
    "https://cyphronsec.com",
    "https://www.cyphronsec.com",
}
_DEV_CORS_ORIGINS = {
    "http://localhost:5173",
    "http://localhost:5175",
}
_IS_PROD_CORS = not settings.BACKEND_URL.startswith("http://localhost")
# Em prod: SOMENTE prod origins (rejeita localhost).
# Em dev: prod ∪ dev (permite testar contra cyphronsec.com e localhost).
_ALLOWED_CORS_ORIGINS = (
    _PROD_CORS_ORIGINS if _IS_PROD_CORS else (_PROD_CORS_ORIGINS | _DEV_CORS_ORIGINS)
)


def _cors_headers_for(request: Request) -> dict[str, str]:
    """Build CORS headers for a response that bypasses CORSMiddleware.

    Starlette's generic-Exception handler runs in ServerErrorMiddleware
    (outermost), so CORSMiddleware never wraps the response. We inject
    the CORS headers manually based on the request's Origin.
    """
    origin = request.headers.get("origin", "")
    if origin not in _ALLOWED_CORS_ORIGINS:
        return {}
    return {
        "access-control-allow-origin": origin,
        "access-control-allow-credentials": "true",
        "vary": "Origin",
    }


async def generic_exception_handler(request: Request, exc: Exception):
    """Return generic 500 in production; log full traceback server-side (HARD-10)."""
    if isinstance(exc, HTTPException):
        raise exc
    logger.error(
        "Unhandled exception on %s %s: %s\n%s",
        request.method,
        request.url.path,
        str(exc),
        traceback.format_exc(),
    )
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
        headers=_cors_headers_for(request),
    )


_is_prod = not settings.BACKEND_URL.startswith("http://localhost")

app = FastAPI(
    title="Cyphron API",
    version="0.1.0",
    docs_url=None if _is_prod else "/docs",
    redoc_url=None if _is_prod else "/redoc",
    openapi_url=None if _is_prod else "/openapi.json",
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_exception_handler(Exception, generic_exception_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=sorted(_ALLOWED_CORS_ORIGINS),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Accept", "Cookie", "Authorization"],
    max_age=600,
)
app.add_middleware(CloudflareAccessMiddleware)
app.add_middleware(SecurityHeadersMiddleware)

@app.get("/health")
async def health_check_dedicated():
    """Dedicated health endpoint exempt from CF Access (Docker healthcheck)."""
    resp = {"status": "ok"}
    if not _is_prod:
        resp["version"] = "0.1.0"
    return resp


app.include_router(auth_router)
app.include_router(clients_router)
app.include_router(alerts_router)
app.include_router(dashboard_router)
app.include_router(monitors_router)
app.include_router(settings_router)
app.include_router(log_ingest_router)
app.include_router(reports_router)
app.include_router(scores_router)
app.include_router(client_api_router)
app.include_router(admin_invitations_router)
app.include_router(admin_metrics_router)
app.include_router(admin_plans_router)
app.include_router(admin_clients_router)
app.include_router(admin_system_router)
app.include_router(client_billing_router)
app.include_router(stripe_webhooks_router)


@app.get("/")
async def health_check():
    resp = {"status": "ok"}
    if not _is_prod:
        resp["version"] = "0.1.0"
    return resp
# CD test 17-04
