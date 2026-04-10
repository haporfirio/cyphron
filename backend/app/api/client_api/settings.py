"""Client settings endpoint (Phase 10).

Profile update, notification preferences.
Per AUTH-06: name/email update. Per Pitfall 5: email sync between Supabase and DB.
Per AUTH-08: notification preferences stored in DB for Celery task access (Pitfall 6).
Per AUTH-07: password change handled client-side via Supabase, no backend endpoint needed.
"""
import logging
from fastapi import APIRouter, Depends, HTTPException
from starlette.requests import Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.limiter import limiter

from app.database import get_db
from app.api.deps import get_current_client_user
from app.models.client_user import ClientUser
from app.schemas.client_dashboard import (
    ProfileUpdateRequest,
    ProfileResponse,
    NotificationPreferencesRequest,
    NotificationPreferencesResponse,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/settings", tags=["client-settings"])

VALID_SEVERITY_THRESHOLDS = {"all", "critical", "high", "medium"}


@router.get("/profile", response_model=ProfileResponse)
@limiter.limit("30/minute")
async def get_profile(
    request: Request,
    client_user: ClientUser = Depends(get_current_client_user),
    session: AsyncSession = Depends(get_db),
):
    """Get current profile + notification settings. Per AUTH-06."""
    client = client_user.client
    return ProfileResponse(
        id=client_user.id,
        name=client_user.name,
        email=client_user.email,
        company_name=client.name,
        email_notifications_enabled=client.email_notifications_enabled,
        notification_severity_threshold=client.notification_severity_threshold,
    )


@router.put("/profile", response_model=ProfileResponse)
@limiter.limit("30/minute")
async def update_profile(
    request: Request,
    data: ProfileUpdateRequest,
    client_user: ClientUser = Depends(get_current_client_user),
    session: AsyncSession = Depends(get_db),
):
    """Update profile name/email. Per AUTH-06.
    Note: email change in Supabase Auth must be done client-side via
    supabase.auth.updateUser({email}). This endpoint syncs DB records.
    Per Pitfall 5: keeps ClientUser.email in sync with Supabase auth."""
    if data.name is not None:
        client_user.name = data.name
    if data.email is not None:
        client_user.email = data.email

    await session.commit()
    await session.refresh(client_user)

    client = client_user.client
    return ProfileResponse(
        id=client_user.id,
        name=client_user.name,
        email=client_user.email,
        company_name=client.name,
        email_notifications_enabled=client.email_notifications_enabled,
        notification_severity_threshold=client.notification_severity_threshold,
    )


@router.get("/notifications", response_model=NotificationPreferencesResponse)
@limiter.limit("30/minute")
async def get_notifications(
    request: Request,
    client_user: ClientUser = Depends(get_current_client_user),
    session: AsyncSession = Depends(get_db),
):
    """Get notification preferences. Per AUTH-08."""
    client = client_user.client
    return NotificationPreferencesResponse(
        email_notifications_enabled=client.email_notifications_enabled,
        notification_severity_threshold=client.notification_severity_threshold,
    )


@router.put("/notifications", response_model=NotificationPreferencesResponse)
@limiter.limit("30/minute")
async def update_notifications(
    request: Request,
    data: NotificationPreferencesRequest,
    client_user: ClientUser = Depends(get_current_client_user),
    session: AsyncSession = Depends(get_db),
):
    """Update notification preferences. Per AUTH-08.
    Per Pitfall 6: stored in DB so Celery email tasks can read them."""
    if data.notification_severity_threshold not in VALID_SEVERITY_THRESHOLDS:
        raise HTTPException(
            status_code=400,
            detail=f"Limiar invalido. Valores aceitos: {', '.join(sorted(VALID_SEVERITY_THRESHOLDS))}",
        )

    client = client_user.client
    client.email_notifications_enabled = data.email_notifications_enabled
    client.notification_severity_threshold = data.notification_severity_threshold

    await session.commit()
    await session.refresh(client)

    return NotificationPreferencesResponse(
        email_notifications_enabled=client.email_notifications_enabled,
        notification_severity_threshold=client.notification_severity_threshold,
    )
