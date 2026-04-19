from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.limiter import limiter

from app.database import get_db
from app.api.deps import require_admin_aal2
from app.repositories.alert_repo import AlertRepository
from app.services.alert_service import AlertService
from app.schemas.alert import (
    AiSummaryEmbedded,
    AlertResponse,
    AlertUpdateRequest,
    AlertListResponse,
    AlertSummary,
)
from app.utils.audit import record_audit

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


@router.get("/", response_model=AlertListResponse)
async def list_alerts(
    client_id: int | None = Query(None),
    severity: str | None = Query(None),
    status: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    session: AsyncSession = Depends(get_db),
    admin_payload: dict = Depends(require_admin_aal2),
):
    """List alerts with optional filters by client, severity, and status."""
    service = AlertService(AlertRepository(session))
    alerts, total = await service.list_alerts(client_id, severity, status, limit, offset)

    alert_responses = []
    for alert in alerts:
        alert_responses.append(
            AlertResponse(
                id=alert.id,
                client_id=alert.client_id,
                client_name=alert.client.name if alert.client else "Unknown",
                severity=alert.severity,
                status=alert.status,
                alert_type=alert.alert_type,
                title=alert.title,
                description=alert.description,
                technical_data=alert.technical_data,
                recommended_action=alert.recommended_action,
                operator_notes=alert.operator_notes,
                created_at=alert.created_at,
                read_at=alert.read_at,
                resolved_at=alert.resolved_at,
            )
        )

    return AlertListResponse(alerts=alert_responses, total=total)


@router.get("/summary", response_model=AlertSummary)
async def alert_summary(
    client_id: int | None = Query(None),
    session: AsyncSession = Depends(get_db),
    admin_payload: dict = Depends(require_admin_aal2),
):
    """Get alert counts by severity and status."""
    service = AlertService(AlertRepository(session))
    return await service.get_summary(client_id)


@router.get("/unread-count")
async def unread_count(
    session: AsyncSession = Depends(get_db),
    admin_payload: dict = Depends(require_admin_aal2),
):
    """Get total unread alert count (for nav badge)."""
    service = AlertService(AlertRepository(session))
    count = await service.get_unread_count()
    return {"count": count}


@router.get("/{alert_id}/", response_model=AlertResponse)
async def get_alert(
    alert_id: int,
    session: AsyncSession = Depends(get_db),
    admin_payload: dict = Depends(require_admin_aal2),
):
    """Get full alert detail."""
    service = AlertService(AlertRepository(session))
    alert = await service.get_alert(alert_id)
    return AlertResponse(
        id=alert.id,
        client_id=alert.client_id,
        client_name=alert.client.name if alert.client else "Unknown",
        severity=alert.severity,
        status=alert.status,
        alert_type=alert.alert_type,
        title=alert.title,
        description=alert.description,
        technical_data=alert.technical_data,
        recommended_action=alert.recommended_action,
        operator_notes=alert.operator_notes,
        ai_summary=AiSummaryEmbedded.model_validate(alert.ai_summary) if alert.ai_summary else None,
        created_at=alert.created_at,
        read_at=alert.read_at,
        resolved_at=alert.resolved_at,
    )


class BulkDeleteRequest(BaseModel):
    ids: list[int] = Field(..., min_length=1, max_length=200)


@router.patch("/{alert_id}", response_model=AlertResponse)
@limiter.limit("60/minute")
async def update_alert(
    request: Request,
    alert_id: int,
    data: AlertUpdateRequest,
    session: AsyncSession = Depends(get_db),
    admin_payload: dict = Depends(require_admin_aal2),
):
    """Update alert status and/or operator notes."""
    service = AlertService(AlertRepository(session))
    alert = await service.update_alert(alert_id, data)
    await record_audit(session=session, user_id=admin_payload.get("sub"), action="update", resource_type="alert", resource_id=alert_id, ip_address=request.client.host if request.client else "unknown")
    return AlertResponse(
        id=alert.id,
        client_id=alert.client_id,
        client_name=alert.client.name if alert.client else "Unknown",
        severity=alert.severity,
        status=alert.status,
        alert_type=alert.alert_type,
        title=alert.title,
        description=alert.description,
        technical_data=alert.technical_data,
        recommended_action=alert.recommended_action,
        operator_notes=alert.operator_notes,
        created_at=alert.created_at,
        read_at=alert.read_at,
        resolved_at=alert.resolved_at,
    )


@router.delete("/bulk", status_code=200)
@limiter.limit("60/minute")
async def bulk_delete_alerts(
    request: Request,
    data: BulkDeleteRequest,
    session: AsyncSession = Depends(get_db),
    admin_payload: dict = Depends(require_admin_aal2),
):
    """Delete multiple alerts by IDs."""
    service = AlertService(AlertRepository(session))
    deleted = await service.bulk_delete_alerts(data.ids)
    await record_audit(
        session=session,
        user_id=admin_payload.get("sub"),
        action="delete",
        resource_type="alert",
        ip_address=request.client.host if request.client else "unknown",
        details={"ids": data.ids, "count": deleted},
    )
    return {"deleted": deleted}


@router.delete("/{alert_id}", status_code=204)
@limiter.limit("60/minute")
async def delete_alert(
    request: Request,
    alert_id: int,
    session: AsyncSession = Depends(get_db),
    admin_payload: dict = Depends(require_admin_aal2),
):
    """Delete a single alert."""
    service = AlertService(AlertRepository(session))
    await service.delete_alert(alert_id)
    await record_audit(
        session=session,
        user_id=admin_payload.get("sub"),
        action="delete",
        resource_type="alert",
        resource_id=alert_id,
        ip_address=request.client.host if request.client else "unknown",
    )
