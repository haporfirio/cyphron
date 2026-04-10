"""Enable RLS and create tenant isolation policy for subscriptions table.

Revision ID: 017
Revises: 016
Create Date: 2026-04-09

The subscriptions table was created in migration 016 but was not included
in the original RLS migrations (010/012). This closes the gap per SEC-02.
The table has client_id column and needs tenant isolation.

Note: plans, stripe_events, and invitations tables do NOT need RLS:
- plans: global catalog, no client_id
- stripe_events: webhook idempotency log, no client_id
- invitations: admin-created, consumed once via activate endpoint, no client_id
"""
from typing import Sequence, Union

from alembic import op

revision: str = "017"
down_revision: Union[str, None] = "016"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Enable RLS on subscriptions
    op.execute("ALTER TABLE subscriptions ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE subscriptions FORCE ROW LEVEL SECURITY")

    # Create tenant isolation policy (same pattern as migration 012)
    op.execute("""
        CREATE POLICY tenant_isolation_subscriptions ON subscriptions
            FOR ALL
            TO authenticated
            USING (client_id = current_setting('app.current_tenant', true)::int)
            WITH CHECK (client_id = current_setting('app.current_tenant', true)::int)
    """)


def downgrade() -> None:
    op.execute("DROP POLICY IF EXISTS tenant_isolation_subscriptions ON subscriptions")
    op.execute("ALTER TABLE subscriptions NO FORCE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE subscriptions DISABLE ROW LEVEL SECURITY")
