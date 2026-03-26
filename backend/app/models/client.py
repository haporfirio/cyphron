import datetime

from sqlalchemy import String, ForeignKey, UniqueConstraint, JSON, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


class Client(Base):
    __tablename__ = "clients"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), unique=True)
    email: Mapped[str] = mapped_column(String(255))
    email_alerts_enabled: Mapped[bool] = mapped_column(default=False, server_default=text("false"))
    email_report_enabled: Mapped[bool] = mapped_column(default=False, server_default=text("false"))
    setup_status: Mapped[str] = mapped_column(String(20), default="pending", server_default="pending")
    created_at: Mapped[datetime.datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime.datetime | None] = mapped_column(
        onupdate=func.now(),
        nullable=True,
    )
    api_key: Mapped[str | None] = mapped_column(
        String(64), nullable=True, unique=True, index=True
    )
    expected_countries: Mapped[list | None] = mapped_column(
        type_=JSON, nullable=True
    )  # ["BR", "PT", "US"]
    cloudflare_token: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )
    cloudflare_zone_id: Mapped[str | None] = mapped_column(
        String(64), nullable=True
    )

    domains: Mapped[list["Domain"]] = relationship(
        back_populates="client", cascade="all, delete-orphan", lazy="selectin"
    )
    endpoints: Mapped[list["Endpoint"]] = relationship(
        back_populates="client", cascade="all, delete-orphan", lazy="selectin"
    )
    alerts: Mapped[list["Alert"]] = relationship(
        back_populates="client", cascade="all, delete-orphan", lazy="selectin"
    )
    reports: Mapped[list["Report"]] = relationship(
        back_populates="client", cascade="all, delete-orphan", lazy="selectin"
    )


class Domain(Base):
    __tablename__ = "domains"
    __table_args__ = (UniqueConstraint("client_id", "domain", name="uq_domain_per_client"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id", ondelete="CASCADE"))
    domain: Mapped[str] = mapped_column(String(255))

    client: Mapped["Client"] = relationship(back_populates="domains")


class Endpoint(Base):
    __tablename__ = "endpoints"
    __table_args__ = (UniqueConstraint("client_id", "url", name="uq_endpoint_per_client"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id", ondelete="CASCADE"))
    url: Mapped[str] = mapped_column(String(2048))

    client: Mapped["Client"] = relationship(back_populates="endpoints")
