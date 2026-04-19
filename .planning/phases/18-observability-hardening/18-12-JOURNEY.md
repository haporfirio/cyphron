# Phase 18-12 — User Journey Validation

**Date:** 2026-04-19
**Operator:** Henrique
**Test client:** ZentraSec teste (zentrasec.com)

## Status: 2/10 PASS, 1 BLOCKER discovered

The journey validation surfaced a CRITICAL product gap: there is no
code path that provisions a Supabase Auth user for a paying client
after Stripe payment succeeds. Steps 4 onward are blocked on this
gap — see Step 4 below for the failure mode and Phase 19 scope item.

| # | Step | Status | Evidence |
|---|------|--------|----------|
| 1 | Discovery (landing page loads) | NOT TESTED | Deferred — covered by Phase 17 + Phase 18-11 BetterStack uptime monitor |
| 2 | Lead capture (contact form → email) | NOT TESTED | Deferred — Busca webhook still pending per `project_busca_webhook` memory |
| 3 | Admin qualifies + sends payment link | ✅ PASS | Created `ZentraSec teste` client in `/admin/clientes`; clicked **Enviar Link** → Stripe Checkout link delivered to operator email (test mode) |
| 3a | Admin activates client | ✅ PASS | Clicked **Ativar** → status flipped `pending` → `active`; 6 Celery scans dispatched (uptime/SSL/domain/blacklist/CVE/score). Health check failure during dispatch documented as a separate follow-up (lazy imports + sync `.delay()` in async handler — see Phase 19 backlog). |
| 4 | Client activates account (sets password) | ❌ BLOCKED | **CRITICAL GAP**: Stripe webhook `_handle_invoice_paid` / `_handle_subscription_created` only update local `subscriptions` row. Nothing in `stripe_webhooks.py` or `billing_service.py` calls `supabase.auth.admin.createUser` or inserts a `client_users` row. The `ActivatePage.tsx` + `ClientSignupPage.tsx` + `client_api/auth.py /activate` endpoint all exist (Phase 11 infrastructure, never wired). After paying via test Stripe, the customer has no account to log in with. |
| 5 | First client login | ❌ BLOCKED | Depends on Step 4 |
| 6 | Active monitors visible in client dashboard | ❌ BLOCKED | Depends on Step 5 (admin panel /admin/clientes/{id} shows monitors running for ZentraSec — back-end works) |
| 7 | Alerts and email notifications | ❌ BLOCKED | Depends on Step 5 |
| 8 | Monthly report (Monthly Advisor) | ❌ BLOCKED | Depends on Step 5; also Celery worker now confirmed running (Phase 18-12 task 1 byproduct), so the dispatch path is live |
| 9 | Dogfooding confirmed (cyphronsec.com as client) | DEFERRED | Originally planned to use `cyphronsec.com` itself; switched mid-test to `zentrasec.com` to avoid T-18-23 self-monitoring loop. Cyphron-as-client deferred to Phase 19 once the post-payment provisioning gap closes |
| 10 | Password recovery / logout | ❌ BLOCKED | Depends on Step 5 |

## The blocker (Step 4) — concrete diagnosis

After Stripe Checkout `invoice.paid` webhook fires, the handler chain
in `backend/app/api/stripe_webhooks.py` executes
`_handle_invoice_paid` → `SubscriptionRepository.update_status` and
returns. The handler set is restricted to subscription lifecycle
events (created/updated/deleted/paid/payment_failed) and never
transitions to identity provisioning.

Concretely missing:

1. After `invoice.paid` (or `checkout.session.completed`), call the
   Supabase Admin API to create an `auth.users` entry for the
   client's email. The Admin API supports both invite-by-email
   (Supabase sends the magic-link / set-password mail) and
   create-with-random-password (we send our own recovery link).
2. Insert a `client_users` row linking the new Supabase UID to the
   `Subscription.client_id` so `get_current_client_user` (already
   implemented in `backend/app/api/deps.py:76`) can resolve the
   tenant on subsequent logins.
3. Send the customer the activation/recovery link so they land on
   `/activate/:token` (`frontend/src/pages/client/ActivatePage.tsx`
   already exists — never reached).

## What WAS validated end-to-end

- Admin can create, activate, and send a Stripe Checkout link to a
  client (Phase 12 + Phase 18-12 fixes).
- Stripe Checkout (test mode) processes the payment and delivers the
  webhook back to `/api/webhooks/stripe`.
- Local `subscriptions` table reflects the paid status correctly.
- Celery worker + beat are running on Fly.io (verified during admin
  Sistema page check) and monitor scans dispatch on activation.

## What is NOT validated end-to-end

- The customer-facing login + dashboard experience. Nobody has ever
  logged into `/dashboard` as a real client because no real client
  account has ever been provisioned in production.

## Recommendation

Capture as **first plan in Phase 19**: post-payment Supabase user
provisioning + activation email wiring. After that lands, re-run
Steps 4-10 against the same `ZentraSec teste` client (test mode
subscription is already paid and stored locally).

Estimated effort: ~3-4h (1 webhook handler + Supabase Admin API
client + email template + smoke test). No new infra cost — Supabase
Admin API is free.

## Threat / Disclosure follow-ups (T-18-23b)

Not yet relevant: no client dashboard screenshots produced because
Steps 5+ are blocked. When the gap closes, follow the redaction
checklist in `18-12-PLAN.md` `<threat_model>` before publishing
anything externally.
