import datetime

from sqlalchemy import String, ForeignKey, JSON, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


class SecurityScore(Base):
    __tablename__ = "security_scores"

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(
        ForeignKey("clients.id", ondelete="CASCADE"), index=True
    )
    total: Mapped[int] = mapped_column()
    level: Mapped[str] = mapped_column(String(20))
    categories: Mapped[dict] = mapped_column(type_=JSON)
    penalties: Mapped[list] = mapped_column(type_=JSON)
    calculated_at: Mapped[datetime.datetime] = mapped_column(server_default=func.now())

    client: Mapped["Client"] = relationship()
