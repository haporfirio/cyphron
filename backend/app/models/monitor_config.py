from sqlalchemy import String, ForeignKey, Integer, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from .base import Base


class MonitorConfig(Base):
    __tablename__ = "monitor_configs"

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id", ondelete="CASCADE"), unique=True)
    uptime_interval_minutes: Mapped[int] = mapped_column(Integer, default=3)  # D-14: default 3 min
    blacklist_interval_minutes: Mapped[int] = mapped_column(Integer, default=60)  # D-14: default 1 hour
    telegram_muted: Mapped[bool] = mapped_column(Boolean, default=False)  # D-13: per-client muting
    cve_scan_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    log_analysis_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
