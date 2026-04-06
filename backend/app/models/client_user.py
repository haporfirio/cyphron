"""ClientUser model: links Supabase Auth user UUID to tenant (client_id).

Per D-01: tenant_users table maps auth.uid() to client_id.
Supports multiple users per tenant for future MULTI-01/02 (v3.x).
"""
import enum

from sqlalchemy import String, ForeignKey, Enum as SqlEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin


class ClientUserRole(str, enum.Enum):
    OWNER = "owner"      # Created the account, full access
    MEMBER = "member"    # Future: invited team members (v3.x MULTI-01)


class ClientUser(TimestampMixin, Base):
    __tablename__ = "client_users"

    id: Mapped[int] = mapped_column(primary_key=True)
    supabase_uid: Mapped[str] = mapped_column(
        String(36), unique=True, index=True  # Supabase Auth UUID
    )
    client_id: Mapped[int] = mapped_column(
        ForeignKey("clients.id", ondelete="CASCADE"), index=True
    )
    email: Mapped[str] = mapped_column(String(255))
    name: Mapped[str] = mapped_column(String(255))
    role: Mapped[ClientUserRole] = mapped_column(
        SqlEnum(ClientUserRole), default=ClientUserRole.OWNER
    )
    is_active: Mapped[bool] = mapped_column(default=True)

    client: Mapped["Client"] = relationship()
