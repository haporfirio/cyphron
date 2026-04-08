"""Client-facing API routes (Phase 9+).

All routes under /api/client/ prefix.
Exempt from CF Access middleware -- authenticated via Supabase Auth JWT.
Per D-03: separate router prefix from operator routes.
"""
from fastapi import APIRouter

from .auth import router as auth_router

router = APIRouter(prefix="/api/client", tags=["client"])
router.include_router(auth_router)
