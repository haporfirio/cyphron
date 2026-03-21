"""Add monitor_results, monitor_configs, and operator_settings tables

Revision ID: 003
Revises: 002
Create Date: 2026-03-21

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "003"
down_revision: Union[str, None] = "002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Monitor results table
    op.create_table(
        "monitor_results",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "client_id",
            sa.Integer(),
            sa.ForeignKey("clients.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("monitor_type", sa.String(50), nullable=False),
        sa.Column("target", sa.String(2048), nullable=False),
        sa.Column("status", sa.String(50), nullable=False),
        sa.Column("response_time_ms", sa.Float(), nullable=True),
        sa.Column("status_code", sa.Integer(), nullable=True),
        sa.Column("details", sa.JSON(), nullable=True),
        sa.Column(
            "checked_at",
            sa.DateTime(),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index("ix_monitor_results_client_id", "monitor_results", ["client_id"])
    op.create_index(
        "ix_monitor_results_monitor_type", "monitor_results", ["monitor_type"]
    )
    op.create_index(
        "ix_monitor_results_checked_at", "monitor_results", ["checked_at"]
    )

    # Monitor configs table (per-client interval settings)
    op.create_table(
        "monitor_configs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "client_id",
            sa.Integer(),
            sa.ForeignKey("clients.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column(
            "uptime_interval_minutes",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("3"),
        ),
        sa.Column(
            "blacklist_interval_minutes",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("60"),
        ),
        sa.Column(
            "telegram_muted",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
    )

    # Operator settings table (Telegram chat_id per operator)
    op.create_table(
        "operator_settings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column("telegram_chat_id", sa.String(50), nullable=True),
        sa.Column(
            "telegram_enabled",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
    )


def downgrade() -> None:
    op.drop_table("operator_settings")
    op.drop_table("monitor_configs")
    op.drop_index("ix_monitor_results_checked_at", table_name="monitor_results")
    op.drop_index("ix_monitor_results_monitor_type", table_name="monitor_results")
    op.drop_index("ix_monitor_results_client_id", table_name="monitor_results")
    op.drop_table("monitor_results")
