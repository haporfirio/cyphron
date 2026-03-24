"""Maintenance tasks: periodic purge of old data to control database growth."""
import datetime
import logging

from sqlalchemy import delete

from app.celery_app import celery_app
from app.config import settings
from app.database_sync import get_sync_db
from app.models.monitor_result import MonitorResult

logger = logging.getLogger(__name__)


@celery_app.task(name="app.monitors.maintenance.purge_old_monitor_results")
def purge_old_monitor_results():
    """Purge monitor_results older than LOG_RETENTION_DAYS (default 90 days).

    Runs daily at 02:00 UTC. Keeps the database from growing indefinitely.
    """
    with get_sync_db() as db:
        cutoff = datetime.datetime.now(datetime.timezone.utc).replace(
            tzinfo=None
        ) - datetime.timedelta(days=settings.LOG_RETENTION_DAYS)

        result = db.execute(
            delete(MonitorResult).where(MonitorResult.checked_at < cutoff)
        )
        count = result.rowcount

        logger.info(
            f"Monitor results purge complete: {count} records deleted (cutoff: {cutoff})"
        )
