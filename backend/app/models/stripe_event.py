"""StripeEvent model — webhook idempotency table."""

import datetime

from sqlalchemy import String, func
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class StripeEvent(Base):
    __tablename__ = "stripe_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    event_id: Mapped[str] = mapped_column(
        String(255), unique=True, index=True
    )
    event_type: Mapped[str] = mapped_column(String(100))
    processed_at: Mapped[datetime.datetime] = mapped_column(
        server_default=func.now()
    )
