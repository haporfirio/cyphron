"""Extend Client model: rename contact_email to email, add email preferences and setup_status (INFRA-08).

Revision ID: 008
Revises: 007
Create Date: 2026-03-26
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "008"
down_revision: Union[str, None] = "007"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Rename contact_email -> email (D-15)
    op.alter_column("clients", "contact_email", new_column_name="email")

    # Add email preference booleans (D-16)
    op.add_column(
        "clients",
        sa.Column(
            "email_alerts_enabled",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
    )
    op.add_column(
        "clients",
        sa.Column(
            "email_report_enabled",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
    )

    # Add setup_status as String with check constraint (D-16, D-17)
    op.add_column(
        "clients",
        sa.Column(
            "setup_status",
            sa.String(20),
            server_default="pending",
            nullable=False,
        ),
    )
    op.create_check_constraint(
        "ck_clients_setup_status",
        "clients",
        sa.column("setup_status").in_(["pending", "active", "suspended"]),
    )


def downgrade() -> None:
    op.drop_constraint("ck_clients_setup_status", "clients", type_="check")
    op.drop_column("clients", "setup_status")
    op.drop_column("clients", "email_report_enabled")
    op.drop_column("clients", "email_alerts_enabled")
    op.alter_column("clients", "email", new_column_name="contact_email")
