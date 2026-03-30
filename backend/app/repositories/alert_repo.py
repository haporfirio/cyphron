import datetime

from sqlalchemy import select, func, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.alert import Alert, AlertSeverity, AlertStatus
from app.models.client import Client
from app.schemas.alert import AlertUpdateRequest, AlertSummary


class AlertRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def find_all(
        self,
        client_id: int | None = None,
        severity: AlertSeverity | None = None,
        status: AlertStatus | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[Alert], int]:
        """Filtered query with total count, ordered by created_at DESC."""
        query = select(Alert).options(selectinload(Alert.client))
        count_query = select(func.count(Alert.id))

        if client_id is not None:
            query = query.where(Alert.client_id == client_id)
            count_query = count_query.where(Alert.client_id == client_id)
        if severity is not None:
            query = query.where(Alert.severity == severity)
            count_query = count_query.where(Alert.severity == severity)
        if status is not None:
            query = query.where(Alert.status == status)
            count_query = count_query.where(Alert.status == status)

        query = query.order_by(Alert.created_at.desc()).limit(limit).offset(offset)

        result = await self.session.execute(query)
        alerts = list(result.scalars().all())

        count_result = await self.session.execute(count_query)
        total = count_result.scalar() or 0

        return alerts, total

    async def find_by_id(self, alert_id: int) -> Alert | None:
        result = await self.session.execute(
            select(Alert)
            .options(selectinload(Alert.client), selectinload(Alert.ai_summary))
            .where(Alert.id == alert_id)
        )
        return result.scalar_one_or_none()

    async def update(self, alert_id: int, data: AlertUpdateRequest) -> Alert:
        alert = await self.find_by_id(alert_id)
        if alert is None:
            raise ValueError(f"Alert {alert_id} not found")

        if data.status is not None:
            alert.status = data.status
            if data.status == AlertStatus.READ and alert.read_at is None:
                alert.read_at = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
            elif data.status == AlertStatus.RESOLVED and alert.resolved_at is None:
                alert.resolved_at = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)

        if data.operator_notes is not None:
            alert.operator_notes = data.operator_notes

        await self.session.commit()
        await self.session.refresh(alert)

        # Reload with client relationship
        return await self.find_by_id(alert_id)

    async def get_summary(self, client_id: int | None = None) -> AlertSummary:
        """Count by severity and unread status, count last 30 days."""
        base = select(func.count(Alert.id))
        if client_id is not None:
            base = base.where(Alert.client_id == client_id)

        # Counts by severity
        critical_result = await self.session.execute(
            base.where(Alert.severity == AlertSeverity.CRITICAL)
        )
        critical_count = critical_result.scalar() or 0

        high_result = await self.session.execute(
            base.where(Alert.severity == AlertSeverity.HIGH)
        )
        high_count = high_result.scalar() or 0

        info_result = await self.session.execute(
            base.where(Alert.severity == AlertSeverity.INFO)
        )
        info_count = info_result.scalar() or 0

        # Unread count
        unread_result = await self.session.execute(
            base.where(Alert.status == AlertStatus.UNREAD)
        )
        unread_count = unread_result.scalar() or 0

        # Last 30 days
        thirty_days_ago = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) - datetime.timedelta(days=30)
        total_30d_result = await self.session.execute(
            base.where(Alert.created_at >= thirty_days_ago)
        )
        total_30d = total_30d_result.scalar() or 0

        return AlertSummary(
            critical_count=critical_count,
            high_count=high_count,
            info_count=info_count,
            unread_count=unread_count,
            total_30d=total_30d,
        )

    async def get_unread_count(self) -> int:
        result = await self.session.execute(
            select(func.count(Alert.id)).where(Alert.status == AlertStatus.UNREAD)
        )
        return result.scalar() or 0

    async def find_recent_by_client(self, client_id: int, limit: int = 3) -> list[Alert]:
        """Get most recent alerts for a specific client."""
        result = await self.session.execute(
            select(Alert)
            .where(Alert.client_id == client_id)
            .order_by(Alert.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def delete(self, alert_id: int) -> bool:
        """Delete a single alert. Returns True if deleted, False if not found."""
        alert = await self.find_by_id(alert_id)
        if alert is None:
            return False
        await self.session.delete(alert)
        await self.session.commit()
        return True

    async def bulk_delete(self, alert_ids: list[int]) -> int:
        """Delete multiple alerts by IDs. Returns count of deleted rows."""
        if not alert_ids:
            return 0
        result = await self.session.execute(
            delete(Alert).where(Alert.id.in_(alert_ids))
        )
        await self.session.commit()
        return result.rowcount
