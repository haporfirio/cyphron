import datetime

from sqlalchemy import String, ForeignKey, Integer, Text, JSON, func
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class LogDetection(Base):
    __tablename__ = "log_detections"

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(
        ForeignKey("clients.id", ondelete="CASCADE"), index=True
    )
    detection_type: Mapped[str] = mapped_column(String(50))  # sqli, xss, brute_force, traversal, ssrf, rate_spike, geo_anomaly, malicious_ua
    severity: Mapped[str] = mapped_column(String(20))  # info, high, critical
    source_ip: Mapped[str | None] = mapped_column(String(45), nullable=True)
    path: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    description: Mapped[str] = mapped_column(Text)
    matched_pattern: Mapped[str | None] = mapped_column(String(500), nullable=True)
    count: Mapped[int] = mapped_column(Integer, default=1)
    details: Mapped[dict | None] = mapped_column(type_=JSON, nullable=True)
    detected_at: Mapped[datetime.datetime] = mapped_column(server_default=func.now())
