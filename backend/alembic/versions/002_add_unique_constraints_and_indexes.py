"""Add unique constraints on domains/endpoints and indexes on alerts

Revision ID: 002
Revises: 001
Create Date: 2026-03-20

"""
from typing import Sequence, Union

from alembic import op

revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Unique constraints to prevent duplicate domains/endpoints per client
    op.create_unique_constraint("uq_domain_per_client", "domains", ["client_id", "domain"])
    op.create_unique_constraint("uq_endpoint_per_client", "endpoints", ["client_id", "url"])

    # Indexes for alert filtering/ordering performance
    op.create_index("ix_alerts_severity", "alerts", ["severity"])
    op.create_index("ix_alerts_status", "alerts", ["status"])
    op.create_index("ix_alerts_created_at", "alerts", ["created_at"])
    op.create_index("ix_alerts_client_id", "alerts", ["client_id"])


def downgrade() -> None:
    op.drop_index("ix_alerts_client_id", table_name="alerts")
    op.drop_index("ix_alerts_created_at", table_name="alerts")
    op.drop_index("ix_alerts_status", table_name="alerts")
    op.drop_index("ix_alerts_severity", table_name="alerts")
    op.drop_constraint("uq_endpoint_per_client", "endpoints", type_="unique")
    op.drop_constraint("uq_domain_per_client", "domains", type_="unique")
