"""Client alerts endpoint (Phase 10).

Lists alerts for authenticated client with severity filter.
Per D-04: includes recommended_action for inline remediation.
Per Pitfall 1: client_id from JWT, never from URL params.
"""
import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.api.deps import get_current_client_user
from app.models.client_user import ClientUser
from app.models.alert import AlertSeverity
from app.repositories.alert_repo import AlertRepository
from app.repositories.ai_summary_repo import AiSummaryRepository
from app.schemas.client_dashboard import ClientAlertsResponse, ClientAlertData

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/alerts", tags=["client-alerts"])


@router.get("", response_model=ClientAlertsResponse)
async def client_alerts(
    client_user: ClientUser = Depends(get_current_client_user),
    session: AsyncSession = Depends(get_db),
    severity: str | None = Query(None, description="Filter: critical, high, medium, low, info"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    """List alerts for authenticated client. Per REMED-02: includes remediation data."""
    client_id = client_user.client_id
    alert_repo = AlertRepository(session)

    sev_filter = None
    if severity:
        try:
            sev_filter = AlertSeverity(severity)
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail=f"Severidade invalida: {severity}. Valores aceitos: critical, high, medium, low, info",
            )

    alerts, total = await alert_repo.find_all(
        client_id=client_id,
        severity=sev_filter,
        limit=limit,
        offset=offset,
    )

    # Enrich with AI remediation via batch query (avoids N+1)
    ai_repo = AiSummaryRepository(session)
    alert_ids = [a.id for a in alerts]
    ai_remediation_map = await ai_repo.get_for_alerts_batch(alert_ids)

    alert_list = [
        ClientAlertData(
            id=a.id,
            title=a.title,
            description=a.description,
            severity=a.severity.value if hasattr(a.severity, "value") else str(a.severity),
            status=a.status.value if hasattr(a.status, "value") else str(a.status),
            alert_type=a.alert_type,
            recommended_action=(
                ai_remediation_map[a.id].content
                if a.id in ai_remediation_map
                else a.recommended_action
            ),
            created_at=a.created_at,
            resolved_at=a.resolved_at,
        )
        for a in alerts
    ]

    return ClientAlertsResponse(alerts=alert_list, total=total)
