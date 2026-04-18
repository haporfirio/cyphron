"""Admin plan CRUD endpoints (ADMIN-02, D-07).

Operator can create, edit limits, and deactivate plans.
All endpoints require admin authentication with AAL2 (Phase 18 Plan 18-07: Supabase MFA).
"""

import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.api.deps import require_admin_aal2
from app.limiter import limiter
from app.models.plan import Plan
from app.repositories.plan_repo import PlanRepository
from app.schemas.billing import PlanCreate, PlanUpdate, PlanResponse
from app.services.plan_service import PlanService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/admin/plans", tags=["admin-plans"])


def _get_plan_service(session: AsyncSession) -> PlanService:
    """Factory for PlanService with injected repository."""
    return PlanService(PlanRepository(session))


@router.get("/", response_model=list[PlanResponse])
@limiter.limit("20/minute")
async def list_plans(
    request: Request,
    session: AsyncSession = Depends(get_db),
    admin_payload: dict = Depends(require_admin_aal2),
):
    """List all plans (including inactive) for admin view.

    Per D-07: Admin sees all plans to manage them, not just active ones.
    """
    result = await session.execute(
        select(Plan).order_by(Plan.display_order)
    )
    plans = list(result.scalars().all())
    return plans


@router.post("/", response_model=PlanResponse, status_code=201)
@limiter.limit("20/minute")
async def create_plan(
    request: Request,
    data: PlanCreate,
    session: AsyncSession = Depends(get_db),
    admin_payload: dict = Depends(require_admin_aal2),
):
    """Create a new plan with validated input (T-12-07).

    Per D-07: Admin can create plans via CRUD in the admin panel.
    Slug uniqueness enforced. Only operator can create plans.
    """
    service = _get_plan_service(session)
    try:
        plan = await service.create_plan(data)
        await session.commit()
        await session.refresh(plan)
        return plan
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))


@router.put("/{plan_id}", response_model=PlanResponse)
@limiter.limit("20/minute")
async def update_plan(
    plan_id: int,
    request: Request,
    data: PlanUpdate,
    session: AsyncSession = Depends(get_db),
    admin_payload: dict = Depends(require_admin_aal2),
):
    """Update an existing plan's fields.

    Per D-07: Admin can edit plan limits and pricing.
    """
    service = _get_plan_service(session)
    try:
        plan = await service.update_plan(plan_id, data)
        await session.commit()
        await session.refresh(plan)
        return plan
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.patch("/{plan_id}/deactivate", response_model=PlanResponse)
@limiter.limit("20/minute")
async def deactivate_plan(
    plan_id: int,
    request: Request,
    session: AsyncSession = Depends(get_db),
    admin_payload: dict = Depends(require_admin_aal2),
):
    """Deactivate a plan (set is_active=False).

    Per D-07: Admin can deactivate plans. Existing subscriptions are
    not affected -- only prevents new signups on this plan.
    """
    service = _get_plan_service(session)
    try:
        plan = await service.deactivate_plan(plan_id)
        await session.commit()
        await session.refresh(plan)
        return plan
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
