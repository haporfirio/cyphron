"""Per-(client, alert_type) cooldown for alert email delivery.

A row is upserted every time send_grouped_alert_email delivers a message
for that (client_id, alert_type) pair. Subsequent invocations within the
cooldown window skip those types so a recurring problem (e.g. uptime_down
that repeatedly flaps) cannot spam the client's inbox with near-identical
messages.
"""

import datetime

from sqlalchemy import String, Integer, ForeignKey, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class AlertEmailCooldown(Base):
    __tablename__ = "alert_email_cooldowns"

    client_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("clients.id", ondelete="CASCADE"),
        primary_key=True,
    )
    alert_type: Mapped[str] = mapped_column(String(100), primary_key=True)
    last_sent_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, server_default=func.current_timestamp(), nullable=False
    )
