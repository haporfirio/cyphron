"""Repository for security score queries (async for API routes)."""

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
