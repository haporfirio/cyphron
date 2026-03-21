import datetime
from sqlalchemy import String, ForeignKey, JSON, Float, Integer, func
from sqlalchemy.orm import Mapped, mapped_column
from .base import Base


class MonitorResult(Base):
    __tablename__ = "monitor_results"

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id", ondelete="CASCADE"), index=True)
    monitor_type: Mapped[str] = mapped_column(String(50), index=True)  # "uptime", "ssl", "domain", "blacklist"
    target: Mapped[str] = mapped_column(String(2048))  # URL, domain, or IP
    status: Mapped[str] = mapped_column(String(50))  # "up", "down", "ok", "warning", "critical", "clean", "listed"
    response_time_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    status_code: Mapped[int | None] = mapped_column(Integer, nullable=True)
    details: Mapped[dict | None] = mapped_column(type_=JSON, nullable=True)
    checked_at: Mapped[datetime.datetime] = mapped_column(server_default=func.now(), index=True)
