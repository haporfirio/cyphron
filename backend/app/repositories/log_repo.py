"""Log repository — DB operations for access_logs and log_detections."""

import datetime

from sqlalchemy import select, delete, func, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from app.models.access_log import AccessLog
from app.models.log_detection import LogDetection


class LogRepository:
    """Repository for AccessLog and LogDetection CRUD operations.

    Supports both async (FastAPI endpoint) and sync (Celery tasks) sessions.
    Async methods use self.session (AsyncSession).
    Sync methods accept a Session argument directly.
    """

    def __init__(self, session: AsyncSession):
        self.session = session

    async def bulk_insert_logs(self, logs: list[dict]) -> int:
        """Insert multiple AccessLog records, return count inserted."""
        if not logs:
            return 0
        records = [AccessLog(**log_data) for log_data in logs]
        self.session.add_all(records)
        await self.session.flush()
        return len(records)

    async def get_logs_for_analysis(
        self, client_id: int, since: datetime.datetime, limit: int = 10000
    ) -> list[AccessLog]:
        """Get logs for a client since a given time, for analysis processing."""
        result = await self.session.execute(
            select(AccessLog)
            .where(
                and_(
                    AccessLog.client_id == client_id,
                    AccessLog.ingested_at >= since,
                )
            )
            .order_by(AccessLog.ingested_at.asc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_volume_in_window(
        self, client_id: int, window_start: datetime.datetime, window_end: datetime.datetime
    ) -> int:
        """Count logs in a time window (for rate spike detection)."""
        result = await self.session.execute(
            select(func.count(AccessLog.id)).where(
                and_(
                    AccessLog.client_id == client_id,
                    AccessLog.ingested_at >= window_start,
                    AccessLog.ingested_at <= window_end,
                )
            )
        )
        return result.scalar_one() or 0

    async def get_baseline_volume(self, client_id: int, days: int = 7) -> float:
        """Get average 5-min volume over N days for baseline comparison."""
        cutoff = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) - datetime.timedelta(days=days)
        result = await self.session.execute(
            select(func.count(AccessLog.id)).where(
                and_(
                    AccessLog.client_id == client_id,
                    AccessLog.ingested_at >= cutoff,
                )
            )
        )
        total_logs = result.scalar_one() or 0
        # Number of 5-min windows in N days
        windows = (days * 24 * 60) / 5
        return total_logs / windows if windows > 0 else 0.0

    async def get_recent_detections(
        self, client_id: int, limit: int = 20
    ) -> list[LogDetection]:
        """Get recent log detections for a client."""
        result = await self.session.execute(
            select(LogDetection)
            .where(LogDetection.client_id == client_id)
            .order_by(LogDetection.detected_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def insert_detection(self, detection: dict) -> LogDetection:
        """Insert one LogDetection record."""
        record = LogDetection(**detection)
        self.session.add(record)
        await self.session.flush()
        return record

    async def get_volume_sparkline(
        self, client_id: int, hours: int = 24, bucket_minutes: int = 5
    ) -> list[dict]:
        """Get log volume in time buckets for sparkline display.

        Returns up to 288 entries (24h / 5min) with ISO date+time keys
        ("YYYY-MM-DD HH:MM") and pre-filled zero counts for empty slots.
        """
        since = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) - datetime.timedelta(hours=hours)
        result = await self.session.execute(
            select(AccessLog.ingested_at)
            .where(
                and_(
                    AccessLog.client_id == client_id,
                    AccessLog.ingested_at >= since,
                )
            )
            .order_by(AccessLog.ingested_at.asc())
        )
        rows = result.scalars().all()

        # Bucket into time windows with date dimension
        buckets: dict[str, int] = {}
        for ts in rows:
            # Round down to nearest bucket
            minute = (ts.minute // bucket_minutes) * bucket_minutes
            key = ts.replace(minute=minute, second=0, microsecond=0).strftime("%Y-%m-%d %H:%M")
            buckets[key] = buckets.get(key, 0) + 1

        # Pre-fill all expected time slots with zero counts
        all_slots: dict[str, int] = {}
        current = since.replace(minute=(since.minute // bucket_minutes) * bucket_minutes, second=0, microsecond=0)
        end = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
        while current <= end:
            slot_key = current.strftime("%Y-%m-%d %H:%M")
            all_slots[slot_key] = buckets.get(slot_key, 0)
            current += datetime.timedelta(minutes=bucket_minutes)

        return [{"time": k, "count": v} for k, v in all_slots.items()]

    async def get_detection_summary(self, client_id: int, hours: int = 24) -> dict:
        """Count detections by type in the last N hours."""
        since = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) - datetime.timedelta(hours=hours)
        result = await self.session.execute(
            select(
                LogDetection.detection_type,
                func.count(LogDetection.id),
            )
            .where(
                and_(
                    LogDetection.client_id == client_id,
                    LogDetection.detected_at >= since,
                )
            )
            .group_by(LogDetection.detection_type)
        )
        return {dtype: count for dtype, count in result.all()}

    async def get_detections_paginated(
        self, client_id: int, hours: int = 24, offset: int = 0, limit: int = 20
    ) -> tuple[list[LogDetection], int]:
        """Get paginated detections for a client in the last N hours."""
        since = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) - datetime.timedelta(hours=hours)
        base_where = and_(
            LogDetection.client_id == client_id,
            LogDetection.detected_at >= since,
        )
        # Count
        count_q = await self.session.execute(
            select(func.count(LogDetection.id)).where(base_where)
        )
        total = count_q.scalar_one() or 0
        # Fetch
        result = await self.session.execute(
            select(LogDetection)
            .where(base_where)
            .order_by(LogDetection.detected_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(result.scalars().all()), total

    async def get_detection_count_by_severity(
        self, client_id: int, hours: int = 24
    ) -> dict:
        """Count detections by severity in the last N hours."""
        since = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) - datetime.timedelta(hours=hours)
        result = await self.session.execute(
            select(
                LogDetection.severity,
                func.count(LogDetection.id),
            )
            .where(
                and_(
                    LogDetection.client_id == client_id,
                    LogDetection.detected_at >= since,
                )
            )
            .group_by(LogDetection.severity)
        )
        return {sev: count for sev, count in result.all()}

    @staticmethod
    def delete_old_logs(db: Session, client_id: int, before: datetime.datetime) -> int:
        """Delete access_logs older than `before` for a client (sync version).

        Used by purge_old_logs Celery task for 90-day retention.
        Returns count of deleted records.
        """
        result = db.execute(
            delete(AccessLog).where(
                and_(
                    AccessLog.client_id == client_id,
                    AccessLog.ingested_at < before,
                )
            )
        )
        return result.rowcount
