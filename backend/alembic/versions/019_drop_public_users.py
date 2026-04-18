"""Drop public.users and public.sessions (Phase 18 D-11).

After henrique@cyphron.com has been migrated to Supabase auth.users
(operational task in Plan 18-07 Task 1), and after all admin routes
use ``require_admin_aal2`` (Plan 18-07 Task 3), the public.users and
public.sessions tables are no longer read or written by admin code.

This migration drops them permanently and adapts ``audit_logs`` so
that historical entries (whose ``user_id`` referenced public.users)
remain queryable via a nullable TEXT column. New audit entries from
Supabase-authenticated admins will store the Supabase UUID (string)
instead of the legacy integer FK.

Revision ID: 019
Revises: 018
Create Date: 2026-04-17

WARNING: IRREVERSIBLE. Downgrade is a no-op. Rollback requires full
database restore from Supabase backup.

Operational notes (Phase 18 Plan 18-07 Task 5):
    - DO NOT apply during local dev casually; this is a destructive
      production migration.
    - Apply via the standard backend deploy pipeline, which runs
      ``alembic upgrade head`` against the production Supabase
      Postgres after Henrique has been provisioned in auth.users.
    - Verify via SQL after deploy:
        SELECT table_name
          FROM information_schema.tables
         WHERE table_schema = 'public'
           AND table_name IN ('users', 'sessions');
      Expected: 0 rows.
"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = "019"
down_revision: Union[str, None] = "018"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Drop legacy bcrypt auth tables and adapt audit_logs to Supabase UUIDs.

    Order matters:
      1. Adapt ``audit_logs.user_id`` to nullable TEXT and drop any FK to
         public.users (the legacy integer -> users.id link). This must
         happen BEFORE dropping public.users so the FK can be released
         cleanly even if older PostgreSQL versions complain.
      2. Drop ``public.sessions`` (FK -> public.users with ON DELETE CASCADE).
      3. Drop ``public.users``.
    """
    # 1. audit_logs adaptation. The model name in code is ``audit_logs``
    #    (see backend/app/models/audit_log.py:11). The user_id column was
    #    originally INTEGER NOT NULL referencing public.users.id. We:
    #      - drop any FK constraint to public.users (Phase 18: Supabase UUIDs
    #        replace integer PKs for admin actors)
    #      - allow NULL for system-generated entries (e.g. webhooks)
    #      - widen to TEXT so Supabase UUID strings fit
    op.execute(
        "ALTER TABLE IF EXISTS audit_logs "
        "DROP CONSTRAINT IF EXISTS audit_logs_user_id_fkey"
    )
    op.execute(
        "ALTER TABLE IF EXISTS audit_logs "
        "ALTER COLUMN user_id DROP NOT NULL"
    )
    op.execute(
        "ALTER TABLE IF EXISTS audit_logs "
        "ALTER COLUMN user_id TYPE TEXT USING user_id::TEXT"
    )

    # 2. Drop sessions first (FK -> users with ON DELETE CASCADE).
    op.execute("DROP TABLE IF EXISTS public.sessions CASCADE")

    # 3. Drop users.
    op.execute("DROP TABLE IF EXISTS public.users CASCADE")


def downgrade() -> None:
    """IRREVERSIBLE no-op.

    Rollback is intentionally not implemented:
      - Recreating public.users would not restore lost rows (bcrypt
        hashes, session tokens, FK references).
      - Restoring requires a Supabase point-in-time backup at the
        operational layer, not a schema migration.

    Leaving this as ``pass`` allows ``alembic stamp`` to move the
    revision pointer if absolutely needed, while making it explicit
    that no actual data restoration happens.
    """
    pass
