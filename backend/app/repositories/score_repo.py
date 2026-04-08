"""Repository for security score queries (async for API routes)."""
import datetime

from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.security_score import SecurityScore


class ScoreRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_latest(self, client_id: int) -> SecurityScore | None:
        """Get the most recent security score for a client."""
        result = await self.session.execute(
            select(SecurityScore)
            .where(SecurityScore.client_id == client_id)
            .order_by(desc(SecurityScore.calculated_at))
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def create(self, score: SecurityScore) -> SecurityScore:
        """Add a new security score, flush and refresh, return it."""
        self.session.add(score)
        await self.session.flush()
        await self.session.refresh(score)
        return score

    async def get_trend(self, client_id: int, days: int = 30) -> list[SecurityScore]:
        """Get historical scores for trend chart, most recent first.
        Returns up to `days` records (one per day, last N days)."""
        # WR-04: keep timezone-aware datetime for Supabase/PostgreSQL timestamptz columns
        since = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=days)
        result = await self.session.execute(
            select(SecurityScore)
            .where(
                SecurityScore.client_id == client_id,
                SecurityScore.calculated_at >= since,
            )
            .order_by(SecurityScore.calculated_at.asc())
        )
        return list(result.scalars().all())
