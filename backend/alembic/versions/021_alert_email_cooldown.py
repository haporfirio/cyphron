"""Create alert_email_cooldowns table.

Revision ID: 021
Revises: 020
Create Date: 2026-04-20

Per-(client, alert_type) rate limiting for alert emails. A row is upserted
every time send_grouped_alert_email delivers a message; subsequent runs
within the cooldown window filter alerts whose type already has a recent
row here, preventing the same recurring problem (e.g. 'uptime_down' that
keeps flapping in and out of resolved) from spamming the client's inbox.

Primary key is (client_id, alert_type) so lookups during the email task
are index-hit.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "021"
down_revision: Union[str, None] = "020"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "alert_email_cooldowns",
        sa.Column(
            "client_id",
            sa.Integer(),
            sa.ForeignKey("clients.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("alert_type", sa.String(length=100), nullable=False),
        sa.Column(
            "last_sent_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.PrimaryKeyConstraint("client_id", "alert_type"),
    )


def downgrade() -> None:
    op.drop_table("alert_email_cooldowns")
