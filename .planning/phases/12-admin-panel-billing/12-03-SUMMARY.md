---
phase: 12-admin-panel-billing
plan: 03
subsystem: billing-integration
tags: [stripe, billing, webhooks, checkout, portal, feature-gate, email]
dependency_graph:
  requires:
    - "12-01: Plan, Subscription, StripeEvent models + schemas + repositories"
    - "12-02: Admin client endpoints (send-checkout-link placeholder)"
  provides:
    - billing-service
    - stripe-webhook-handler
    - client-billing-endpoints
    - feature-gate-dependency
    - checkout-email
  affects: [admin-frontend, client-settings, subscription-inactive-page]
tech_stack:
  added: []
  patterns: [stripe-checkout-flow, webhook-idempotency, feature-gating-dependency, grace-period]
key_files:
  created:
    - backend/app/services/billing_service.py
    - backend/app/api/client_billing.py
    - backend/app/services/feature_gate.py
    - backend/app/api/stripe_webhooks.py
  modified:
    - backend/app/main.py
    - backend/app/api/admin_clients.py
    - backend/app/utils/email.py
decisions:
  - "BillingService uses ensure_stripe_customer pattern: creates Stripe customer on first checkout, reuses existing"
  - "Webhook handler stores event BEFORE processing for crash safety (T-12-09)"
  - "Feature gate allows access when no subscription exists (D-14: billing not yet mandatory)"
  - "Checkout email uses inline HTML (Orbit Navy + Electric Blue palette) rather than Jinja template for simplicity"
  - "PIX payment method appended only when STRIPE_PIX_ENABLED is true (D-09)"
metrics:
  duration: 5min
  completed: "2026-04-09T19:08:00Z"
  tasks: 2
  files: 7
---

# Phase 12 Plan 03: Stripe Billing Integration Summary

**Stripe billing pipeline: BillingService with Checkout/Portal session creation and checkout link email, webhook handler processing 5 subscription lifecycle events idempotently with 7-day grace period, client billing endpoints for portal access and billing info, and feature gate dependency blocking inactive subscriptions with 402.**

## Performance

- **Duration:** 5 min
- **Started:** 2026-04-09T19:02:17Z
- **Completed:** 2026-04-09T19:08:00Z
- **Tasks:** 2
- **Files modified:** 7

## Accomplishments

### Task 1: Billing service, client billing endpoints, feature gate (dd3e4e9)

- **BillingService** (`backend/app/services/billing_service.py`): Central Stripe operations class with 5 methods:
  - `ensure_stripe_customer`: Creates Stripe customer on first use, reuses existing stripe_customer_id
  - `create_checkout_session`: Creates Stripe Checkout session with subscription mode, PIX support via STRIPE_PIX_ENABLED flag (D-09)
  - `send_checkout_link`: Loads client + default plan, creates checkout session, sends email with link (D-08)
  - `create_portal_session`: Creates Stripe Customer Portal session for self-service management (D-13)
  - `get_billing_info`: Returns plan name, status, next billing date formatted as DD/MM/YYYY (BILL-03)

- **Client billing endpoints** (`backend/app/api/client_billing.py`): 2 routes under `/api/client/billing`:
  - POST `/portal-session`: Creates portal session, returns portal_url
  - GET `/info`: Returns billing info for authenticated client
  - Both require Supabase JWT auth via `get_current_client_user` + `get_db_tenant` (T-12-12)
  - Rate limited at 10/minute

- **Feature gate** (`backend/app/services/feature_gate.py`): `require_active_subscription` dependency:
  - No subscription = allowed (D-14: single plan, billing not mandatory yet)
  - Active/trialing/pending = allowed
  - Canceled/unpaid past grace period = 402 "subscription_inactive"
  - Past_due past grace period = 402 "subscription_inactive"
  - 7-day grace period per D-12

- **Checkout email** (`backend/app/utils/email.py`): Added `send_checkout_email` function with branded HTML (Orbit Navy #0A1024 + Electric Blue #0066FF)

### Task 2: Webhook handler and router registration (21564cb)

- **Stripe webhook handler** (`backend/app/api/stripe_webhooks.py`):
  - Signature verification via `stripe.Webhook.construct_event()` with raw body (T-12-08, T-12-10)
  - Idempotency via StripeEvent table -- duplicate event_id returns "already_processed" (T-12-11)
  - Event stored BEFORE processing for crash safety (T-12-09)
  - 5 event handlers per D-11:
    - `customer.subscription.created`: Links stripe_subscription_id to local subscription
    - `customer.subscription.updated`: Syncs status, sets 7-day grace on past_due (D-12)
    - `customer.subscription.deleted`: Sets status=canceled, records canceled_at
    - `invoice.paid`: Activates pending/past_due subscriptions, clears grace period
    - `invoice.payment_failed`: Sets 7-day grace period (D-12)
  - NO authentication dependency -- signature IS the auth mechanism

- **Router registration** (`backend/app/main.py`): Added `client_billing_router` and `stripe_webhooks_router`

- **Admin checkout link** (`backend/app/api/admin_clients.py`): Replaced 501 placeholder with actual `BillingService.send_checkout_link()` call

## Task Commits

| Task | Name | Commit | Files |
|------|------|--------|-------|
| 1 | Billing service, client billing endpoints, feature gate | dd3e4e9 | billing_service.py, client_billing.py, feature_gate.py, email.py |
| 2 | Webhook handler and router registration | 21564cb | stripe_webhooks.py, main.py, admin_clients.py |

## Decisions Made

1. **ensure_stripe_customer pattern**: BillingService creates Stripe customer lazily on first checkout, stores stripe_customer_id in subscription record for reuse.
2. **Event stored before processing**: StripeEvent record flushed before handler execution for crash safety -- if handler fails, event is still recorded and won't be reprocessed.
3. **Feature gate fail-open for no subscription**: Per D-14, clients without subscriptions are allowed access since billing is not yet mandatory. Will be tightened when billing goes live.
4. **Inline HTML for checkout email**: Simple branded email with Orbit Navy/Electric Blue palette. No Jinja template needed -- checkout emails are rare (operator-triggered).
5. **PIX as config flag**: `payment_method_types` includes "pix" only when `STRIPE_PIX_ENABLED=true`, keeping test mode clean.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Missing functionality] Added send_checkout_email to email utility**
- **Found during:** Task 1
- **Issue:** BillingService.send_checkout_link calls `send_checkout_email` but the function didn't exist in `app/utils/email.py`
- **Fix:** Added `send_checkout_email` function following the established pattern (async, _smtp_configured check, branded HTML, returns bool)
- **Files modified:** backend/app/utils/email.py
- **Commit:** dd3e4e9

## Known Stubs

None -- all endpoints are fully wired to BillingService. The previous 501 placeholder in admin_clients.py has been replaced with actual implementation.

## Threat Flags

None -- all security surfaces match the plan's threat model (T-12-08 through T-12-13).

## Verification Results

```
BillingService: stripe.checkout.Session.create, stripe.billing_portal.Session.create, STRIPE_PIX_ENABLED -- OK
BillingService methods: ensure_stripe_customer, send_checkout_link, create_portal_session, get_billing_info -- OK
client_billing routes: /api/client/billing/portal-session, /api/client/billing/info -- OK
feature_gate: require_active_subscription with 402, grace_expires_at, D-12, D-14 -- OK
webhook: stripe.Webhook.construct_event, raw body, stripe-signature, idempotency -- OK
webhook events: all 5 types handled, timedelta(days=7) for grace -- OK
webhook: no get_current_user or get_current_client_user (signature IS auth) -- OK
main.py: client_billing_router + stripe_webhooks_router registered -- OK
admin_clients: BillingService.send_checkout_link replaces 501 placeholder -- OK
```

## Self-Check: PASSED

All 7 created/modified files exist on disk. Both commits (dd3e4e9, 21564cb) verified in git log. SUMMARY.md created.
