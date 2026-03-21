"""Monitor config and sparkline API. Per D-15: per-client intervals and mute settings."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.repositories.monitor_repo import MonitorRepository
from app.schemas.monitor import MonitorConfigResponse, MonitorConfigUpdate, SparklinePoint

router = APIRouter(prefix="/api/monitors", tags=["monitors"])


@router.get("/config/{client_id}", response_model=MonitorConfigResponse)
async def get_monitor_config(
    client_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get monitor config for a client. Returns defaults if none exists."""
    repo = MonitorRepository(session)
    config = await repo.get_monitor_config(client_id)
    if config is None:
        # Return defaults without persisting
        return MonitorConfigResponse(
            client_id=client_id,
            uptime_interval_minutes=3,
            blacklist_interval_minutes=60,
            telegram_muted=False,
        )
    return MonitorConfigResponse.model_validate(config)


@router.put("/config/{client_id}", response_model=MonitorConfigResponse)
async def update_monitor_config(
    client_id: int,
    data: MonitorConfigUpdate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update monitor config for a client. Creates config if none exists."""
    update_data = data.model_dump(exclude_unset=True)
    if not update_data:
        raise HTTPException(status_code=400, detail="No fields to update")

    repo = MonitorRepository(session)
    config = await repo.upsert_monitor_config(client_id, update_data)
    return MonitorConfigResponse.model_validate(config)


@router.get("/sparkline/{client_id}", response_model=list[SparklinePoint])
async def get_sparkline(
    client_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get 24h response time sparkline data for a client."""
    repo = MonitorRepository(session)
    data = await repo.get_sparkline_data(client_id)
    return [SparklinePoint(**point) for point in data]
