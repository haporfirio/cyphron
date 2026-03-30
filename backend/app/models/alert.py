import datetime
import enum

from sqlalchemy import String, ForeignKey, Text, Enum, JSON, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


class AlertSeverity(str, enum.Enum):
    INFO = "info"
    HIGH = "high"
    CRITICAL = "critical"


class AlertStatus(str, enum.Enum):
    UNREAD = "unread"
    READ = "read"
    RESOLVED = "resolved"


class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id", ondelete="CASCADE"))
    severity: Mapped[AlertSeverity] = mapped_column(
        Enum(AlertSeverity, values_callable=lambda x: [e.value for e in x])
    )
    status: Mapped[AlertStatus] = mapped_column(
        Enum(AlertStatus, values_callable=lambda x: [e.value for e in x]),
        default=AlertStatus.UNREAD,
    )
    alert_type: Mapped[str] = mapped_column(String(100))
    title: Mapped[str] = mapped_column(String(500))
    description: Mapped[str] = mapped_column(Text)
    technical_data: Mapped[dict | None] = mapped_column(type_=JSON, nullable=True)
    recommended_action: Mapped[str | None] = mapped_column(Text, nullable=True)
    operator_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(server_default=func.now())
    read_at: Mapped[datetime.datetime | None] = mapped_column(nullable=True)
    resolved_at: Mapped[datetime.datetime | None] = mapped_column(nullable=True)

    client: Mapped["Client"] = relationship(back_populates="alerts")
    ai_summary: Mapped["AiSummary | None"] = relationship(uselist=False, foreign_keys="[AiSummary.alert_id]")
