"""Invitation model for invite-only client onboarding (Phase 11).

Stores SHA-256 hash of invitation token (never plaintext).
Token expires after 48h, used_at tracks single-use activation.
"""
import datetime

from sqlalchemy import String, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


class Invitation(Base):
    __tablename__ = "invitations"

    id: Mapped[int] = mapped_column(primary_key=True)
    token_hash: Mapped[str] = mapped_column(
        String(64), unique=True, index=True  # SHA-256 hex digest
    )
    email: Mapped[str] = mapped_column(String(255))
    client_id: Mapped[int] = mapped_column(
        ForeignKey("clients.id", ondelete="CASCADE"), index=True
    )
    expires_at: Mapped[datetime.datetime] = mapped_column()
    used_at: Mapped[datetime.datetime | None] = mapped_column(nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(
        server_default=func.now(),
    )

    client: Mapped["Client"] = relationship()
