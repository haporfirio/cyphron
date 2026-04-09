"""Subscription model — tracks Stripe subscription lifecycle (D-11/D-12)."""

import datetime

from sqlalchemy import String, Integer, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin


class Subscription(TimestampMixin, Base):
    __tablename__ = "subscriptions"

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(
        ForeignKey("clients.id", ondelete="CASCADE"), unique=True, index=True
    )
    plan_id: Mapped[int] = mapped_column(
        ForeignKey("plans.id"), index=True
    )
    stripe_customer_id: Mapped[str] = mapped_column(
        String(255), unique=True, index=True
    )
    stripe_subscription_id: Mapped[str | None] = mapped_column(
        String(255), unique=True, nullable=True, index=True
    )
    # status values: pending | active | trialing | past_due | unpaid | canceled
    status: Mapped[str] = mapped_column(
        String(20), default="pending", server_default="pending"
    )
    current_period_end: Mapped[datetime.datetime | None] = mapped_column(
        DateTime, nullable=True
    )
    grace_expires_at: Mapped[datetime.datetime | None] = mapped_column(
        DateTime, nullable=True
    )
    canceled_at: Mapped[datetime.datetime | None] = mapped_column(
        DateTime, nullable=True
    )

    client: Mapped["Client"] = relationship()  # noqa: F821
    plan: Mapped["Plan"] = relationship()  # noqa: F821
