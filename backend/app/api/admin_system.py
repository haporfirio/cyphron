"""Admin system health endpoint (ADMIN-04).

Returns Celery worker status, Redis connectivity, and beat schedule.
Celery inspect is synchronous -- wrapped in asyncio.to_thread per Pitfall 6
from RESEARCH.md to avoid blocking the event loop.
"""

import asyncio
import logging

import redis
from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.api.deps import require_admin_aal2
from app.limiter import limiter
from app.config import settings
from app.celery_app import celery_app

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/admin/system-health", tags=["admin-system"])


async def _get_celery_status() -> dict:
    """Inspect Celery workers in a thread to avoid blocking the event loop.

    Per Pitfall 6: celery_app.control.inspect() is synchronous.
    Uses asyncio.to_thread() wrapper with per-call 1s + 4s overall budget so
    the dashboard loads fast even when no workers are running on Fly.io.
    """
    def _inspect():
        inspector = celery_app.control.inspect(timeout=1)
        active = inspector.active() or {}
        stats = inspector.stats() or {}
        registered = inspector.registered() or {}
        return {
            "workers": list(stats.keys()),
            "worker_count": len(stats),
            "active_tasks": sum(len(v) for v in active.values()),
            "registered_tasks": list(
                set(task for tasks in registered.values() for task in tasks)
            ),
        }

    try:
        return await asyncio.wait_for(asyncio.to_thread(_inspect), timeout=4)
    except (asyncio.TimeoutError, Exception) as exc:
        logger.warning("Celery inspect failed: %s", str(exc))
        return {
            "workers": [],
            "worker_count": 0,
            "active_tasks": 0,
            "registered_tasks": [],
            "error": "inspect failed",
        }


def _get_redis_status() -> dict:
    """Check Redis connectivity via ping.

    Returns {"connected": True/False}.
    """
    try:
        r = redis.from_url(settings.REDIS_URL, socket_timeout=5)
        connected = r.ping()
        r.close()
        return {"connected": bool(connected)}
    except Exception as exc:
        logger.warning("Redis ping failed: %s", str(exc))
        return {"connected": False, "error": str(exc)}


def _get_beat_schedule() -> list[str]:
    """Get configured Celery Beat schedule task names."""
    return list(celery_app.conf.beat_schedule.keys())


@router.get("/")
@limiter.limit("10/minute")
async def get_system_health(
    request: Request,
    session: AsyncSession = Depends(get_db),
    admin_payload: dict = Depends(require_admin_aal2),
):
    """Return system health status: Celery workers, Redis, beat schedule.

    Per ADMIN-04: Admin can see system health.
    Per T-12-06: Celery inspect wrapped in asyncio.to_thread with 5s timeout.
    Rate limited at 10/min to prevent DoS on inspect calls.
    """
    celery_status = await _get_celery_status()
    redis_status = _get_redis_status()
    beat_schedule = _get_beat_schedule()

    return {
        "celery": celery_status,
        "redis": redis_status,
        "beat_schedule": beat_schedule,
    }
