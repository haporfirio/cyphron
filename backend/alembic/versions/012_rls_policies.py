"""Create RLS policies for tenant isolation on all tenant tables.

Revision ID: 012
Revises: 011
Create Date: 2026-04-06

Creates tenant_isolation policies using current_setting('app.current_tenant')
for tables with client_id column, and special policies for clients and
client_users tables. Defense-in-depth per D-07: backend postgres role bypasses
RLS, but policies protect against direct Supabase REST API access.
"""
from typing import Sequence, Union

from alembic import op

revision: str = "012"
down_revision: Union[str, None] = "011"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Tables with a client_id column
CLIENT_ID_TABLES = [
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
    # RLS policies for tables with client_id
    for table in CLIENT_ID_TABLES:
        op.execute(f"""
            CREATE POLICY tenant_isolation_{table} ON {table}
                FOR ALL
                TO authenticated
                USING (client_id = current_setting('app.current_tenant', true)::int)
                WITH CHECK (client_id = current_setting('app.current_tenant', true)::int)
        """)

    # Special policy for clients table (uses id instead of client_id)
    op.execute("""
        CREATE POLICY tenant_isolation_clients ON clients
            FOR ALL
            TO authenticated
            USING (id = current_setting('app.current_tenant', true)::int)
            WITH CHECK (id = current_setting('app.current_tenant', true)::int)
    """)

    # Special policy for client_users table (uses supabase_uid from JWT)
    op.execute("""
        CREATE POLICY tenant_isolation_client_users ON client_users
            FOR ALL
            TO authenticated
            USING (supabase_uid = current_setting('request.jwt.claim.sub', true))
            WITH CHECK (supabase_uid = current_setting('request.jwt.claim.sub', true))
    """)


def downgrade() -> None:
    for table in CLIENT_ID_TABLES + ["clients", "client_users"]:
        op.execute(f"DROP POLICY IF EXISTS tenant_isolation_{table} ON {table}")
