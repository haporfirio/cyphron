import datetime

from sqlalchemy import String, ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class Technology(Base):
    __tablename__ = "technologies"
    __table_args__ = (
        UniqueConstraint("client_id", "name", "version", name="uq_tech_per_client"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(
        ForeignKey("clients.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(255))  # e.g. "WordPress", "jQuery"
    version: Mapped[str | None] = mapped_column(String(50), nullable=True)
    category: Mapped[str] = mapped_column(String(50))  # "cms", "framework", "js_lib", "server", "language"
    source: Mapped[str] = mapped_column(String(50))  # "header", "html_meta", "js_detection", "path_probe"
    detected_at: Mapped[datetime.datetime] = mapped_column(server_default=func.now())
    last_seen: Mapped[datetime.datetime] = mapped_column(server_default=func.now())
