import datetime

from sqlalchemy import String, ForeignKey, JSON, func
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class CloudflareSnapshot(Base):
    __tablename__ = "cloudflare_snapshots"

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(
        ForeignKey("clients.id", ondelete="CASCADE"), index=True
    )
    snapshot_type: Mapped[str] = mapped_column(String(30))  # "waf", "ddos", "bots", "bandwidth"
    data: Mapped[dict] = mapped_column(type_=JSON)
    period_start: Mapped[datetime.datetime] = mapped_column()
    period_end: Mapped[datetime.datetime] = mapped_column()
    pulled_at: Mapped[datetime.datetime] = mapped_column(server_default=func.now())
