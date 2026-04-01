# Project Research Summary

**Project:** Cyphron v3.0 SaaS Multi-Tenant Self-Service
**Domain:** Cybersecurity monitoring SaaS for Brazilian PMEs — single-tenant internal tool to multi-tenant self-service platform
**Researched:** 2026-04-01
**Confidence:** HIGH

---

## Executive Summary

Cyphron is converting a mature, working single-operator cybersecurity monitoring platform into a multi-tenant SaaS where Brazilian PMEs sign up, configure their own monitoring, and access security dashboards without Henrique's manual intervention. The research is unusually concrete because 95% of the stack is already built and validated — the transformation is additive and architectural, not a greenfield build. The existing FastAPI + SQLAlchemy async + Supabase PostgreSQL + React 19 + Celery stack requires only two new backend libraries (Stripe v15, supabase-py v2.28.3) and five frontend libraries. The single most important insight from the research is that the existing `client_id` FK already present on all 19 data tables IS the tenant scope — the foundation is already in place.

The recommended approach follows a strict dependency order: data model and RLS isolation first, authentication migration second, then client-facing features, and billing last. Every deviation from this order creates security vulnerabilities or architectural dead-ends. The critical architectural decisions are: shared-schema multi-tenancy with PostgreSQL RLS (not schema-per-tenant, which fights Supabase's design), dual-auth kept pragmatically separate (operator cookie sessions + Supabase Auth JWT for clients), and Stripe Checkout + Customer Portal to eliminate billing UI build. The LGPD compliance angle and plain-Portuguese AI analysis are confirmed differentiators with no equivalent in the Brazilian market.

The primary risks are not technical complexity but security correctness. The codebase was built in 5 days as a single-operator tool, meaning every existing API endpoint currently leaks cross-tenant data by design — there was no reason for tenant isolation when only one operator existed. Before a single external client is onboarded, every endpoint must enforce tenant scoping, RLS policies must be tested with cross-tenant penetration tests, and Celery tasks must be refactored from the "iterate all clients" pattern to the "dispatcher + per-tenant task" pattern. Skipping or rushing the isolation phase creates LGPD liability and is non-recoverable once client data is in the system.

---

## Key Findings

### Recommended Stack

The stack requires minimal additions. Two backend dependencies (Stripe, supabase-py) and five frontend dependencies (@supabase/supabase-js, @stripe/stripe-js, react-hook-form, @hookform/resolvers, zod) cover all v3.0 needs. Everything else is already installed and working. Multi-tenancy, RBAC, and RLS context propagation are implemented with zero new libraries — using PostgreSQL native features and Python stdlib.

**Core technologies for v3.0 additions:**

- **PostgreSQL RLS via SQLAlchemy events** — tenant isolation at database level, ~40 lines of code, no library needed. Uses existing migration 010 as foundation. Enforces isolation even when application code has bugs.
- **Supabase Auth (supabase-py >=2.28.3 + @supabase/supabase-js ^2.49)** — client self-service signup, email verification, password reset, JWT with custom claims (tenant_id, role). Already using Supabase for DB — Auth is free and eliminates weeks of custom auth work.
- **Stripe (>=15.0.0 + @stripe/stripe-js ^7.0)** — subscription billing with PIX support for Brazilian PMEs, Stripe-hosted Checkout + Customer Portal eliminates custom billing UI. Webhook-driven subscription lifecycle.
- **react-hook-form ^7.56 + zod ^3.25** — uncontrolled forms with type-safe validation for signup, onboarding wizard, and settings pages.
- **Python enum + FastAPI Depends** — RBAC with 3 roles (admin, owner, member) using no external service. External RBAC services are overkill for this scale.

**Critical version note:** stripe v15.0.0 changed `decimal_string` fields from `str` to `Decimal` — use `from decimal import Decimal` wherever price fields are read or written.

See full details: `.planning/research/STACK.md`

---

### Expected Features

The feature research is grounded in competitor analysis (UNXPOSE, SecurityScorecard, ConnectWise) and Brazilian PME market context. UNXPOSE is the closest competitor — Cyphron differentiates on LGPD-specific compliance evidence, plain-Portuguese AI analysis, and a simpler UX for non-technical business owners.

**Must have (v3.0 MVP — table stakes):**

- **Multi-tenant data isolation** — non-negotiable for a security product; every query must be scoped to the authenticated tenant
- **Self-service signup with email verification** — PMEs will not call to create accounts
- **Onboarding wizard** — 5-step guided flow; without it, new users have an empty dashboard and drop off immediately
- **Client dashboard** — security score, active alerts, monitoring status, latest AI summary; not a copy of the operator dashboard
- **AI summaries in plain Portuguese** — "O que aconteceu, o que fazer" format; reuses existing ai_summary_service with a new prompt template
- **Report access** — list and download generated PDFs; reports already exist, surface them with RLS filtering
- **Account settings** — profile, password, notification preferences
- **Plan/tier data model** — even if only 1 plan at launch; the schema must exist for future billing without refactoring
- **Admin panel (platform metrics only)** — Henrique sees MRR, active tenants, plan distribution; NEVER sees client security data

**Should have (v3.x — add after first 5-10 clients validate demand):**

- **Remediation suggestions per finding** — AI-generated fix instructions per CVE/alert; high perceived value, reuses existing AI engine
- **LGPD compliance dashboard** — interactive mapping of monitoring activities to LGPD articles; unique differentiator with no Brazilian equivalent under R$50K/year
- **AI Security Advisor** — monthly prioritized advice view
- **Domain verification (DNS TXT)** — prevent unauthorized monitoring signups
- **Automated billing (Stripe)** — defer until ~30 active clients where manual billing is unsustainable

**Defer to v4.0+:**

- Real-time WebSocket dashboard — PMEs check weekly, not live; polling with React Query every 60s is sufficient
- White-label / reseller portal — separate product, not a feature
- Multi-user per organization — design schema now, implement when clients request it
- i18n (English) — only when US expansion is an active milestone
- Mobile app — responsive PWA is sufficient

See full details: `.planning/research/FEATURES.md`

---

### Architecture Approach

The architecture strategy is "minimal structural change to achieve maximum tenant isolation." The key insight is that `client_id` on all 19 data tables already IS the tenant scope — existing foreign key relationships map directly to the multi-tenant model. The `Client` model doubles as the `Tenant` entity by adding plan/billing fields. No schema-per-tenant, no separate databases — shared schema with PostgreSQL RLS is the correct choice for 1-50 tenants on Supabase.

The target architecture adds three route groups on the same FastAPI backend (public, /app/client, /admin) with separate auth dependencies and a tenant middleware that sets `app.current_tenant_id` on the database session before any query runs. The single React SPA uses lazy-loaded route groups for clean code splitting.

**Major components:**

1. **PostgreSQL RLS + Tenant Middleware** — sets `SET LOCAL app.current_tenant_id` on every client request via SQLAlchemy `after_begin` event; all client queries automatically filtered by RLS policies without application-level WHERE clauses
2. **Dual-Auth Dependency Chain** — `get_current_client_user` (validates JWT, sets tenant context) and `get_current_admin` (validates admin role, bypasses RLS) as parallel FastAPI dependency paths from the same User model
3. **Celery Dispatcher Pattern** — scheduler dispatches per-tenant tasks with explicit `client_id` argument; workers filter by `subscription_status` so only paying/trialing tenants consume monitoring resources
4. **Stripe Webhook Handler** — `/api/webhooks/stripe` with signature verification; returns 200 immediately, enqueues Celery task for processing; Stripe is the source of truth for all billing state
5. **Single SPA with Route-Based Code Splitting** — three lazy-loaded route groups (public, /app, /admin) in one React app; avoids managing three separate frontend deployments
6. **New Route Modules** — `api/signup.py` (public), `api/billing.py`, `api/onboarding.py`, `api/admin/tenants.py`, `api/admin/metrics.py`, `api/webhooks/stripe.py`

**Models requiring modification:**

- `User` — add `role` (admin | client) and nullable `tenant_id` FK
- `Client` — add `plan`, `stripe_customer_id`, `stripe_subscription_id`, `subscription_status`, `max_domains`, `onboarding_completed`
- `OperatorSettings` — rename to `TenantSettings`, ensure `client_id` FK is present

See full details: `.planning/research/ARCHITECTURE.md`

---

### Critical Pitfalls

The pitfall research is code-verified against the actual Cyphron codebase — specific file and line references are included, not generic SaaS advice. The top risks all trace back to the same root cause: the codebase was correctly built for single-operator use and has no tenant isolation anywhere.

1. **IDOR — every endpoint leaks cross-tenant data** — `get_current_user` in deps.py validates authentication but NEVER checks whether the user owns the requested `client_id`. Any authenticated user can query any tenant's CVEs, attack logs, security scores, and AI summaries by changing the ID in the URL. Must be fixed before any external user has an account. Fix: replace `client_id` path parameters with tenant-scoped lookups derived from JWT; add RLS as database-level safety net; write cross-tenant penetration tests for every endpoint.

2. **Celery tasks contaminating tenant context** — all background tasks call `client_repo.find_all()` with no tenant scoping and no context cleanup between worker thread executions. In multi-tenant, this produces cross-tenant contamination in reports, alerts, and AI summaries. Fix: dispatcher + per-tenant task pattern; pass `organization_id` as explicit task argument; add `@tenant_task` decorator with `set_tenant/clear_tenant` context manager.

3. **Dual auth creating security gaps** — custom cookie sessions (operator) and Supabase Auth JWT (clients) co-existing with the same `postgres` DB role means a misrouted request gets god-mode DB access that bypasses all RLS. Fix: strict dependency chain with no overlap; `postgres` role only for admin/Celery, never for client paths.

4. **Admin panel seeing client security data** — simplest admin implementation is "bypass all restrictions." This violates the design principle (Professor Rafael Santos recommendation) and creates LGPD Art. 46 liability. Fix: admin endpoints expose only aggregate/billing data; RLS explicit DENY on security tables for admin role; admin frontend has no routes to security-data components.

5. **RLS policy performance cliff** — missing indexes on `client_id` columns referenced in RLS policies cause 10-100x query degradation in production on `access_logs` and `monitor_results` (high-volume tables). Fix: B-tree and compound indexes must be created in the SAME migration that adds RLS policies; use `CREATE INDEX CONCURRENTLY`.

6. **Vibecoded input validation gaps** — 24.9K LOC built in 5 days. Log ingest, AI prompts, report rendering, and endpoint URL storage are attack surfaces once untrusted users control input. Fix: OWASP ZAP scan before any client access; strict Pydantic validators; URL validation rejecting private IP ranges (SSRF prevention); per-tenant prompt isolation.

See full details: `.planning/research/PITFALLS.md`

---

## Implications for Roadmap

Based on combined research, the phase structure is dictated by hard dependencies. Security isolation cannot be layered on top of existing features — it must come first.

### Phase 1: Security Hardening + Input Validation

**Rationale:** The codebase is flagged in PROJECT.md itself as requiring hardening before real user data. In single-operator mode, lax validation is low risk. Once external users sign up, every unvalidated input is a cross-tenant attack vector. This phase has no architectural dependencies and can run immediately.

**Delivers:** Defensively coded baseline safe to extend with multi-tenant features. OWASP ZAP clean, Pydantic strict validators on all schemas, URL validation for SSRF prevention, CSP headers, rate limiting per endpoint.

**Addresses:** Pitfall 5 (vibecoded validation gaps), early IDOR prevention patterns.

**Research flag:** Standard — OWASP Top 10 and Pydantic validation are completely documented.

---

### Phase 2: Data Model Migration (Multi-Tenant Foundation)

**Rationale:** Everything else depends on this. RLS policies, authentication, Celery refactoring, and all client-facing features require tenant scope on all tables. This is the highest-risk phase in terms of irreversibility — doing it correctly sets up all subsequent phases with minimal rework.

**Delivers:** All 19 data tables with RLS policies and compound indexes; `User` model with `role` + `tenant_id`; `Client` model with billing fields; `TenantSettings` rename; Alembic incremental migrations tested on production DB copy.

**Addresses:** Pitfall 2 (client vs tenant terminology), Pitfall 6 (RLS index performance), Pitfall 10 (migration downtime), Pitfall 13 (test fixtures).

**Uses:** PostgreSQL RLS, SQLAlchemy `after_begin` event, Alembic with `CREATE INDEX CONCURRENTLY`.

**Research flag:** HIGH caution on migration execution — requires dry run on production DB copy measuring lock duration on `access_logs` and `monitor_results` before scheduling maintenance window.

---

### Phase 3: Authentication Migration

**Rationale:** Depends on Phase 2 (needs `tenant_id` on User). Blocks all client-facing features. Dual-auth architecture (operator cookie sessions + Supabase Auth JWT for clients) is established in research — implement clean separation, not a hybrid.

**Delivers:** `get_current_client_user` dependency with JWT validation + tenant context setting; `get_current_admin` dependency; Supabase custom access token hook injecting `tenant_id` and `role` into JWTs; clean client signup flow; `TenantProvider` React context with full cache invalidation on session change.

**Addresses:** Pitfall 4 (dual auth security gaps), Pitfall 8 (frontend state contamination).

**Uses:** supabase-py >=2.28.3, PyJWT (already installed), @supabase/supabase-js.

**Research flag:** Standard for Supabase Auth patterns. Verify custom access token hook configuration in Supabase dashboard matches backend JWT verification logic before testing.

---

### Phase 4: Celery Background Task Refactoring

**Rationale:** Depends on Phase 2 (needs `subscription_status` on Client). Must complete before any tenant activates — unrefactored tasks cause immediate cross-tenant contamination. Can be parallelized with Phase 3.

**Delivers:** All monitoring tasks refactored to dispatcher + per-tenant task pattern; `subscription_status` filter on `check_all_*` tasks; `@tenant_task` decorator with context cleanup; per-tenant task audit logging; email routing validated to recipient's organization.

**Addresses:** Pitfall 3 (Celery tenant context contamination), Pitfall 11 (email routing confusion).

**Uses:** Existing Celery + Redis — no new dependencies.

**Research flag:** Standard — dispatcher pattern is well-documented.

---

### Phase 5: Self-Service Signup + Onboarding Wizard

**Rationale:** Depends on Phase 3 (auth). This is the moment the product becomes SaaS. Onboarding wizard is the critical conversion step between "has an account" and "has a working monitoring setup."

**Delivers:** Public signup page + email verification; 5-step onboarding wizard (company info, primary domain, endpoints, optional Cloudflare token, confirmation); domain reachability validation; monitoring auto-provisioning; Stripe customer record creation (no charge yet).

**Addresses:** Pitfall 14 (onboarding UX assuming technical users); Feature: self-service signup, domain verification.

**Uses:** @supabase/supabase-js, react-hook-form + zod, existing monitoring provisioning services.

**Research flag:** NEEDS UX testing with non-technical PME users before building. The onboarding wizard is the highest user-abandonment risk in the product.

---

### Phase 6: Client Dashboard

**Rationale:** Depends on Phase 4 (Celery must produce tenant-scoped data) and Phase 5 (users need accounts). This is the core product experience.

**Delivers:** Security score (big number + trend chart); active alerts feed; monitoring status cards; latest AI summary in plain Portuguese; report list with PDF download; account settings.

**Addresses:** All P1 client-facing features from FEATURES.md; Pitfall 8 (frontend state contamination).

**Uses:** TanStack Query with tenant-scoped cache keys, Recharts (already installed), shadcn/ui, React Router nested routes with ClientShell layout.

**Research flag:** Standard — uses established React patterns and existing backend services.

---

### Phase 7: Admin Panel

**Rationale:** Can be parallelized with Phase 6. Platform metrics visibility for Henrique. Deliberately designed to show platform data ONLY — no client security data access (LGPD liability, Professor Rafael Santos recommendation from PROJECT.md).

**Delivers:** Platform metrics dashboard (active tenants, MRR estimate, plan distribution, recent signups); tenant management CRUD (plan overrides, activation/deactivation); zero routes to client security data; audit logging on all admin actions.

**Addresses:** Pitfall 9 (admin panel architecture anti-pattern), P1 admin features.

**Uses:** /api/admin/* route group with `get_current_admin` dependency; database views exposing only aggregate/billing columns.

**Research flag:** Standard. Main risk is accidental inclusion of security data routes — requires explicit test that admin JWT returns 403 on all security endpoints.

---

### Phase 8: Billing Integration (Stripe)

**Rationale:** Last phase because it depends on a stable multi-tenant system. Defer until ~30 active clients where manual billing is unsustainable. The Client model already has billing fields from Phase 2 — only the integration is deferred.

**Delivers:** Stripe Checkout session for plan subscription; Stripe Customer Portal for self-service plan management; webhook handler for subscription lifecycle (created, updated, deleted, invoice.paid, invoice.payment_failed); PIX and credit card payment methods; plan-based feature gating enforcement.

**Addresses:** Pitfall 7 (billing integration complexity), P3 features from FEATURES.md.

**Uses:** stripe >=15.0.0, @stripe/stripe-js ^7.0, Celery for async webhook processing.

**Research flag:** Needs Stripe CLI testing for all webhook scenarios. PIX Automatico recurring subscription support requires verification in Stripe Brazil account configuration before promising to clients.

---

### Phase Ordering Rationale

The order is driven by three dependency chains:

- **Security before features:** IDOR vulnerabilities that leak cross-tenant data must be eliminated before any external user has access. Phase 1 runs first, no exceptions.
- **Schema before everything:** Multi-tenant schema (Phase 2) is the dependency root for auth migration, Celery refactoring, and every feature phase. Nothing else can be built correctly without it.
- **Billing last:** Stripe integration has the most edge cases and is not needed for the first ~30 clients. The billing schema fields exist from Phase 2; the integration itself is deferred to avoid blocking the SaaS launch.

Phases 3 and 4 can be parallelized. Phases 6 and 7 can be parallelized. Phase 8 has no time pressure.

---

### Research Flags

**Phases needing additional validation before implementation:**

- **Phase 2 (Migration):** Dry-run the Alembic migration sequence on a production DB copy. Measure lock duration on `access_logs` and `monitor_results` before choosing migration strategy and scheduling maintenance window.
- **Phase 5 (Onboarding Wizard):** UX testing with non-technical Portuguese-speaking business owners before building. The specific language, step count, and what to auto-discover vs. ask are UX questions that cannot be resolved by engineers alone.
- **Phase 8 (Billing):** Verify PIX Automatico recurring subscription support in the Stripe Brazil account. Simulate all webhook scenarios with Stripe CLI before going live.

**Phases with well-documented patterns (additional research not needed):**

- **Phase 1 (Hardening):** OWASP Top 10 and Pydantic validation are completely documented.
- **Phase 3 (Auth):** Supabase Auth + custom access token hook documented with code examples in official Supabase docs.
- **Phase 4 (Celery):** Dispatcher + per-tenant task is a standard, well-documented pattern.
- **Phase 6 (Dashboard):** Uses existing components and established React patterns.
- **Phase 7 (Admin):** Standard RBAC separation with explicit deny patterns.

---

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | HIGH | Existing stack verified and working. Two new packages (stripe, supabase-py) verified on PyPI with exact versions. React 19 compatibility confirmed for all new frontend packages. |
| Features | HIGH | Grounded in competitor analysis and existing codebase capabilities. MVP definition is conservative — all P1 features reuse existing infrastructure with new presentation layers. |
| Architecture | HIGH | Patterns verified against existing codebase. `client_id` on all 19 tables confirmed. Dual-auth and RLS patterns are well-documented and code examples provided. |
| Pitfalls | HIGH | Code-verified with specific file and line references to actual vulnerabilities in the current codebase. Not generic SaaS advice. |

**Overall confidence: HIGH**

### Gaps to Address

- **Stripe Brazil account configuration:** PIX Automatico support for recurring subscriptions requires a verified Brazilian Stripe account. Confirm this is in place before Phase 8 is scheduled.
- **Supabase custom access token hook:** Requires manual configuration in the Supabase dashboard — not code-deployable. Confirm dashboard access is available before Phase 3 implementation starts.
- **Non-technical user UX validation:** The onboarding wizard UX cannot be fully designed by engineers. At least one session with a non-technical PME business owner before Phase 5 development starts.
- **Production database table sizes:** `access_logs` and `monitor_results` may have significant row counts that affect migration strategy. Measure actual sizes before Phase 2 migration planning.
- **Alembic revision numbering:** Current sequential IDs (010, 011...) will conflict if multiple contributors work on migrations. Switch to UUID-based revision IDs in Phase 2 setup.

---

## Sources

### Primary (HIGH confidence)

- Supabase Auth architecture and Custom Access Token Hook — official Supabase documentation
- Supabase Row Level Security — official Supabase/PostgreSQL documentation
- stripe-python v15.0.0 — PyPI + official Stripe documentation
- supabase-py v2.28.3 — PyPI verified
- Stripe PIX support via EBANX — Stripe Brazil official resources
- Stripe Customer Portal — official Stripe documentation
- SecurityScorecard, ConnectWise — competitor feature analysis from official product pages
- LGPD compliance requirements — SecurePrivacy/official LGPD text
- react-hook-form ^7.56 — official docs, React 19 support confirmed
- SaaS onboarding best practices — multiple sources agreeing on 3-7 steps, 5-15 min optimal

### Secondary (MEDIUM confidence)

- UNXPOSE — feature analysis from marketing page only, no hands-on testing
- Tenant isolation with PostgreSQL RLS + SQLAlchemy — community sources verified against Crunchy Data and AWS patterns
- FastAPI + Supabase Auth JWT verification — community tutorial pattern
- Brazil cybersecurity market report — MarketsandMarkets, $3.7B market size in 2026
- SaaS billing platform timing (~30 clients threshold) — industry estimates from multiple sources

### Tertiary (LOW confidence)

- Custom monitoring intervals per tenant — implementation complexity estimate based on Celery patterns; actual effort not verified against Cyphron's specific Celery Beat configuration

---

*Research completed: 2026-04-01*
*Ready for roadmap: yes*
