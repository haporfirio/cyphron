"""Create billing tables: plans, subscriptions, stripe_events.

Revision ID: 016
Revises: 015
Create Date: 2026-04-09

Plan model with flexible N-tier limits (D-05). Subscription tracks Stripe
lifecycle (D-11/D-12). StripeEvent for webhook idempotency.
Seeds default "Completo" plan per D-06.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "016"
down_revision: Union[str, None] = "015"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # --- plans table ---
    op.create_table(
        "plans",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(100), unique=True, nullable=False),
        sa.Column("slug", sa.String(100), unique=True, nullable=False),
        sa.Column("stripe_price_id", sa.String(255), nullable=True),
        sa.Column("setup_fee_cents", sa.Integer(), server_default="0", nullable=False),
        sa.Column("monthly_price_cents", sa.Integer(), server_default="0", nullable=False),
        sa.Column("max_domains", sa.Integer(), server_default="5", nullable=False),
        sa.Column("max_endpoints", sa.Integer(), server_default="10", nullable=False),
        sa.Column("monitor_interval_minutes", sa.Integer(), server_default="3", nullable=False),
        sa.Column("features", sa.JSON(), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("display_order", sa.Integer(), server_default="0", nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_plans_slug", "plans", ["slug"])

    # --- subscriptions table ---
    op.create_table(
        "subscriptions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "client_id",
            sa.Integer(),
            sa.ForeignKey("clients.id", ondelete="CASCADE"),
            unique=True,
            nullable=False,
        ),
        sa.Column(
            "plan_id",
            sa.Integer(),
            sa.ForeignKey("plans.id"),
            nullable=False,
        ),
        sa.Column("stripe_customer_id", sa.String(255), unique=True, nullable=False),
        sa.Column("stripe_subscription_id", sa.String(255), unique=True, nullable=True),
        sa.Column("status", sa.String(20), server_default="pending", nullable=False),
        sa.Column("current_period_end", sa.DateTime(), nullable=True),
        sa.Column("grace_expires_at", sa.DateTime(), nullable=True),
        sa.Column("canceled_at", sa.DateTime(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_subscriptions_client_id", "subscriptions", ["client_id"])
    op.create_index("ix_subscriptions_plan_id", "subscriptions", ["plan_id"])
    op.create_index("ix_subscriptions_stripe_customer_id", "subscriptions", ["stripe_customer_id"])
    op.create_index("ix_subscriptions_stripe_subscription_id", "subscriptions", ["stripe_subscription_id"])

    # --- stripe_events table ---
    op.create_table(
        "stripe_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("event_id", sa.String(255), unique=True, nullable=False),
        sa.Column("event_type", sa.String(100), nullable=False),
        sa.Column(
            "processed_at",
            sa.DateTime(),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index("ix_stripe_events_event_id", "stripe_events", ["event_id"])

    # --- Seed default "Completo" plan (D-06) ---
    op.execute(
        sa.text(
            """
            INSERT INTO plans (name, slug, setup_fee_cents, monthly_price_cents,
                               max_domains, max_endpoints, monitor_interval_minutes,
                               is_active, display_order)
            VALUES ('Completo', 'completo', 450000, 60000, 5, 10, 3, true, 0)
            """
        )
    )


def downgrade() -> None:
    op.drop_table("stripe_events")
    op.drop_table("subscriptions")
    op.drop_table("plans")
