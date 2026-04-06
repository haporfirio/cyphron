"""Enable Row Level Security on all tenant tables.

Revision ID: 010
Revises: 009
Create Date: 2026-04-06

Enables RLS + FORCE RLS on all existing tables that hold tenant data.
This is the prerequisite for migration 012 which creates the actual policies.
"""
from typing import Sequence, Union

from alembic import op

revision: str = "010"
down_revision: Union[str, None] = "009"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# All tables that need RLS (tenant-scoped data)
RLS_TABLES = [
    "clients",
    "domains",
    "endpoints",
    "alerts",
    "monitor_results",
    "monitor_configs",
    "access_logs",
    "log_detections",
    "technologies",
    "cve_findings",
    "cloudflare_snapshots",
    "ai_summaries",
    "reports",
    "security_scores",
    "email_logs",
]


def upgrade() -> None:
    for table in RLS_TABLES:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")


def downgrade() -> None:
    for table in RLS_TABLES:
        op.execute(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")
