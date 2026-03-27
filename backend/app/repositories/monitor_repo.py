"""Repository for monitor results and config queries (async for API routes)."""
import datetime

_BRT = datetime.timezone(datetime.timedelta(hours=-3))

from sqlalchemy import select, func, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.monitor_result import MonitorResult
from app.models.monitor_config import MonitorConfig
from app.models.operator_settings import OperatorSettings


class MonitorRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_latest_result(self, client_id: int, monitor_type: str) -> MonitorResult | None:
        """Get the most recent result for a client/monitor_type."""
        result = await self.session.execute(
            select(MonitorResult)
            .where(and_(
                MonitorResult.client_id == client_id,
                MonitorResult.monitor_type == monitor_type,
                MonitorResult.status != "error",
            ))
            .order_by(desc(MonitorResult.checked_at))
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def get_uptime_percentage(self, client_id: int, hours: int = 24) -> float | None:
        """Calculate uptime percentage over the last N hours. Returns None when no data."""
        since = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) - datetime.timedelta(hours=hours)
        total_q = await self.session.execute(
            select(func.count(MonitorResult.id)).where(and_(
                MonitorResult.client_id == client_id,
                MonitorResult.monitor_type == "uptime",
                MonitorResult.checked_at >= since,
            ))
        )
        total = total_q.scalar() or 0
        if total == 0:
            return None

        up_q = await self.session.execute(
            select(func.count(MonitorResult.id)).where(and_(
                MonitorResult.client_id == client_id,
                MonitorResult.monitor_type == "uptime",
                MonitorResult.status == "up",
                MonitorResult.checked_at >= since,
            ))
        )
        up = up_q.scalar() or 0
        return round((up / total) * 100, 1)

    async def get_sparkline_data(self, client_id: int, hours: int = 24, limit: int = 48) -> list[dict]:
        """Get response time data points for sparkline (subsampled to limit)."""
        since = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) - datetime.timedelta(hours=hours)
        result = await self.session.execute(
            select(MonitorResult)
            .where(and_(
                MonitorResult.client_id == client_id,
                MonitorResult.monitor_type == "uptime",
                MonitorResult.response_time_ms > 0,
                MonitorResult.checked_at >= since,
            ))
            .order_by(MonitorResult.checked_at.asc())
        )
        rows = result.scalars().all()

        # Subsample if more than limit points
        if len(rows) > limit:
            step = len(rows) / limit
            rows = [rows[int(i * step)] for i in range(limit)]

        return [
            {
                "time": r.checked_at.replace(tzinfo=datetime.timezone.utc).astimezone(_BRT).strftime("%d/%m %H:%M"),
                "ms": round(r.response_time_ms, 1) if r.response_time_ms else 0,
            }
            for r in rows
        ]

    async def get_avg_response_time(self, client_id: int, hours: int = 24) -> float:
        """Average response time in ms over the last N hours."""
        since = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) - datetime.timedelta(hours=hours)
        result = await self.session.execute(
            select(func.avg(MonitorResult.response_time_ms)).where(and_(
                MonitorResult.client_id == client_id,
                MonitorResult.monitor_type == "uptime",
                MonitorResult.status == "up",
                MonitorResult.checked_at >= since,
            ))
        )
        avg = result.scalar()
        return round(avg, 1) if avg else 0.0

    async def get_monitor_config(self, client_id: int) -> MonitorConfig | None:
        result = await self.session.execute(
            select(MonitorConfig).where(MonitorConfig.client_id == client_id)
        )
        return result.scalar_one_or_none()

    async def upsert_monitor_config(self, client_id: int, data: dict) -> MonitorConfig:
        config = await self.get_monitor_config(client_id)
        if config is None:
            config = MonitorConfig(client_id=client_id, **data)
            self.session.add(config)
        else:
            for key, value in data.items():
                setattr(config, key, value)
        await self.session.commit()
        await self.session.refresh(config)
        return config

    async def get_operator_settings(self, user_id: int) -> OperatorSettings | None:
        result = await self.session.execute(
            select(OperatorSettings).where(OperatorSettings.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def upsert_operator_settings(self, user_id: int, data: dict) -> OperatorSettings:
        op_settings = await self.get_operator_settings(user_id)
        if op_settings is None:
            op_settings = OperatorSettings(user_id=user_id, **data)
            self.session.add(op_settings)
        else:
            for key, value in data.items():
                setattr(op_settings, key, value)
        await self.session.commit()
        await self.session.refresh(op_settings)
        return op_settings
