"""Subscription repository — queries for subscription management."""

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.subscription import Subscription
from app.models.plan import Plan


class SubscriptionRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_client_id(self, client_id: int) -> Subscription | None:
        """Get subscription for a client, eagerly loading plan."""
        result = await self.session.execute(
            select(Subscription)
            .options(selectinload(Subscription.plan))
            .where(Subscription.client_id == client_id)
        )
        return result.scalar_one_or_none()

    async def get_by_stripe_subscription_id(
        self, stripe_sub_id: str
    ) -> Subscription | None:
        """Get subscription by Stripe subscription ID, eagerly loading plan."""
        result = await self.session.execute(
            select(Subscription)
            .options(selectinload(Subscription.plan))
            .where(Subscription.stripe_subscription_id == stripe_sub_id)
        )
        return result.scalar_one_or_none()

    async def get_by_stripe_customer_id(
        self, customer_id: str
    ) -> Subscription | None:
        """Get subscription by Stripe customer ID."""
        result = await self.session.execute(
            select(Subscription)
            .where(Subscription.stripe_customer_id == customer_id)
        )
        return result.scalar_one_or_none()

    async def create(self, data: dict) -> Subscription:
        """Create a new subscription."""
        subscription = Subscription(**data)
        self.session.add(subscription)
        await self.session.flush()
        return subscription

    async def update_status(
        self, sub: Subscription, status: str, **kwargs
    ) -> Subscription:
        """Update subscription status and optional fields."""
        sub.status = status
        for key, value in kwargs.items():
            setattr(sub, key, value)
        await self.session.flush()
        return sub

    async def count_active(self) -> int:
        """Count subscriptions with active-like status."""
        result = await self.session.scalar(
            select(func.count(Subscription.id)).where(
                Subscription.status.in_(["active", "trialing", "past_due"])
            )
        )
        return result or 0
