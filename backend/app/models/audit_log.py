"""AuditLog model for tracking mutating operations (HARD-05)."""
import datetime

from sqlalchemy import String, Integer, JSON, func
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True)
    action: Mapped[str] = mapped_column(String(50))  # "create", "update", "delete", "login", "logout", "generate", "resolve"
    resource_type: Mapped[str] = mapped_column(String(50))  # "client", "alert", "report", "config", "session", "api_key"
    resource_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ip_address: Mapped[str] = mapped_column(String(45))  # IPv6 max length
    details: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(
        server_default=func.now(), index=True
    )
