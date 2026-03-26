"""Repository for audit log operations (HARD-05)."""
import datetime

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditLog


class AuditLogRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, audit: AuditLog) -> AuditLog:
        self.session.add(audit)
        # Do NOT commit -- let the caller's transaction handle it
        return audit

    async def purge_older_than(self, days: int) -> int:
        """Delete audit logs older than N days. Returns count deleted."""
        cutoff = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) - datetime.timedelta(days=days)
        result = await self.session.execute(
            delete(AuditLog).where(AuditLog.created_at < cutoff)
        )
        await self.session.commit()
        return result.rowcount
