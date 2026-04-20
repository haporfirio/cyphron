"""Add stripe_setup_price_id column to plans table.

Revision ID: 020
Revises: 019
Create Date: 2026-04-20

Adds a separate Stripe Price ID for the one-time setup fee. The
existing ``stripe_price_id`` column stays dedicated to the recurring
monthly price; the new column references a one-time product that is
charged upfront while the recurring subscription is held on a
30-day trial (see BillingService.create_checkout_session).

Nullable so plans without a setup fee (or plans created before the
column existed) keep working unchanged.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "020"
down_revision: Union[str, None] = "019"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "plans",
        sa.Column("stripe_setup_price_id", sa.String(length=255), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("plans", "stripe_setup_price_id")
