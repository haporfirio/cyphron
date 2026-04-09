"""Repository for AI summary data access."""
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ai_summary import AiSummary


class AiSummaryRepository:
    """Async repository for AiSummary CRUD operations."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def save_summary(
        self,
        client_id: int,
        summary_type: str,
        content: str,
        model_used: str,
        alert_id: int | None = None,
    ) -> AiSummary:
        """Insert a new AI summary."""
        summary = AiSummary(
            client_id=client_id,
            summary_type=summary_type,
            content=content,
            model_used=model_used,
            alert_id=alert_id,
        )
        self.session.add(summary)
        await self.session.flush()
        return summary

    async def get_latest_daily(self, client_id: int) -> AiSummary | None:
        """Return the most recent daily summary for a client."""
        stmt = (
            select(AiSummary)
            .where(
                AiSummary.client_id == client_id,
                AiSummary.summary_type == "daily",
            )
            .order_by(desc(AiSummary.generated_at))
            .limit(1)
        )
        row = await self.session.execute(stmt)
        return row.scalar_one_or_none()

    async def get_for_alert(self, alert_id: int) -> AiSummary | None:
        """Return the on-demand summary for a specific alert."""
        stmt = (
            select(AiSummary)
            .where(
                AiSummary.alert_id == alert_id,
                AiSummary.summary_type == "on_demand",
            )
            .order_by(desc(AiSummary.generated_at))
            .limit(1)
        )
        row = await self.session.execute(stmt)
        return row.scalar_one_or_none()

    async def get_for_alerts_batch(self, alert_ids: list[int]) -> dict[int, AiSummary]:
        """Return on-demand summaries for a batch of alert IDs (avoids N+1)."""
        if not alert_ids:
            return {}
        stmt = (
            select(AiSummary)
            .where(
                AiSummary.alert_id.in_(alert_ids),
                AiSummary.summary_type == "on_demand",
            )
        )
        result = await self.session.execute(stmt)
        summaries = result.scalars().all()
        # Keep latest per alert_id
        by_alert: dict[int, AiSummary] = {}
        for s in summaries:
            if s.alert_id not in by_alert or s.generated_at > by_alert[s.alert_id].generated_at:
                by_alert[s.alert_id] = s
        return by_alert

    async def get_daily_history(self, client_id: int, limit: int = 30) -> list[AiSummary]:
        """Return daily summary history for a client, newest first."""
        stmt = (
            select(AiSummary)
            .where(
                AiSummary.client_id == client_id,
                AiSummary.summary_type == "daily",
            )
            .order_by(desc(AiSummary.generated_at))
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_monthly_advisors(self, client_id: int, limit: int = 12) -> list[AiSummary]:
        """Return monthly advisor summaries for a client, newest first."""
        stmt = (
            select(AiSummary)
            .where(
                AiSummary.client_id == client_id,
                AiSummary.summary_type == "monthly_advisor",
            )
            .order_by(desc(AiSummary.generated_at))
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
