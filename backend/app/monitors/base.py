"""Base utilities for monitor tasks."""
import logging
from app.database_sync import get_sync_db
from app.models.monitor_result import MonitorResult
from app.models.client import Client
from sqlalchemy import select

logger = logging.getLogger(__name__)


def store_result(
    db,
    client_id: int,
    monitor_type: str,
    target: str,
    status: str,
    response_time_ms: float | None = None,
    status_code: int | None = None,
    details: dict | None = None,
) -> MonitorResult:
    """Store a monitor check result."""
    result = MonitorResult(
        client_id=client_id,
        monitor_type=monitor_type,
        target=target,
        status=status,
        response_time_ms=response_time_ms,
        status_code=status_code,
        details=details,
    )
    db.add(result)
    return result


def get_all_clients_with_relations(db):
    """Load all clients with their domains and endpoints."""
    result = db.execute(
        select(Client)
    )
    return list(result.scalars().unique().all())
