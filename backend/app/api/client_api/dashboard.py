"""Client dashboard overview endpoint (Phase 10).

Single endpoint returning all overview data for the authenticated client:
security score + trend, health indicators, recent alerts, AI summary.
Per Pitfall 2: batches data for one client, avoids N+1.
Per SEC-01: client_id from JWT only, never from request.
"""
import logging
from fastapi import APIRouter, Depends
from starlette.requests import Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.limiter import limiter

from app.database import get_db
from app.api.deps import get_current_client_user
from app.models.client_user import ClientUser
from app.repositories.score_repo import ScoreRepository
from app.repositories.alert_repo import AlertRepository
from app.repositories.monitor_repo import MonitorRepository
from app.repositories.ai_summary_repo import AiSummaryRepository
from app.services.indicator_service import (
    compute_uptime_indicator,
    compute_ssl_indicator,
    compute_domain_indicator,
    compute_blacklist_indicator,
)
from app.schemas.client_dashboard import (
    ClientOverviewResponse,
    ScoreData,
    ScoreTrendPoint,
    HealthIndicator,
    ClientAlertData,
    AISummaryData,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/dashboard", tags=["client-dashboard"])


def _score_quality_label(score: int) -> str:
    if score >= 80:
        return "Excelente"
    elif score >= 50:
        return "Atencao"
    return "Critico"


@router.get("/overview", response_model=ClientOverviewResponse)
@limiter.limit("60/minute")
async def client_overview(
    request: Request,
    client_user: ClientUser = Depends(get_current_client_user),
    session: AsyncSession = Depends(get_db),
):
    """Single overview endpoint. Per D-02: returns all data for Overview.tsx."""
    client_id = client_user.client_id

    score_repo = ScoreRepository(session)
    alert_repo = AlertRepository(session)
    monitor_repo = MonitorRepository(session)
    ai_repo = AiSummaryRepository(session)

    # Gather data
    score = await score_repo.get_latest(client_id)
    trend_raw = await score_repo.get_trend(client_id, days=30)
    alerts, total_alerts = await alert_repo.find_all(client_id=client_id, limit=5)
    uptime_pct = await monitor_repo.get_uptime_percentage(client_id)
    uptime_result = await monitor_repo.get_latest_result(client_id, "uptime")
    ssl_result = await monitor_repo.get_latest_result(client_id, "ssl")
    domain_result = await monitor_repo.get_latest_result(client_id, "domain")
    blacklist_result = await monitor_repo.get_latest_result(client_id, "blacklist")
    ai_summary = await ai_repo.get_latest_daily(client_id)

    # Compute indicators
    avg_ms = uptime_result.response_time_ms if uptime_result and uptime_result.response_time_ms else 0
    health = {
        "uptime": compute_uptime_indicator(uptime_pct, avg_ms, uptime_result is not None),
        "ssl": compute_ssl_indicator(ssl_result),
        "domain": compute_domain_indicator(domain_result),
        "blacklist": compute_blacklist_indicator(blacklist_result),
    }

    # Format score trend for chart
    trend = [
        ScoreTrendPoint(
            date=s.calculated_at.strftime("%d/%m"),
            score=s.total,
        )
        for s in trend_raw
    ]

    # Score data
    score_data = None
    if score:
        score_data = ScoreData(
            overall_score=score.total,
            calculated_at=score.calculated_at,
            quality_label=_score_quality_label(score.total),
        )

    # Format alerts
    alert_list = [
        ClientAlertData(
            id=a.id,
            title=a.title,
            description=a.description,
            severity=a.severity.value if hasattr(a.severity, "value") else str(a.severity),
            status=a.status.value if hasattr(a.status, "value") else str(a.status),
            alert_type=a.alert_type,
            recommended_action=a.recommended_action,
            created_at=a.created_at,
            resolved_at=a.resolved_at,
        )
        for a in alerts
    ]

    # AI summary
    ai_data = None
    if ai_summary:
        ai_data = AISummaryData(
            id=ai_summary.id,
            content=ai_summary.content,
            summary_type=ai_summary.summary_type,
            generated_at=ai_summary.generated_at,
            model_used=ai_summary.model_used,
        )

    # Greeting based on score
    current_score = score.total if score else None
    has_critical = any(
        (a.severity.value if hasattr(a.severity, "value") else str(a.severity)) == "critical"
        for a in alerts
    )
    if has_critical:
        greeting = "Bem-vindo de volta. Ha alertas criticos que precisam de acao imediata."
    elif current_score is not None and current_score < 80:
        greeting = "Bem-vindo de volta. Alguns itens precisam da sua atencao."
    else:
        greeting = "Bem-vindo de volta. Sua infraestrutura esta segura hoje."

    return ClientOverviewResponse(
        security_score=score_data,
        score_trend=trend,
        health_status={k: HealthIndicator(**v) for k, v in health.items()},
        recent_alerts=alert_list,
        ai_summary=ai_data,
        greeting=greeting,
    )
