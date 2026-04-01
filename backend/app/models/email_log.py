import datetime
import enum

from sqlalchemy import Enum, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class EmailType(str, enum.Enum):
    INCIDENT_NOTIFICATION = "incident_notification"
    MONTHLY_STATUS = "monthly_status"


class EmailStatus(str, enum.Enum):
    SENT = "sent"
    FAILED = "failed"


class EmailLog(Base):
    __tablename__ = "email_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("clients.id", ondelete="CASCADE"), index=True
    )
    alert_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("alerts.id", ondelete="SET NULL"), nullable=True, index=True
    )
    type: Mapped[EmailType] = mapped_column(
        Enum(EmailType, values_callable=lambda x: [e.value for e in x])
    )
    recipient_email: Mapped[str] = mapped_column(String(255))
    subject: Mapped[str] = mapped_column(String(500))
    body: Mapped[str] = mapped_column(Text)
    status: Mapped[EmailStatus] = mapped_column(
        Enum(EmailStatus, values_callable=lambda x: [e.value for e in x])
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    sent_at: Mapped[datetime.datetime] = mapped_column(server_default=func.now())
    sent_by: Mapped[str] = mapped_column(String(20))  # "operator" or "system"
    created_at: Mapped[datetime.datetime] = mapped_column(
        server_default=func.now(), index=True
    )
