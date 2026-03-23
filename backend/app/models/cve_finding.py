import datetime

from sqlalchemy import String, ForeignKey, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class CveFinding(Base):
    __tablename__ = "cve_findings"
    __table_args__ = (
        UniqueConstraint("client_id", "cve_id", name="uq_cve_per_client"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(
        ForeignKey("clients.id", ondelete="CASCADE"), index=True
    )
    technology_id: Mapped[int] = mapped_column(
        ForeignKey("technologies.id", ondelete="CASCADE")
    )
    cve_id: Mapped[str] = mapped_column(String(20))  # CVE-YYYY-NNNNN
    description: Mapped[str] = mapped_column(Text)
    cvss_score: Mapped[float | None] = mapped_column(nullable=True)
    cvss_severity: Mapped[str | None] = mapped_column(String(20), nullable=True)  # LOW, MEDIUM, HIGH, CRITICAL
    published: Mapped[str | None] = mapped_column(String(30), nullable=True)
    nvd_url: Mapped[str] = mapped_column(String(255))
    found_at: Mapped[datetime.datetime] = mapped_column(server_default=func.now())
    last_checked: Mapped[datetime.datetime] = mapped_column(server_default=func.now())
