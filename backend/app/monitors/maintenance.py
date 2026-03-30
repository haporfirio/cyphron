"""Maintenance tasks: periodic purge of old data to control database growth."""
import datetime
import logging

from sqlalchemy import delete

from app.celery_app import celery_app
from app.config import settings
from app.database_sync import get_sync_db
from app.models.monitor_result import MonitorResult
from app.models.audit_log import AuditLog
from app.models.session import Session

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


@celery_app.task(name="app.monitors.maintenance.purge_old_audit_logs")
def purge_old_audit_logs():
    """Delete audit logs older than LOG_RETENTION_DAYS (default 90 days, per D-04).

    Runs daily at 02:30 UTC. Ensures audit log table doesn't grow indefinitely.
    """
    with get_sync_db() as db:
        cutoff = datetime.datetime.now(datetime.timezone.utc).replace(
            tzinfo=None
        ) - datetime.timedelta(days=settings.LOG_RETENTION_DAYS)

        result = db.execute(
            delete(AuditLog).where(AuditLog.created_at < cutoff)
        )
        count = result.rowcount

        logger.info(
            f"Audit logs purge complete: {count} records deleted (cutoff: {cutoff})"
        )


@celery_app.task(name="app.monitors.maintenance.purge_expired_sessions")
def purge_expired_sessions():
    """Delete expired sessions daily at 01:30 UTC."""
    with get_sync_db() as db:
        now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
        result = db.execute(
            delete(Session).where(Session.expires_at <= now)
        )
        count = result.rowcount
        logger.info(f"Expired sessions purge complete: {count} sessions deleted")
