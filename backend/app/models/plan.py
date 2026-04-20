"""Plan model — flexible N-tier pricing with configurable limits (D-05)."""

import datetime

from sqlalchemy import String, Integer, Boolean, JSON, func, text
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, TimestampMixin


class Plan(TimestampMixin, Base):
    __tablename__ = "plans"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    stripe_price_id: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )
    # One-time Stripe Price ID charged as the setup fee at checkout. The
    # recurring subscription uses trial_period_days=30 so the client pays
    # only the setup on day 0, then monthly_price_cents from day 30 onward.
    stripe_setup_price_id: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )
    setup_fee_cents: Mapped[int] = mapped_column(
        Integer, default=0
    )  # R$4500 = 450000
    monthly_price_cents: Mapped[int] = mapped_column(
        Integer, default=0
    )  # R$600 = 60000
    max_domains: Mapped[int] = mapped_column(Integer, default=5)
    max_endpoints: Mapped[int] = mapped_column(Integer, default=10)
    monitor_interval_minutes: Mapped[int] = mapped_column(Integer, default=3)
    features: Mapped[dict | None] = mapped_column(
        JSON, nullable=True
    )  # Future extensibility
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default=text("true")
    )
    display_order: Mapped[int] = mapped_column(Integer, default=0)
