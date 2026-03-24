import datetime

from sqlalchemy import String, ForeignKey, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class AiSummary(Base):
    __tablename__ = "ai_summaries"

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(
        ForeignKey("clients.id", ondelete="CASCADE"), index=True
    )
    summary_type: Mapped[str] = mapped_column(String(20))  # "daily", "on_demand"
    content: Mapped[str] = mapped_column(Text)
    model_used: Mapped[str] = mapped_column(String(100))  # e.g. "meta-llama/llama-3.3-70b-instruct"
    alert_id: Mapped[int | None] = mapped_column(
        ForeignKey("alerts.id", ondelete="SET NULL"), nullable=True
    )
    generated_at: Mapped[datetime.datetime] = mapped_column(server_default=func.now())
