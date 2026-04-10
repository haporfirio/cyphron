"""Client AI summaries endpoint (Phase 10).

Daily summary history and monthly advisor summaries.
Per D-03: history of "O que aconteceu" + "O que fazer" summaries.
Per REMED-03: monthly AI Security Advisor with prioritized recommendations.
"""
import logging
from fastapi import APIRouter, Depends, Query
from starlette.requests import Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.limiter import limiter

from app.database import get_db
from app.api.deps import get_current_client_user
from app.models.client_user import ClientUser
from app.repositories.ai_summary_repo import AiSummaryRepository
from app.schemas.client_dashboard import (
    AISummaryHistoryResponse,
    AISummaryData,
    MonthlyAdvisorResponse,
    MonthlyAdvisorData,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/ai-summaries", tags=["client-ai-summaries"])


@router.get("/daily", response_model=AISummaryHistoryResponse)
@limiter.limit("30/minute")
async def daily_summaries(
    request: Request,
    client_user: ClientUser = Depends(get_current_client_user),
    session: AsyncSession = Depends(get_db),
    limit: int = Query(30, ge=1, le=100),
):
    """List daily AI summary history. Per D-03, REMED-01."""
    ai_repo = AiSummaryRepository(session)
    summaries = await ai_repo.get_daily_history(client_user.client_id, limit=limit)

    return AISummaryHistoryResponse(
        summaries=[
            AISummaryData(
                id=s.id,
                content=s.content,
                summary_type=s.summary_type,
                generated_at=s.generated_at,
                model_used=s.model_used,
            )
            for s in summaries
        ]
    )


@router.get("/monthly-advisor", response_model=MonthlyAdvisorResponse)
@limiter.limit("30/minute")
async def monthly_advisors(
    request: Request,
    client_user: ClientUser = Depends(get_current_client_user),
    session: AsyncSession = Depends(get_db),
    limit: int = Query(12, ge=1, le=24),
):
    """List monthly AI Security Advisor summaries. Per REMED-03."""
    ai_repo = AiSummaryRepository(session)
    advisors = await ai_repo.get_monthly_advisors(client_user.client_id, limit=limit)

    return MonthlyAdvisorResponse(
        advisors=[
            MonthlyAdvisorData(
                id=a.id,
                content=a.content,
                generated_at=a.generated_at,
                model_used=a.model_used,
            )
            for a in advisors
        ]
    )
