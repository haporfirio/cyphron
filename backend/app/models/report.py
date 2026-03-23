import datetime

from sqlalchemy import String, ForeignKey, JSON, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


class Report(Base):
    __tablename__ = "reports"

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(
        ForeignKey("clients.id", ondelete="CASCADE"), index=True
    )
    period_start: Mapped[datetime.datetime] = mapped_column()
    period_end: Mapped[datetime.datetime] = mapped_column()
    status: Mapped[str] = mapped_column(String(20), default="draft")
    security_score: Mapped[int | None] = mapped_column(nullable=True)
    score_breakdown: Mapped[dict | None] = mapped_column(type_=JSON, nullable=True)
    sections: Mapped[dict] = mapped_column(type_=JSON)
    created_at: Mapped[datetime.datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime.datetime | None] = mapped_column(
        onupdate=func.now(), nullable=True
    )

    client: Mapped["Client"] = relationship(back_populates="reports")
