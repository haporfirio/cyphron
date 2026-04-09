"""Plan CRUD business logic (ADMIN-02, D-07).

Handles plan creation with slug generation, uniqueness validation,
updates, and deactivation. Delegates persistence to PlanRepository.
"""

import re

from app.models.plan import Plan
from app.repositories.plan_repo import PlanRepository
from app.schemas.billing import PlanCreate, PlanUpdate


def _slugify(text: str) -> str:
    """Generate URL-friendly slug from text.

    Lowercase, replace spaces with hyphens, strip non-alphanumeric
    except hyphens, collapse multiple hyphens.
    """
    slug = text.lower().strip()
    slug = re.sub(r"[^a-z0-9\s-]", "", slug)
    slug = re.sub(r"[\s]+", "-", slug)
    slug = re.sub(r"-+", "-", slug)
    return slug.strip("-")


class PlanService:
    def __init__(self, plan_repo: PlanRepository):
        self.plan_repo = plan_repo

    async def list_plans(self) -> list[Plan]:
        """List all active plans."""
        return await self.plan_repo.list_active()

    async def create_plan(self, data: PlanCreate) -> Plan:
        """Create a new plan with uniqueness validation.

        Auto-generates slug from name if not provided or if empty.
        Raises ValueError if name or slug already exists.
        """
        slug = data.slug if data.slug else _slugify(data.name)

        # Check uniqueness of name
        existing_name = await self.plan_repo.get_by_slug(
            _slugify(data.name)
        )
        existing_by_name = None
        # Check by exact name -- query all active and find
        from sqlalchemy import select
        from app.models.plan import Plan as PlanModel

        result = await self.plan_repo.session.execute(
            select(PlanModel).where(PlanModel.name == data.name)
        )
        existing_by_name = result.scalar_one_or_none()
        if existing_by_name:
            raise ValueError(f"Plan with name '{data.name}' already exists")

        # Check uniqueness of slug
        existing_slug = await self.plan_repo.get_by_slug(slug)
        if existing_slug:
            raise ValueError(f"Plan with slug '{slug}' already exists")

        plan_data = {
            "name": data.name,
            "slug": slug,
            "monthly_price_cents": data.monthly_price_cents,
            "setup_fee_cents": data.setup_fee_cents,
            "max_domains": data.max_domains,
            "max_endpoints": data.max_endpoints,
            "monitor_interval_minutes": data.monitor_interval_minutes,
            "features": data.features,
            "is_active": data.is_active,
        }
        return await self.plan_repo.create(plan_data)

    async def update_plan(self, plan_id: int, data: PlanUpdate) -> Plan:
        """Update an existing plan with only provided fields.

        Raises ValueError if plan not found.
        """
        plan = await self.plan_repo.get_by_id(plan_id)
        if plan is None:
            raise ValueError(f"Plan with id {plan_id} not found")

        update_data = data.model_dump(exclude_unset=True)
        return await self.plan_repo.update(plan, update_data)

    async def deactivate_plan(self, plan_id: int) -> Plan:
        """Deactivate a plan (set is_active = False).

        Raises ValueError if plan not found.
        """
        plan = await self.plan_repo.get_by_id(plan_id)
        if plan is None:
            raise ValueError(f"Plan with id {plan_id} not found")

        return await self.plan_repo.update(plan, {"is_active": False})
