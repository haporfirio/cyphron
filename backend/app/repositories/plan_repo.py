"""Plan repository — queries for plan management."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.plan import Plan


class PlanRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_active(self) -> list[Plan]:
        """List all active plans ordered by display_order."""
        result = await self.session.execute(
            select(Plan)
            .where(Plan.is_active.is_(True))
            .order_by(Plan.display_order)
        )
        return list(result.scalars().all())

    async def get_by_id(self, plan_id: int) -> Plan | None:
        """Get a plan by its ID."""
        result = await self.session.execute(
            select(Plan).where(Plan.id == plan_id)
        )
        return result.scalar_one_or_none()

    async def get_by_slug(self, slug: str) -> Plan | None:
        """Get a plan by its slug."""
        result = await self.session.execute(
            select(Plan).where(Plan.slug == slug)
        )
        return result.scalar_one_or_none()

    async def create(self, data: dict) -> Plan:
        """Create a new plan."""
        plan = Plan(**data)
        self.session.add(plan)
        await self.session.flush()
        return plan

    async def update(self, plan: Plan, data: dict) -> Plan:
        """Update an existing plan with provided fields."""
        for key, value in data.items():
            if value is not None:
                setattr(plan, key, value)
        await self.session.flush()
        return plan
