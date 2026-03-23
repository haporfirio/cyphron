"""Score API: retrieve and recalculate security scores.

SCOR-01: GET returns latest score with breakdown.
SCOR-02: POST triggers on-demand recalculation.
"""

import datetime
import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.models.security_score import SecurityScore
from app.repositories.score_repo import ScoreRepository
from app.services.report_data_service import ReportDataService
from app.services import score_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/scores", tags=["scores"])


@router.get("/{client_id}")
async def get_score(
    client_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get the latest security score for a client."""
    repo = ScoreRepository(session)
    score = await repo.get_latest(client_id)

    if score is None:
        return {
            "total": None,
            "level": None,
            "categories": None,
            "penalties": None,
            "calculated_at": None,
        }

    return {
        "total": score.total,
        "level": score.level,
        "categories": score.categories,
        "penalties": score.penalties,
        "calculated_at": score.calculated_at.isoformat() if score.calculated_at else None,
    }


@router.post("/{client_id}/recalculate")
async def recalculate_score(
    client_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Trigger on-demand score recalculation for a client (D-12)."""
    # Collect data for last 30 days
    now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    period_start = now - datetime.timedelta(days=30)

    data_service = ReportDataService(session)
    report_data = await data_service.collect_report_data(
        client_id, period_start, now
    )

    # Calculate category scores
    cve_summary = report_data["cves"]["summary"]
    detection_counts = report_data["logs"]["detection_counts"]
    uptime_pct = report_data["uptime"]["percentage"]
    ssl_days = report_data["ssl"]["days_remaining"]
    domain_days = report_data["domain"]["days_remaining"]
    blacklist_listed = report_data["blacklist"]["status"] == "listed"

    category_scores = {
        "cve": score_service.calculate_cve_score(cve_summary),
        "logs": score_service.calculate_logs_score(detection_counts),
        "uptime": score_service.calculate_uptime_score(uptime_pct),
        "ssl_domain": score_service.calculate_ssl_domain_score(ssl_days, domain_days),
        "blacklist": score_service.calculate_blacklist_score(blacklist_listed),
    }

    has_critical_cve = cve_summary.get("critical", 0) > 0
    penalties = score_service.detect_penalties(uptime_pct, ssl_days, has_critical_cve)
    result = score_service.calculate_score(category_scores, penalties)

    # Save new score record
    repo = ScoreRepository(session)
    new_score = SecurityScore(
        client_id=client_id,
        total=result["total"],
        level=result["level"],
        categories=result["categories"],
        penalties=result["penalties"],
    )
    new_score = await repo.create(new_score)
    await session.commit()

    return {
        "total": new_score.total,
        "level": new_score.level,
        "categories": new_score.categories,
        "penalties": new_score.penalties,
        "calculated_at": new_score.calculated_at.isoformat() if new_score.calculated_at else None,
    }
