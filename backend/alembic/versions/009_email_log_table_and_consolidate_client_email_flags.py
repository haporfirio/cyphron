"""Add email_logs table and consolidate client email flags.

Revision ID: 009
Revises: 008
Create Date: 2026-03-30

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "009"
down_revision: Union[str, None] = "008"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Add the new consolidated column
    op.add_column(
        "clients",
        sa.Column(
            "email_notifications_enabled",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
    )

    # 2. Consolidate email flags: new = old_alerts OR old_reports
    op.execute(
        "UPDATE clients SET email_notifications_enabled = "
        "(email_alerts_enabled OR email_report_enabled)"
    )

    # 3. Drop the old columns
    op.drop_column("clients", "email_alerts_enabled")
    op.drop_column("clients", "email_report_enabled")

    # 4. Create email_logs table
    op.create_table(
        "email_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "client_id",
            sa.Integer(),
            sa.ForeignKey("clients.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "alert_id",
            sa.Integer(),
            sa.ForeignKey("alerts.id", ondelete="SET NULL"),
            nullable=True,
            index=True,
        ),
        sa.Column(
            "type",
            sa.Enum("incident_notification", "monthly_status", name="emailtype"),
            nullable=False,
        ),
        sa.Column("recipient_email", sa.String(255), nullable=False),
        sa.Column("subject", sa.String(500), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column(
            "status",
            sa.Enum("sent", "failed", name="emailstatus"),
            nullable=False,
        ),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column(
            "sent_at",
            sa.DateTime(),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("sent_by", sa.String(20), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(),
            server_default=sa.func.now(),
            nullable=False,
            index=True,
        ),
    )


def downgrade() -> None:
    op.drop_table("email_logs")
    op.execute("DROP TYPE IF EXISTS emailtype")
    op.execute("DROP TYPE IF EXISTS emailstatus")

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

    # Restore old flags from consolidated value
    op.execute(
        "UPDATE clients SET email_alerts_enabled = email_notifications_enabled, "
        "email_report_enabled = email_notifications_enabled"
    )

    op.drop_column("clients", "email_notifications_enabled")
