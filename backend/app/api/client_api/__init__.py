"""Client-facing API routes (Phase 9+).

All routes under /api/client/ prefix.
Exempt from CF Access middleware -- authenticated via Supabase Auth JWT.
Per D-03: separate router prefix from operator routes.
"""
from fastapi import APIRouter

from .auth import router as auth_router
from .dashboard import router as dashboard_router
from .alerts import router as alerts_router
from .ai_summaries import router as ai_summaries_router
from .cves import router as cves_router
from .lgpd import router as lgpd_router
from .reports import router as reports_router
from .settings import router as settings_router

router = APIRouter(prefix="/api/client", tags=["client"])
router.include_router(auth_router)
router.include_router(dashboard_router)
router.include_router(alerts_router)
router.include_router(ai_summaries_router)
router.include_router(cves_router)
router.include_router(lgpd_router)
router.include_router(reports_router)
router.include_router(settings_router)
