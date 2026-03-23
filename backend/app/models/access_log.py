import datetime

from sqlalchemy import String, ForeignKey, Integer, Text, Index, func
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class AccessLog(Base):
    __tablename__ = "access_logs"
    __table_args__ = (
        Index("ix_access_logs_client_time", "client_id", "logged_at"),
        Index("ix_access_logs_client_ip", "client_id", "source_ip"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(
        ForeignKey("clients.id", ondelete="CASCADE"), index=True
    )
    source_ip: Mapped[str] = mapped_column(String(45), index=True)
    method: Mapped[str] = mapped_column(String(10))
    path: Mapped[str] = mapped_column(String(2048))
    status_code: Mapped[int] = mapped_column(Integer)
    body_bytes_sent: Mapped[int] = mapped_column(Integer, default=0)
    user_agent: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    referer: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    country_code: Mapped[str | None] = mapped_column(String(2), nullable=True)
    log_format: Mapped[str] = mapped_column(String(20))  # "nginx", "apache", "cloudflare"
    raw_line: Mapped[str | None] = mapped_column(Text, nullable=True)
    logged_at: Mapped[datetime.datetime] = mapped_column()
    ingested_at: Mapped[datetime.datetime] = mapped_column(server_default=func.now())
