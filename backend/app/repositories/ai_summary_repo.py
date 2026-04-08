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
