---
phase: 12-admin-panel-billing
plan: 01
subsystem: billing-data-layer
tags: [models, schemas, repositories, migration, stripe, billing]
dependency_graph:
  requires: []
  provides: [Plan-model, Subscription-model, StripeEvent-model, billing-schemas, plan-repo, subscription-repo, alembic-016]
  affects: [admin-plans-crud, stripe-webhooks, client-billing, feature-gating]
tech_stack:
  added: [stripe-sdk-15.0.1]
  patterns: [TimestampMixin-inheritance, Mapped-T-mapped_column, async-repository, pydantic-from_attributes]
key_files:
  created:
    - backend/app/models/plan.py
    - backend/app/models/subscription.py
    - backend/app/models/stripe_event.py
    - backend/app/schemas/billing.py
    - backend/app/repositories/plan_repo.py
    - backend/app/repositories/subscription_repo.py
    - backend/alembic/versions/016_create_billing_tables.py
  modified:
    - backend/app/models/__init__.py
    - backend/app/config.py
    - backend/requirements.txt
    - backend/.env.example
decisions:
  - "Plan model uses column-based limits (max_domains, max_endpoints, monitor_interval_minutes) + JSON features field for future extensibility"
  - "Subscription status uses string enum (pending|active|trialing|past_due|unpaid|canceled) matching Stripe lifecycle"
  - "StripeEvent uses event_id unique constraint for webhook idempotency (no custom locking)"
  - "STRIPE_PIX_ENABLED defaults to false per D-09 (Pix Automatico verification pending)"
  - "Production config validates STRIPE_SECRET_KEY and STRIPE_WEBHOOK_SECRET on startup"
metrics:
  duration: 5min
  completed: "2026-04-09T18:43:00Z"
  tasks: 2
  files: 11
---

# Phase 12 Plan 01: Billing Data Layer Summary

**One-liner:** Plan/Subscription/StripeEvent SQLAlchemy models with flexible N-tier limits, Alembic migration seeding default "Completo" plan, billing Pydantic schemas, async repositories, and Stripe SDK v15.0.1 configuration with production validation.

## What Was Done

### Task 1: Models + Schemas + Repositories (7658eb9)

Created three new SQLAlchemy models following established patterns (Mapped[T] + mapped_column, TimestampMixin):

- **Plan model** (`backend/app/models/plan.py`): Flexible N-tier pricing with `max_domains`, `max_endpoints`, `monitor_interval_minutes`, `features` JSON, `setup_fee_cents`, `monthly_price_cents`, `stripe_price_id`, `is_active`, `display_order`. Per D-05.
- **Subscription model** (`backend/app/models/subscription.py`): Tracks Stripe subscription lifecycle with `stripe_customer_id`, `stripe_subscription_id`, `status` (6 values), `current_period_end`, `grace_expires_at`, `canceled_at`. FK to clients.id (CASCADE) and plans.id. Per D-11/D-12.
- **StripeEvent model** (`backend/app/models/stripe_event.py`): Webhook idempotency table with `event_id` (unique), `event_type`, `processed_at`.
- **Billing schemas** (`backend/app/schemas/billing.py`): PlanCreate (with Literal validation for monitor_interval_minutes), PlanUpdate (all optional), PlanResponse (from_attributes), BillingInfoResponse, SubscriptionResponse.
- **PlanRepository** (`backend/app/repositories/plan_repo.py`): list_active, get_by_id, get_by_slug, create, update.
- **SubscriptionRepository** (`backend/app/repositories/subscription_repo.py`): get_by_client_id (selectinload plan), get_by_stripe_subscription_id, get_by_stripe_customer_id, create, update_status, count_active.
- Models exported from `backend/app/models/__init__.py`.

### Task 2: Migration + Stripe SDK + Config (ad76346)

- **Alembic migration 016** (`backend/alembic/versions/016_create_billing_tables.py`): Creates `plans`, `subscriptions`, `stripe_events` tables with correct indexes, FK constraints, and server defaults. Seeds default "Completo" plan (R$4.500 setup = 450000 cents, R$600/month = 60000 cents) per D-06.
- **Stripe SDK** added to `backend/requirements.txt`: `stripe>=15.0.0` (installed v15.0.1).
- **Config vars** added to `backend/app/config.py`: `STRIPE_SECRET_KEY`, `STRIPE_PUBLISHABLE_KEY`, `STRIPE_WEBHOOK_SECRET`, `STRIPE_PIX_ENABLED` (bool, default False per D-09).
- **Production validation**: `_validate_production_config()` rejects startup without `STRIPE_SECRET_KEY` and `STRIPE_WEBHOOK_SECRET` in production. Per T-12-01 threat mitigation.
- **`.env.example`** updated with all Stripe vars.

## Deviations from Plan

None -- plan executed exactly as written.

## Decisions Made

1. **Plan model uses column-based limits + JSON features**: Direct columns for core limits (domains, endpoints, interval) enable SQL queries; JSON features field for future extensibility without migrations.
2. **String-based status enum**: Matches Stripe webhook event data directly; no translation layer needed.
3. **StripeEvent idempotency via unique constraint**: Simplest reliable approach per Stripe docs -- no custom locking or distributed transactions.
4. **STRIPE_PIX_ENABLED defaults false**: PIX Automatico is invite-only; flag enables when Stripe Brazil account is verified.
5. **Production validation on startup**: STRIPE_SECRET_KEY and STRIPE_WEBHOOK_SECRET checked at app start to prevent silent failures in production.

## Verification Results

All imports verified:
```
from app.models.plan import Plan  -- OK
from app.models.subscription import Subscription  -- OK
from app.models.stripe_event import StripeEvent  -- OK
from app.schemas.billing import PlanCreate, PlanResponse, BillingInfoResponse  -- OK
from app.repositories.plan_repo import PlanRepository  -- OK
from app.repositories.subscription_repo import SubscriptionRepository  -- OK
stripe.VERSION = 15.0.1  -- OK
settings.STRIPE_SECRET_KEY configured  -- OK
settings.STRIPE_PIX_ENABLED = False  -- OK
```

## Self-Check: PASSED

All 7 created files exist on disk. Both commits (7658eb9, ad76346) verified in git log. SUMMARY.md created.
