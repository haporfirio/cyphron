"""Seed plans.stripe_price_id for the 'completo' plan from env var.

Revision ID: 018
Revises: 017
Create Date: 2026-04-10

Reads STRIPE_PRICE_ID_COMPLETO from environment at upgrade time.
If env var is empty or missing, migration is a no-op (safe for dev
environments without Stripe test keys configured).

Reversible: downgrade clears stripe_price_id back to NULL for slug='completo'.

Phase 14 D-17 — locked decision to use Alembic (not standalone script) for
reproducibility across dev/staging/prod environments.

Security notes (Phase 14 plan 04, T-14-04-B/T-14-04-C):
- Uses SQLAlchemy `bindparams` (parameterized SQL) so even a malicious
  env var cannot inject SQL — it is bound as a literal string.
- Reads env var inside `upgrade()` (not at module import) so the current
  environment at `alembic upgrade head` time is consulted.
- Fresh dev environments without Stripe configured still run cleanly
  (no crash, prints "skipping seed" and returns).
"""
import os
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "018"
down_revision: Union[str, None] = "017"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Populate plans.stripe_price_id for slug='completo' from env var.

    Reads env var INSIDE the function (not at module import) to ensure the
    current environment is consulted at upgrade time, not at file load.
    Uses SQLAlchemy bindparams for safety (SQL injection protection).
    Idempotent: UPDATE WHERE slug='completo' runs safely multiple times.
    """
    price_id = os.getenv("STRIPE_PRICE_ID_COMPLETO", "").strip()
    if not price_id:
        print(
            "018: STRIPE_PRICE_ID_COMPLETO env var not set; "
            "skipping seed (safe no-op)"
        )
        return

    op.execute(
        sa.text(
            "UPDATE plans SET stripe_price_id = :pid WHERE slug = :slug"
        ).bindparams(pid=price_id, slug="completo")
    )
    print(
        f"018: Updated plans.stripe_price_id for slug='completo' -> {price_id}"
    )


def downgrade() -> None:
    """Reset plans.stripe_price_id to NULL for slug='completo'."""
    op.execute(
        sa.text(
            "UPDATE plans SET stripe_price_id = NULL WHERE slug = :slug"
        ).bindparams(slug="completo")
    )
