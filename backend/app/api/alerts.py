from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.limiter import limiter

from app.database import get_db
from app.api.deps import get_current_user
from app.models.alert import Alert
from app.models.email_log import EmailLog, EmailType, EmailStatus
from app.models.user import User
from app.repositories.alert_repo import AlertRepository
from app.services.alert_service import AlertService
from app.schemas.alert import (
    AiSummaryEmbedded,
    AlertResponse,
    AlertUpdateRequest,
    AlertListResponse,
    AlertSummary,
)
from app.schemas.email_log import NotifyRequest, NotifyResponse
from app.utils.audit import record_audit
from app.utils.email import send_incident_notification

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


@router.get("/", response_model=AlertListResponse)
async def list_alerts(
    client_id: int | None = Query(None),
    severity: str | None = Query(None),
    status: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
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
                notification_sent=False,
                client_has_email=bool(alert.client and alert.client.email),
                client_email=alert.client.email if alert.client else None,
            )
        )

    return AlertListResponse(alerts=alert_responses, total=total)


@router.get("/summary", response_model=AlertSummary)
async def alert_summary(
    client_id: int | None = Query(None),
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get alert counts by severity and status."""
    service = AlertService(AlertRepository(session))
    return await service.get_summary(client_id)


@router.get("/unread-count")
async def unread_count(
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get total unread alert count (for nav badge)."""
    service = AlertService(AlertRepository(session))
    count = await service.get_unread_count()
    return {"count": count}


@router.get("/{alert_id}", response_model=AlertResponse)
async def get_alert(
    alert_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get full alert detail."""
    service = AlertService(AlertRepository(session))
    alert = await service.get_alert(alert_id)

    # Check notification status
    notif_result = await session.execute(
        select(EmailLog).where(
            EmailLog.alert_id == alert_id,
            EmailLog.type == EmailType.INCIDENT_NOTIFICATION,
            EmailLog.status == EmailStatus.SENT,
        )
    )
    notification_sent = notif_result.scalar_one_or_none() is not None
    client_has_email = bool(alert.client and alert.client.email)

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
        notification_sent=notification_sent,
        client_has_email=client_has_email,
        client_email=alert.client.email if alert.client else None,
    )


@router.post("/{alert_id}/notify", response_model=NotifyResponse)
@limiter.limit("10/minute")
async def notify_client(
    request: Request,
    alert_id: int,
    payload: NotifyRequest,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Send a manual incident notification email to the client."""
    # Fetch alert with client
    result = await session.execute(
        select(Alert).options(selectinload(Alert.client)).where(Alert.id == alert_id)
    )
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alerta não encontrado")

    client = alert.client
    if not client or not client.email:
        raise HTTPException(status_code=422, detail="Cliente não possui email cadastrado")

    # Check if already notified
    existing = await session.execute(
        select(EmailLog).where(
            EmailLog.alert_id == alert_id,
            EmailLog.type == EmailType.INCIDENT_NOTIFICATION,
            EmailLog.status == EmailStatus.SENT,
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Notificação já enviada para este alerta")

    # Send email
    subject = "Cyphron — Notificação de Segurança"
    log_entry = EmailLog(
        client_id=client.id,
        alert_id=alert_id,
        type=EmailType.INCIDENT_NOTIFICATION,
        recipient_email=client.email,
        subject=subject,
        body=payload.message,
        sent_by="operator",
        status=EmailStatus.SENT,
    )

    try:
        await send_incident_notification(
            recipient_email=client.email,
            subject=subject,
            body=payload.message,
        )
    except Exception as e:
        log_entry.status = EmailStatus.FAILED
        log_entry.error_message = str(e)[:500]
        session.add(log_entry)
        await session.commit()
        raise HTTPException(status_code=500, detail="Falha ao enviar email")

    session.add(log_entry)
    await session.commit()
    await session.refresh(log_entry)

    await record_audit(
        session=session,
        user_id=current_user.id,
        action="notify",
        resource_type="alert",
        resource_id=alert_id,
        ip_address=request.client.host if request.client else "unknown",
        details={"recipient": client.email},
    )

    return NotifyResponse(status="sent", email_log_id=log_entry.id)


class BulkDeleteRequest(BaseModel):
    ids: list[int] = Field(..., min_length=1, max_length=200)


@router.patch("/{alert_id}", response_model=AlertResponse)
@limiter.limit("60/minute")
async def update_alert(
    request: Request,
    alert_id: int,
    data: AlertUpdateRequest,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update alert status and/or operator notes."""
    service = AlertService(AlertRepository(session))
    alert = await service.update_alert(alert_id, data)
    await record_audit(session=session, user_id=current_user.id, action="update", resource_type="alert", resource_id=alert_id, ip_address=request.client.host if request.client else "unknown")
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
        notification_sent=False,
        client_has_email=bool(alert.client and alert.client.email),
        client_email=alert.client.email if alert.client else None,
    )


@router.delete("/bulk", status_code=200)
@limiter.limit("60/minute")
async def bulk_delete_alerts(
    request: Request,
    data: BulkDeleteRequest,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete multiple alerts by IDs."""
    service = AlertService(AlertRepository(session))
    deleted = await service.bulk_delete_alerts(data.ids)
    await record_audit(
        session=session,
        user_id=current_user.id,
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
    current_user: User = Depends(get_current_user),
):
    """Delete a single alert."""
    service = AlertService(AlertRepository(session))
    await service.delete_alert(alert_id)
    await record_audit(
        session=session,
        user_id=current_user.id,
        action="delete",
        resource_type="alert",
        resource_id=alert_id,
        ip_address=request.client.host if request.client else "unknown",
    )
