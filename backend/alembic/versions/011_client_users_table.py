"""Create client_users table for multi-tenant user mapping.

Revision ID: 011
Revises: 010
Create Date: 2026-04-06

Maps Supabase Auth UUIDs to client_id tenant boundaries.
Enables RLS on the new table immediately.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "011"
down_revision: Union[str, None] = "010"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "client_users",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "supabase_uid",
            sa.String(36),
            nullable=False,
            unique=True,
        ),
        sa.Column(
            "client_id",
            sa.Integer(),
            sa.ForeignKey("clients.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column(
            "role",
            sa.String(6),
            nullable=False,
            server_default="owner",
        ),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
        ),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
    )

    # Create indexes
    op.create_index("ix_client_users_supabase_uid", "client_users", ["supabase_uid"], unique=True)
    op.create_index("ix_client_users_client_id", "client_users", ["client_id"])

    # Enable RLS on the new table
    op.execute("ALTER TABLE client_users ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE client_users FORCE ROW LEVEL SECURITY")


def downgrade() -> None:
    op.drop_table("client_users")
