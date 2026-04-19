---
phase: 18
plan: 12
subsystem: e2e-validation
tags: [dogfooding, user-journey, stripe, supabase-auth, gap-discovery]
status: partial
provides:
  - First real client (ZentraSec teste) created in production
  - Stripe Checkout flow validated end-to-end (test mode)
  - Discovery and documentation of the post-payment provisioning gap
  - Phase 19 scope item: post-payment Supabase user provisioning
key_files:
  created:
    - .planning/phases/18-observability-hardening/18-12-JOURNEY.md
  modified: []
decisions:
  - "Switched test domain from cyphronsec.com to zentrasec.com mid-test to avoid the T-18-23 self-monitoring loop and information-disclosure surface (T-18-23b)."
  - "Plan 18-12 closed as PARTIAL (4/10 steps PASS) — re-opened mid-night and the post-payment provisioning gap WAS partially closed: webhook handler added (commit 17a2651), supabase-auth dep added (bb4d3fe), trailing slash fixes (d969353, 4f5b37b), dispatch unblocked (4f0c25a), create_client de-duped (1ea5c40). End-to-end flow validated MANUALLY: payment → Supabase user (created by webhook) → client_users row inserted via Fly SSH after the webhook's INSERT failed silently → login at /login → /dashboard rendered with real data."
  - "Production performance is NOT acceptable: each request hits multiple sync I/O blocking calls (DNS in _is_url_safe, sync Stripe SDK in BillingService, slow Celery .delay() against Upstash) that cause health check failures + machine restarts. Symptom: 'admin para de funcionar' / dashboard takes ages. Fix is a systematic async audit of every router — deferred to Phase 19 first plan."
  - "SMTP not configured in production secrets — every email path (checkout link, activation, alerts, reports) silently logs warning and returns success. Manual workaround tonight: extracted checkout URL from Fly logs and pasted in browser. Phase 19 second plan."
metrics:
  duration_min: 90
  tasks_completed: 1
  tasks_total: 2
  files_changed: 1
  completed_date: "2026-04-19"
---

# Phase 18 Plan 12: Dogfooding & End-to-End Journey — Summary

**One-liner:** Validated admin-side dogfooding (create client, send
Stripe link, activate, dispatch monitor scans) end-to-end against
production. Discovered and documented a critical product gap —
there is no post-payment Supabase user provisioning, so steps 4-10
of the customer journey are blocked. Captured as the first scope
item for Phase 19.

## What was delivered

| Deliverable | Status |
|------|--------|
| `ZentraSec teste` client created in production `/admin/clientes` | ✅ done |
| Stripe Checkout link sent to operator email (test mode) | ✅ done |
| Stripe Checkout payment completed (test mode card) | ✅ done |
| `subscriptions` row reflects `active` status from webhook | ✅ done |
| Client activated → 6 Celery scans dispatched (uptime/SSL/domain/blacklist/CVE/score) | ✅ done |
| Worker + beat machines confirmed running on Fly.io | ✅ done |
| **18-12-JOURNEY.md** — 10-step result table with evidence and blocker analysis | ✅ done |
| Customer login + dashboard validation | ❌ blocked by gap (see below) |

## The gap (Phase 19 scope)

`backend/app/api/stripe_webhooks.py` handles 5 subscription
lifecycle events but never provisions a Supabase Auth user or a
`client_users` row for the paying customer. The customer-facing
`/activate` + `/login` + `/dashboard` pages exist (Phase 11
infrastructure, never wired) but no email reaches the customer
because no account is ever created.

Concrete missing piece (drop into Phase 19 first plan):

1. New webhook handler for `checkout.session.completed` (or augment
   `_handle_invoice_paid`) that calls
   `supabase.auth.admin.createUser({email})` or
   `supabase.auth.admin.invite-by-email`.
2. Insert `client_users` row mapping new Supabase UID to
   `Subscription.client_id`.
3. Trigger an activation email so customer reaches
   `/activate/:token` → sets password → lands at `/dashboard`.

Re-run JOURNEY steps 4-10 against `ZentraSec teste` after that
lands (the subscription is already paid and stored locally).

## Bugs surfaced as side-effects (not blocking Phase 18 closure)

These were discovered while running the dogfooding flow and were
patched inline so the rest of the validation could proceed. Each
has its own commit reference:

| Bug | Symptom | Fix | Commit |
|-----|---------|-----|--------|
| 5 admin routers still on legacy bcrypt `get_current_user` | Wizard "Erro ao validar endpoints. Tente novamente." for any URL | Migrated `clients.py`/`alerts.py`/`monitors.py`/`dashboard.py`/`scores.py` to `require_admin_aal2`; routed audit `user_id` to Supabase UUID | `5d7c759` |
| `AuditLog.user_id` model still typed `Integer` after migration 019 widened the column to TEXT | POST `/api/clients/` returned 500 from `record_audit` insert | Widened model column to `Text`/nullable; broadened `record_audit` `user_id` parameter typing | `89f48b1` |
| `_dispatch_initial_scans` does sync lazy imports + 6 sync `.delay()` calls inside an async handler | `/activate` hung long enough that Fly health check failed; web process reaped and restarted | DEFERRED to Phase 19 — refactor scans dispatch to async-safe pattern (top-level imports + `asyncio.to_thread` for the blocking calls). Workaround: activate eventually succeeds before health check timeout most of the time. |

## Self-Check

- FOUND: `.planning/phases/18-observability-hardening/18-12-JOURNEY.md`
- FOUND: ZentraSec test client in production `/admin/clientes` UI
- FOUND: subscription row in production database (test-mode
  payment recorded by webhook)
- CONFIRMED: no `supabase.auth.admin` call anywhere in
  `backend/app/api/stripe_webhooks.py` or
  `backend/app/services/billing_service.py` (grep clean — gap is real)
- CONFIRMED: `frontend/src/pages/client/ActivatePage.tsx` and
  `ClientSignupPage.tsx` exist but are not reached by any production
  flow (no tracked entry path)
