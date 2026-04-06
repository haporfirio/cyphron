"""Add composite indexes for high-volume tables under tenant-scoped queries.

Revision ID: 013
Revises: 012
Create Date: 2026-04-06

Composite index on monitor_results(client_id, checked_at) optimizes
the most common tenant-scoped query pattern: fetching recent results
for a specific client.
"""
from typing import Sequence, Union

from alembic import op

revision: str = "013"
down_revision: Union[str, None] = "012"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index(
        "ix_monitor_results_client_checked",
        "monitor_results",
        ["client_id", "checked_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_monitor_results_client_checked", table_name="monitor_results")
