# Domain Pitfalls: v3.0 SaaS Multi-Tenant Conversion

**Domain:** Single-tenant internal tool to multi-tenant SaaS platform (cybersecurity monitoring)
**Researched:** 2026-04-01
**Confidence:** HIGH (code-verified against current codebase + official documentation + multiple industry sources)
**Supersedes:** v2.0 pitfalls research (2026-03-25) -- those infrastructure pitfalls remain valid; this document adds multi-tenant-specific pitfalls

> This document catalogs pitfalls specific to CONVERTING the existing single-operator Cyphron system into a SaaS multi-tenant platform. The v2.0 pitfalls (Supabase connection pooling, Cloudflare Tunnel, WeasyPrint rendering, email deliverability, etc.) remain valid and are not repeated here.

---

## Critical Pitfalls

Mistakes that cause cross-tenant data breaches, LGPD violations, or require architectural rewrites. Every one of these must be addressed before any client accesses the system.

---

### Pitfall 1: IDOR -- Every Existing Endpoint Leaks Cross-Tenant Data

**What goes wrong:** The current codebase has 50+ API endpoints that accept `client_id` as a URL path parameter (e.g., `GET /api/monitors/config/{client_id}`, `GET /api/scores/{client_id}`, `GET /api/alerts?client_id=X`). The `get_current_user` dependency in `deps.py` verifies the user is authenticated but performs ZERO authorization -- it never checks whether that user should access data for that specific `client_id`. Any authenticated user can access any other tenant's security vulnerabilities, CVE findings, attack logs, SSL certificates, AI security summaries, and security scores by simply changing the `client_id` number in the URL. This is a textbook Insecure Direct Object Reference (IDOR) vulnerability.

**Why it happens:** The existing architecture treated authentication as sufficient authorization because there was only one operator (Henrique) who legitimately had access to everything. The `ClientRepository.find_all()` returns ALL clients with no scoping. The `AlertService.list_alerts(client_id)` accepts an optional `client_id` parameter with no ownership check. This was a correct architectural decision for v1.0/v2.0 but becomes the single most dangerous vulnerability in a multi-tenant system.

**Cyphron-specific evidence:**
- `backend/app/api/deps.py` line 14-29: `get_current_user` returns a `User` but never validates tenant ownership
- `backend/app/api/monitors.py` line 23-40: `get_monitor_config(client_id)` -- any authenticated user can query any client's monitor configuration
- `backend/app/repositories/client_repo.py` line 39-45: `find_all()` returns every client in the database, unscoped
- `backend/app/services/alert_service.py` line 12-22: `list_alerts(client_id)` has no ownership verification
- `backend/app/api/clients.py`: All CRUD operations accept `client_id` from URL with no tenant validation
- `backend/app/api/scores.py`: Security scores for any client accessible by any user
- `backend/app/api/reports.py`: Reports containing full security assessments accessible cross-tenant

**Consequences:** Complete cross-tenant data leakage. For a cybersecurity monitoring product, this is catastrophic -- Tenant A can see Tenant B's exact vulnerabilities, attack patterns, unpatched CVEs, and security scores. This violates LGPD Art. 46 (failure to implement adequate security measures) and Art. 48 (mandatory breach notification). ANPD fines can reach 2% of Brazilian revenue, capped at R$50M per infraction.

**Prevention:**
1. Create a `get_current_tenant` dependency that extracts `organization_id` from the JWT and makes it mandatory on all protected endpoints
2. Replace `client_id` path parameters with tenant-scoped lookups: the backend derives which data to return from the JWT, never from the URL
3. Add a base repository class that auto-appends `.where(Model.organization_id == current_org_id)` to every query using SQLAlchemy session events
4. For the admin panel (Henrique), use a separate role with explicitly coded and audited bypass -- never use a generic "superuser sees everything" pattern
5. Never trust the frontend to filter data -- all scoping must happen server-side

**Detection:** Write integration tests that authenticate as Tenant A and attempt to access Tenant B's resources on every single endpoint. Every attempt must return 403, not 200 with another tenant's data. Automate this in CI.

**Phase:** Must be the first thing addressed in the multi-tenant foundation phase. Nothing else matters if this is not solved.

---

### Pitfall 2: Tenant Column Confusion -- `client_id` Is Not `tenant_id`

**What goes wrong:** The codebase uses `client_id` as a foreign key to the `clients` table on all 19 data tables. Developers might assume they can simply "use `client_id` as the tenant scope" and write RLS policies filtering by it. But in multi-tenant SaaS, "client" (the business being monitored) and "tenant" (the company that subscribes to Cyphron and pays the bill) are fundamentally different concepts. A tenant may monitor multiple clients/domains. If you conflate the two, you either force one-tenant-per-monitored-site (wrong business model) or create a confusing data model that breaks when a single subscription monitors multiple websites.

**Why it happens:** The current model was designed for Henrique-as-sole-operator monitoring multiple businesses. "Client" meant "a business Henrique monitors." In multi-tenant, "client" becomes ambiguous: is it the Cyphron subscriber (tenant) or the website being monitored (asset/site)? This naming confusion leads to incorrect RLS policies, wrong data scoping, and a data model that cannot express the real business relationships.

**Cyphron-specific evidence:**
- `backend/app/models/client.py`: `Client` model has `id`, `name`, `email` -- it represents a monitored business, not a SaaS subscriber
- 19 tables reference `client_id` via FK to `clients.id`: `alerts`, `monitor_results`, `access_logs`, `cve_findings`, `ai_summaries`, `reports`, `security_scores`, `technologies`, `cloudflare_snapshots`, `log_detections`, `monitor_configs`, `email_logs`, `domains`, `endpoints`
- `User` model has `id`, `email`, `name`, `password_hash` -- no FK to any organization/tenant
- No `organization_id`, `tenant_id`, or `org_id` column exists anywhere in the codebase
- The RLS migration `010_enable_rls_all_tables.py` enables RLS with no policies, blocking all Supabase API access -- this is correct as a stopgap but cannot remain once client auth is introduced

**Consequences:** If you write RLS policies as `USING (client_id = auth.jwt()->>'organization_id')`, you create a 1:1 mapping between tenant and monitored site. When a tenant wants to monitor a second domain, the model breaks. If you add `organization_id` but forget to update all 19 tables, some tables leak data and others are correctly scoped -- the worst possible state because it passes casual testing.

**Prevention:**
1. Decide terminology NOW and document it in a glossary: `Organization` = SaaS subscriber/tenant (pays), `Site` or `MonitoredAsset` = website/domain being monitored (current `Client`)
2. Create a new `organizations` table with UUID primary key (not integer -- prevents enumeration)
3. Add `organization_id` (UUID, FK to `organizations`) to the `users` table
4. Either rename `clients` to `sites`/`monitored_assets` OR keep `clients` but add `organization_id` FK so each client belongs to an organization
5. Add `organization_id` to ALL 19 data tables -- every row must be attributable to a tenant
6. Backfill existing data: create a default organization, assign all existing clients and data to it
7. Create RLS policies using `auth.uid()` -> users table -> `organization_id`, not using `client_id`

**Detection:** After migration, verify: every table has `organization_id` column, every row has a non-null value, foreign key constraints are valid, and a query `SELECT * FROM alerts WHERE organization_id IS NULL` returns 0 rows.

**Phase:** Data model redesign phase. This must be the first structural change, before any auth migration or frontend work.

---

### Pitfall 3: Celery Background Tasks Losing or Contaminating Tenant Context

**What goes wrong:** The current Celery Beat tasks (uptime monitoring every 3 min, SSL checks, blacklist scans, CVE scanning, AI summaries, monthly report generation at 08:00 UTC on the 1st) all iterate over ALL clients via `client_repo.find_all()` and process them sequentially in a single task. They run as the `postgres` role which bypasses RLS. In multi-tenant, if tenant context is added via thread-local/contextvar but not properly cleaned between task executions, data bleeds: Tenant A's security data appears in Tenant B's reports, alerts for Tenant A's SSL expiry get sent to Tenant B's Telegram channel, or AI summaries mix vulnerability data from multiple tenants.

**Why it happens:** Celery workers maintain thread-local state between task executions. The "process all clients" pattern (`find_all()` -> iterate) has no concept of tenant boundaries. If you add per-tenant context (e.g., `set_tenant(tenant_id)` via contextvar) but forget to clear it after task completion, the previous tenant's context persists in the worker thread for the next task. This is particularly insidious because it passes testing (tests run in isolation) but fails in production where worker threads are reused.

**Cyphron-specific evidence:**
- `backend/app/monitors/uptime.py`, `ssl_monitor.py`, `cloudflare_monitor.py`, `log_analyzer.py`, `cve_scanner.py`, `ai_summary.py` all call `find_all()` without scoping
- Celery Beat schedules are global (not per-tenant)
- Monthly report generation processes all clients in a single task invocation
- No context cleanup mechanism exists anywhere in the codebase
- The `database_sync.py` creates a fresh session per `get_sync_db()` call but has no tenant scoping

**Consequences:** Cross-tenant data contamination in reports, alerts, and AI summaries. For a cybersecurity product, this means one company's vulnerability data appearing in another company's security report -- a data breach that must be reported under LGPD Art. 48.

**Prevention:**
1. Refactor from "process all in one task" to "dispatcher + per-tenant task" pattern: a dispatcher task queries all active organizations, then enqueues a separate task per organization with `organization_id` as an explicit argument
2. Pass `organization_id` as a task argument, never rely on thread-local context
3. Create a `@tenant_task` decorator that wraps execution in a context manager: `set_tenant(org_id)` on entry, `clear_tenant()` on exit (including on exception)
4. Add an assertion at the start of every tenant-aware task: `assert organization_id is not None` before any database access
5. Add logging that records `organization_id` on every task execution for audit trail
6. For periodic tasks, consider per-tenant Celery Beat schedules (e.g., via `django-celery-beat`-style dynamic scheduling adapted for FastAPI)

**Detection:** Add integration tests that: (a) create data for Tenant A, (b) run a task for Tenant B, (c) verify Tenant B's output contains ZERO of Tenant A's data. Add audit logging that flags mismatches between task's `organization_id` and the data it writes/reads.

**Phase:** Backend tenant isolation phase. Every monitor and scheduled task needs refactoring before the system goes multi-tenant.

---

### Pitfall 4: Dual Authentication Systems Creating Security Gaps

**What goes wrong:** The current system uses custom session-based auth (cookie `session_token`, `sessions` table, `AuthService.validate_session()`). Supabase Auth uses JWTs with `auth.uid()`. During transition, running both systems simultaneously creates a split-brain scenario: (a) Supabase RLS policies reference `auth.uid()` and `auth.jwt()` which only work with Supabase Auth, (b) the custom backend uses SQLAlchemy sessions via the `postgres` role which bypasses RLS entirely, (c) the Cloudflare Access middleware adds a third auth layer. Any bug in determining which auth system to use for a given request could route a client request through the operator/admin path, bypassing all tenant isolation.

**Why it happens:** "We'll keep the old auth for the admin and add Supabase Auth for clients" sounds reasonable but creates a system where two authentication mechanisms coexist with different session models, different security properties, and different database access patterns. The `postgres` role used by SQLAlchemy sessions bypasses all RLS -- if a client request accidentally hits the old auth path, it has god-mode database access.

**Cyphron-specific evidence:**
- `backend/app/api/deps.py`: Custom `get_current_user` uses cookie-based sessions with no tenant concept
- `backend/app/middleware/cf_access.py`: Cloudflare Access adds JWT validation as a separate layer
- `backend/app/database.py`: Single async engine connecting as `postgres` role (bypasses RLS by design)
- `backend/app/models/session.py`: Custom session model with 7-day expiry
- `backend/app/models/user.py`: `User` model has no FK to any organization, no role field

**Consequences:** If a client's request is routed through the old auth path (e.g., via a misconfigured reverse proxy, a stale cookie, or a frontend routing bug), they bypass all RLS and can access all data. Conversely, if the admin's request goes through Supabase Auth without the proper admin role, they lose access to platform management functions.

**Prevention:**
1. Migrate to Supabase Auth for ALL users -- both client users and admin (Henrique). Do not maintain two auth systems
2. Use Supabase Custom Access Token Hooks to embed `organization_id` and `role` (e.g., `client_user`, `platform_admin`) in every JWT
3. Replace the custom `get_current_user` dependency with a new `get_authenticated_user` that validates the Supabase JWT and extracts tenant claims
4. For backend-only operations (Celery tasks, webhooks, internal APIs), use a Supabase `service_role` key with explicit tenant scoping in every query -- never rely on RLS for backend-to-backend calls
5. Remove the custom session table and auth service entirely after migration -- dead code paths are security liabilities
6. Define a clear auth flow diagram: `client login -> Supabase Auth -> JWT with claims -> backend validates JWT -> extracts organization_id -> scopes all queries`

**Detection:** Penetration testing matrix: (a) no auth -> 401, (b) expired JWT -> 401, (c) valid JWT for Tenant A accessing Tenant B's endpoints -> 403, (d) client JWT accessing admin endpoints -> 403, (e) admin JWT accessing client security data -> 403.

**Phase:** Authentication migration phase. Must happen after the data model has `organization_id` but before any client-facing features are built.

---

### Pitfall 5: Vibecoded Input Validation Gaps Becoming Multi-Tenant Attack Vectors

**What goes wrong:** Veracode's 2025 State of Software Security report found that 45% of AI-generated code fails security tests. XSS appeared in 86% of AI-generated cases, SQL injection in 20%, and 14% used weak cryptography. A security audit of Lovable-built apps found that 170 applications had data-exposure vulnerabilities, with one flaw exposing 18,697 user records from an unprotected Supabase database. The Cyphron codebase was vibecoded in 5 days (24.9K LOC, 133 commits) and the PROJECT.md explicitly states: "Codigo atual foi vibecoded, hardening obrigatorio antes de dados reais." In a single-operator internal tool, these vulnerabilities are low-risk. In a multi-tenant SaaS where untrusted users create accounts and input data, every unvalidated input becomes a cross-tenant attack vector.

**Why it happens:** AI code generation optimizes for functionality, not defense-in-depth. Rapid prototyping skips output encoding, CSRF protection, input length limits, and type coercion validation. The vibecoded codebase likely has patterns that "work" but are not safe for adversarial input.

**Cyphron-specific attack surface:**
- Log ingest endpoint (`/api/logs/ingest`) accepts bulk log lines from external servers -- injection point for malicious log data that gets stored and rendered
- AI summary service sends client data to OpenRouter API -- prompt injection risk where one tenant's crafted data extracts context from another tenant's summary
- Report generation renders HTML/PDF with client-provided data (client name, domain names, alert descriptions) -- stored XSS in PDF reports
- Client names and emails are user-provided strings rendered in the dashboard UI and email templates
- The `expected_countries` field stores raw JSON from user input without schema validation
- Endpoint URLs in the `endpoints` table could be internal IPs or cloud metadata URLs -- SSRF via the uptime monitoring system

**Consequences:** Cross-tenant XSS (Tenant A injects script that executes in Tenant B's dashboard or admin panel), stored XSS in PDF reports sent to clients, prompt injection revealing other tenants' data via AI summaries, SSRF via malicious monitoring endpoints, SQL injection via log parsing.

**Prevention:**
1. Run OWASP ZAP and Snyk against the codebase BEFORE deploying multi-tenant features
2. Add strict Pydantic validators on ALL input schemas: URL format validation, string length limits, allowed character sets
3. Sanitize all user-provided content before rendering in HTML/PDF (HTML-escape client names, alert descriptions, etc.)
4. Validate endpoint URLs: reject private IP ranges (10.x, 172.16.x, 192.168.x, 169.254.169.254), reject non-HTTP(S) schemes
5. Isolate AI prompts per tenant: never include data from multiple tenants in a single prompt, sanitize user-provided strings before including in prompts
6. Add Content Security Policy headers for the client dashboard
7. Rate-limit all endpoints per tenant, not just globally

**Detection:** Security audit checklist before launch: input validation coverage on every endpoint, output encoding in every template, CSRF protection on state-changing operations, CSP headers present, dependency vulnerability scan clean.

**Phase:** Security hardening phase. Should happen BEFORE any external user access. Ideally the very first phase of work.

---

### Pitfall 6: RLS Policy Performance Cliff on High-Volume Tables

**What goes wrong:** RLS policies add an implicit `WHERE` clause to every query. On high-volume tables like `access_logs` (stores every parsed log line from client web servers) and `monitor_results` (stores every uptime check result, running every 3 minutes per endpoint), this can cause 10-100x performance degradation if the `organization_id` column is not properly indexed. Supabase's own documentation confirms that missing indexes on columns referenced in RLS policies is the single most common performance killer.

**Why it happens:** Developers enable RLS, write correct policies, test with small datasets, and ship. In production with thousands of log entries and monitor results, the lack of indexes on `organization_id` causes Postgres to do sequential scans on every query. Additionally, RLS policy functions like `auth.uid()` that involve subquery joins add overhead -- but wrapping them in `SELECT` (e.g., `(SELECT auth.uid())` instead of `auth.uid()`) allows the optimizer to cache the result once per query instead of evaluating per row.

**Cyphron-specific evidence:**
- `access_logs` has existing indexes on `(client_id, logged_at)` and `(client_id, source_ip)` -- these reference `client_id`, not `organization_id`. They need updating or duplicating
- `monitor_results` has an index on `client_id` -- same issue
- `security_scores`, `alerts`, `ai_summaries`, `cve_findings`, `log_detections`, `cloudflare_snapshots` all need indexed `organization_id`
- Supabase docs show a concrete example: a policy that took ~450ms for 10,000 rows dropped to ~45ms after index + function optimization
- The current `access_logs` table will grow continuously as clients ingest server logs -- this is the highest-volume table

**Consequences:** Dashboard loads that take 200ms in development take 5-10 seconds in production with real data volume. Sparkline queries that aggregate monitor results become unusably slow. The entire UX degrades, making the product feel broken.

**Prevention:**
1. Create B-tree indexes on `organization_id` for EVERY table in the same migration that adds the column
2. For frequently-queried tables, create compound indexes: `(organization_id, created_at)`, `(organization_id, client_id)`, `(organization_id, severity)`
3. Use the `(SELECT auth.uid())` pattern in all RLS policies to enable initPlan caching
4. Use `CREATE INDEX CONCURRENTLY` in migrations to avoid table locks on large tables
5. Run `EXPLAIN ANALYZE` on every critical query path with RLS enabled before deploying
6. Use the Supabase Performance Advisor and Security Advisor to detect missing indexes
7. For `access_logs` specifically, consider table partitioning by `organization_id` or by month once volume exceeds 1M rows

**Detection:** Benchmark critical queries (dashboard load, sparkline, alert list, score history) with and without RLS on realistic data volumes. Any query >100ms needs index optimization. Monitor `pg_stat_user_tables` for sequential scans after RLS is enabled.

**Phase:** Data model migration phase. Indexes MUST be created in the same migration that adds `organization_id`. Never add RLS policies without indexes.

---

## Moderate Pitfalls

Mistakes that cause significant rework, degraded UX, or operational complexity. Should be addressed early but are not immediate data breach risks.

---

### Pitfall 7: Billing Integration as Afterthought (Stripe Webhook Complexity)

**What goes wrong:** Adding billing to a previously-free internal tool is deceptively complex. Common first-time mistakes: (a) processing Stripe webhooks synchronously -- Stripe expects a 200 response within 20 seconds, and slow processing causes retries and duplicate event handling, (b) storing subscription prices and plan details in your database instead of treating Stripe as the source of truth, (c) not handling webhook retry/dedup (Stripe retries failed webhooks for up to 3 days), (d) building custom payment forms instead of using Stripe Checkout, (e) not handling edge cases like failed payments, upgrades/downgrades mid-billing-cycle, trial periods, proration, and cancellation with remaining days.

**Why it happens:** "Just add Stripe" appears simple in tutorials. The reality is that billing has more edge cases than the core product. Subscription state management, failed payment retry logic, webhook idempotency, and plan changes mid-cycle all require careful architecture.

**Cyphron-specific considerations:**
- Brazilian market requires PIX and Boleto payment methods (not just credit cards) -- Stripe Brazil supports PIX since 2023
- R$600/month subscription + R$3,000-4,500 setup fee requires handling both one-time charges AND recurring billing
- Plan changes (basic self-service -> enterprise with onboarding) need proration logic
- MRR tracking for business metrics requires accurate billing state
- Webhook processing should use the existing Celery infrastructure, not block the API server

**Prevention:**
1. Use Stripe Checkout (hosted payment page) -- never build custom card/PIX forms
2. Acknowledge webhooks immediately (return 200), enqueue processing to Celery
3. Stripe is the source of truth for ALL billing data -- your database mirrors state via webhooks, never duplicates it
4. Use idempotency keys on all Stripe API calls to prevent double-charging
5. Handle PIX and Boleto payment methods from day one if targeting Brazilian SMBs
6. Start with a simple `subscription_status` enum in your organization model: `trialing`, `active`, `past_due`, `canceled`. Sync from Stripe webhooks
7. Use the Stripe Customer Portal for plan management/cancellation -- do not build your own

**Detection:** Test with Stripe CLI (`stripe listen --forward-to localhost:8080/api/webhooks/stripe`). Simulate: successful payment, failed payment, payment retry, subscription upgrade, subscription cancellation, webhook replay. Verify database state matches Stripe state after each scenario.

**Phase:** Billing phase. Can be deferred until after multi-tenant auth and data isolation are working. Do not block the first tenant on billing integration.

---

### Pitfall 8: Frontend State Contamination Between Tenants

**What goes wrong:** React's in-memory state, localStorage, sessionStorage, and browser cache can leak data between tenants if a user belongs to multiple organizations, switches accounts, or if session management has gaps. Cached API responses for Tenant A remain visible when the user logs in as Tenant B. React Query/SWR caches hold stale data from the previous tenant. localStorage tokens persist after logout and could grant access to a previous tenant's data on re-login.

**Why it happens:** The current Cyphron frontend was built for a single operator who sees everything -- there is no concept of "current tenant context" in the React app. The dashboard loads all clients via a global `find_all()` endpoint. There are no cache keys scoped by tenant. The `session_token` cookie has no tenant information.

**Cyphron-specific evidence:**
- Frontend stores `session_token` as a cookie with no tenant scoping
- Dashboard fetches all clients, all alerts, all scores -- no tenant filtering on the frontend
- No `TenantContext` or `OrganizationProvider` exists in the React app
- If React Query caches responses from the "all clients" endpoint, switching tenants shows stale data

**Prevention:**
1. NEVER use the frontend to filter tenant data -- all scoping must happen server-side via JWT claims
2. On logout or account switch, clear ALL browser storage: `localStorage.clear()`, `sessionStorage.clear()`, invalidate all React Query/SWR caches
3. Include `organization_id` in all React Query cache keys so cross-tenant data is never served from cache
4. Create a `TenantProvider` React context that wraps the entire app, provides current org info, and resets on tenant change
5. Force full page reload (not just SPA navigation) when switching organizations to guarantee clean state
6. Use Supabase Auth session management which handles JWT refresh and scoping

**Detection:** Test flow: login as Tenant A user, navigate through dashboard, log out, login as Tenant B user. Open browser DevTools: verify localStorage is clean, verify no cached API responses from Tenant A appear, verify Network tab shows fresh requests (not 304/cached).

**Phase:** Frontend conversion phase. Must be addressed when building the client self-service dashboard.

---

### Pitfall 9: Admin Panel Architecture Anti-Pattern (Henrique Seeing Client Security Data)

**What goes wrong:** The PROJECT.md explicitly states the admin panel should show "metricas da plataforma, gestao de planos, SEM acesso a dados de seguranca dos clientes." If admin access is implemented as "superuser that bypasses RLS" (the simplest and most common pattern), Henrique CAN see everything -- CVEs, attack logs, vulnerability scores, AI security summaries. This violates the stated design principle and creates LGPD liability: if Henrique has access to client security data, he becomes a data processor with additional legal obligations, and the "clients control their own data" selling point evaporates.

**Why it happens:** The easiest admin implementation is "bypass all restrictions." Every tutorial, every boilerplate, every SaaS framework defaults to "admin sees everything." Building an admin that deliberately CANNOT see certain data requires intentional architecture, not just role-based access.

**Cyphron-specific context:**
- Professor [FIAP mentor] (FIAP) specifically recommended this separation to eliminate legal risk
- Current system has Henrique seeing all client data -- this must change
- The value proposition is "PMEs control their own security data without intermediaries"
- LGPD Art. 46 places responsibility on whoever has access to personal data

**Prevention:**
1. Admin panel uses a SEPARATE set of API endpoints that only expose aggregate/billing data: org count, MRR, subscription status, last_active timestamp
2. Admin JWT role does NOT grant access to security data tables (alerts, cve_findings, monitor_results, access_logs, security_scores, ai_summaries)
3. RLS policies for admin: explicit DENY on security data tables, ALLOW only on platform management tables (organizations, subscriptions, billing)
4. Create database views for the admin dashboard that only expose non-sensitive aggregate columns
5. Audit logging on all admin actions to prove the admin does not access client security data
6. The admin panel frontend should have NO routes or components for viewing individual client security data

**Detection:** Attempt to access `/api/clients/{id}/cves`, `/api/alerts?client_id=X`, `/api/monitors/sparkline/{id}`, `/api/scores/{id}` with an admin-role JWT. ALL must return 403. Run a query audit to verify the admin role never touches security tables.

**Phase:** Admin panel design phase. Must be designed ALONGSIDE the tenant isolation model, not retrofitted after.

---

### Pitfall 10: Migration Downtime and Data Integrity During Schema Transition

**What goes wrong:** Adding `organization_id` to 19 existing tables, backfilling values, creating indexes, adding NOT NULL constraints, updating foreign keys, and enabling RLS policies is a complex, multi-step migration. If executed in a single Alembic migration, it can lock tables for extended periods. If executed incrementally without coordination, some tables have tenant scoping while others do not -- creating a partially-enforced isolation that is worse than no isolation (it passes casual testing but leaks on untested paths). Adding NOT NULL columns to large tables (`access_logs`, `monitor_results`) requires backfilling defaults before the constraint can be enforced.

**Why it happens:** Alembic migrations run as a single transaction by default. Adding a column, backfilling millions of rows, creating an index, and adding a NOT NULL constraint in one transaction will lock the table for the entire duration. Celery Beat tasks running during the migration will fail on schema changes.

**Cyphron-specific considerations:**
- `access_logs` grows continuously with ingested log data -- potentially the largest table
- `monitor_results` accumulates one row per uptime check per endpoint every 3 minutes
- Sequential revision IDs (`010`, `011`, `012`) will conflict if multiple developers work on migrations simultaneously
- 19 tables need synchronized migration -- partial completion leaves the system in an inconsistent state
- Celery Beat schedules will fire during long migrations and fail

**Prevention:**
1. Break the migration into multiple Alembic revisions: (a) add `organization_id` as NULLABLE, (b) backfill in batches of 1000 rows, (c) create indexes CONCURRENTLY, (d) add NOT NULL constraint, (e) add RLS policies
2. Stop Celery Beat before running migrations, restart after completion
3. Test the full migration sequence on a copy of the production database before running on prod
4. Use `CREATE INDEX CONCURRENTLY` to avoid table locks (requires `autocommit` mode in Alembic -- set `op.execute("COMMIT")` before the concurrent index creation)
5. Switch to UUID-based Alembic revision IDs to prevent conflicts
6. Keep a tested rollback plan for each migration step
7. Set a maintenance window and communicate it to active clients (if any exist at migration time)

**Detection:** Measure migration time on a copy of the production database. If any step takes >30 seconds, it needs optimization. Verify zero data loss by comparing row counts and checksums before and after migration.

**Phase:** Data model migration phase. Must be carefully planned and rehearsed before execution.

---

## Minor Pitfalls

Issues that cause friction, technical debt, or minor bugs. Should be tracked but can be addressed incrementally.

---

### Pitfall 11: Email and Notification Routing Confusion in Multi-Tenant

**What goes wrong:** The current email system sends reports and alerts to a client email address set by the operator. In multi-tenant, emails must route through tenant-specific configuration: each organization may have multiple users who receive notifications, users may have individual notification preferences, and branded templates may differ per plan. Sending Tenant A's security report to an email address belonging to Tenant B is a data breach.

**Prevention:**
1. Derive email recipients from the organization's user list, not from a single `email` column on the old `clients` table
2. Include `organization_id` validation before sending any email: recipient must belong to the same organization
3. Queue emails via Celery with `organization_id` as metadata for audit trail
4. Use the existing `email_logs` table (add `organization_id` to it) to track which tenant received what
5. Implement per-user notification preferences within each organization

**Phase:** Notification system refactor, after core multi-tenant isolation is working.

---

### Pitfall 12: API Key Scoping for Log Ingest in Multi-Tenant

**What goes wrong:** The current log ingest endpoint (`/api/logs/ingest`) authenticates via API key (`X-Api-Key` header) that maps directly to a `client_id` through the `api_key_hash` column on the `clients` table. In multi-tenant, the API key must map to both an `organization_id` AND a specific monitored site within that organization. If API keys are not scoped to organizations, a leaked key from one tenant could be used to ingest malicious log data into another tenant's monitoring pipeline, corrupting their security analysis.

**Prevention:**
1. API keys must be scoped to `organization_id`, not just the monitored site
2. The `verify_api_key` dependency must verify the API key belongs to the organization that owns the target site
3. Rate limit ingest per API key AND per organization
4. Provide a key management UI where tenant users can create, rotate, and revoke API keys
5. Log all ingest attempts with `organization_id` for audit

**Phase:** API refactoring phase, aligned with tenant isolation work.

---

### Pitfall 13: Test Fixtures and Seed Data Assuming Single-Tenant Schema

**What goes wrong:** The codebase has seed scripts (`seeds/seed_sample_data.py`, `seeds/seed_operators.py`, `seeds/seed_monitor_data.py`) and test fixtures (`tests/conftest.py`) that assume the current single-tenant schema. Adding `organization_id` as a required column breaks ALL seeds and most tests. Worse, if tests are updated to pass but do not actually test cross-tenant isolation, they give false confidence -- tests pass in CI while the app leaks data in production.

**Prevention:**
1. Update test fixtures FIRST when changing the data model -- tests should ENFORCE tenant isolation, not just pass
2. Create a `create_test_organization()` fixture that all tests use as a prerequisite
3. Add dedicated cross-tenant isolation tests: create data for Org A, authenticate as Org B user, verify 0 results returned on every data endpoint
4. Update seed scripts to create a default organization and assign all sample data to it
5. Add CI validation: if a new endpoint is added without a corresponding cross-tenant test, the PR is flagged

**Phase:** Must be done alongside every data model change. Not a separate phase -- it is part of every phase.

---

### Pitfall 14: Onboarding UX Assuming Technical Users

**What goes wrong:** The current system was designed for a cybersecurity professional. Self-service onboarding for Brazilian PMEs without technical teams requires a fundamentally different UX. If the signup flow asks for "endpoint URLs to monitor," "DNSBL providers," "Cloudflare zone IDs," or "nginx log format," non-technical business owners will abandon onboarding immediately. The PROJECT.md states: "UX simples focada em PMEs sem time tecnico."

**Prevention:**
1. Onboarding asks for domain name ONLY -- auto-discover endpoints, SSL certificates, DNS records, and technology stack
2. Cloudflare integration should be optional, guided with screenshots, and offer a "connect later" option
3. Log ingest setup should provide copy-paste one-liner scripts for common platforms
4. Use progressive disclosure: show advanced settings only after basic monitoring is running and delivering value
5. Include a "what to expect" step: "Your first security report will arrive in 24 hours. We are learning your site's baseline."
6. Design in Portuguese (already the plan) with non-technical language

**Phase:** Onboarding UX design phase. Design this before building, user-test with non-technical business owners.

---

### Pitfall 15: Alembic Migration Revision Conflicts

**What goes wrong:** The current codebase uses sequential integer revision IDs (`001` through `010`). Adding multi-tenant features generates many migrations (schema changes, backfills, indexes, RLS policies, new tables). If developed across branches or over time, sequential IDs collide and require manual renumbering.

**Prevention:**
1. Switch to UUID-based revision IDs immediately (Alembic default behavior when `revision_id` is not manually set)
2. Coordinate migration order: schema changes first, then backfill, then constraints, then RLS policies
3. Test `alembic upgrade head` and `alembic downgrade -1` on every PR
4. Consider squashing migrations before production deploy to reduce the chain

**Phase:** Implement immediately as part of any development work.

---

## Phase-Specific Warnings

| Phase Topic | Likely Pitfall | Severity | Mitigation |
|-------------|---------------|----------|------------|
| Security hardening | Pitfall 5 (vibecoded vulnerabilities) | CRITICAL | OWASP scan before any external access, Pydantic strict mode everywhere |
| Data model redesign | Pitfall 2 (terminology confusion), Pitfall 10 (migration downtime) | CRITICAL | Define glossary first, multi-step migration, rehearse on DB copy |
| Auth migration | Pitfall 4 (dual auth systems), Pitfall 1 (IDOR) | CRITICAL | Single auth system (Supabase Auth), JWT-based tenant scoping |
| Backend tenant isolation | Pitfall 1 (missing scoping), Pitfall 3 (Celery context) | CRITICAL | Auto-append tenant filter, explicit tenant_id in every task |
| RLS policies | Pitfall 2 (no tenant column), Pitfall 6 (performance) | CRITICAL | Add indexes before policies, benchmark with EXPLAIN ANALYZE |
| Frontend conversion | Pitfall 8 (state contamination) | MODERATE | TenantProvider, cache invalidation, server-only data filtering |
| Admin panel | Pitfall 9 (data access anti-pattern) | MODERATE | Separate API surface, explicit deny on security data tables |
| Billing integration | Pitfall 7 (Stripe complexity) | MODERATE | Stripe Checkout, async webhooks, Stripe as source of truth |
| Onboarding UX | Pitfall 14 (technical assumptions) | MODERATE | Domain-only signup, auto-discovery, progressive disclosure |
| Celery refactoring | Pitfall 3 (context loss/contamination) | CRITICAL | Dispatcher + per-tenant tasks, explicit args, context cleanup |
| LGPD compliance | Pitfall 9 (admin seeing client data) | CRITICAL | Architectural separation, audit logs, admin-only aggregates |
| Testing | Pitfall 13 (false confidence) | MODERATE | Cross-tenant isolation tests mandatory in CI for every endpoint |

---

## Recommended Phase Order (Based on Pitfall Dependency Chain)

The order below ensures no critical pitfall is left unmitigated when dependent phases begin:

1. **Security Hardening** -- Pitfall 5. Audit and fix the vibecoded attack surface before any external user has access
2. **Data Model + Terminology** -- Pitfalls 2, 10. Define org/tenant/site glossary, add `organization_id` to all tables, create indexes, backfill
3. **Auth Migration** -- Pitfalls 1, 4. Switch to Supabase Auth for all users, embed `organization_id` in JWT, kill dual auth
4. **Backend Tenant Isolation** -- Pitfalls 1, 3. Mandatory tenant scoping on all queries, refactor Celery tasks to per-tenant pattern
5. **RLS Policies** -- Pitfall 6. Enable after backend isolation is verified and indexes are in place, benchmark performance
6. **Frontend Conversion** -- Pitfall 8. TenantProvider, cache management, client self-service dashboard
7. **Admin Panel** -- Pitfall 9. Separate admin API surface with explicit data access restrictions
8. **Billing** -- Pitfall 7. Stripe Checkout + PIX, webhook processing via Celery
9. **Onboarding UX** -- Pitfall 14. Domain-only signup with auto-discovery and progressive disclosure

---

## Sources

### Multi-Tenant Architecture and Pitfalls
- [Developer's Guide to SaaS Multi-Tenant Architecture -- WorkOS](https://workos.com/blog/developers-guide-saas-multi-tenant-architecture)
- [Multi-Tenant Architecture with FastAPI: Patterns and Pitfalls -- Medium](https://medium.com/@koushiksathish3/multi-tenant-architecture-with-fastapi-design-patterns-and-pitfalls-aa3f9e75bf8c)
- [FastAPI Multi-Tenancy: 5 Isolation Patterns That Scale -- Medium](https://medium.com/@ThinkingLoop/fastapi-multi-tenancy-5-isolation-patterns-that-scale-f381c50e262e)
- [Multi-Tenant Design with FastAPI: Tenant Isolation and Authorization -- Greeden](https://blog.greeden.me/en/2026/03/10/introduction-to-multi-tenant-design-with-fastapi-practical-patterns-for-tenant-isolation-authorization-database-strategy-and-audit-logs/)
- [Multi-Tenant SPAs: Dos and Don'ts -- Marmelab](https://marmelab.com/blog/2022/12/14/multitenant-spa.html)
- [Multi-Tenancy in React Applications -- Clerk](https://clerk.com/articles/multi-tenancy-in-react-applications-guide)
- [Six Shades of Multi-Tenant Mayhem -- Medium](https://borabastab.medium.com/six-shades-of-multi-tenant-mayhem-the-invisible-vulnerabilities-hiding-in-plain-sight-182e9ad538b5)
- [2026 Tenant Isolation Guide -- Qrvey](https://qrvey.com/blog/tenant-isolation/)
- [Multi-Tenant Architecture Strategies 2026 -- GainHQ](https://gainhq.com/blog/multi-tenant-architecture/)
- [SaaS Migration: Real-World Multi-Tenant Transformation -- AWS re:Invent](https://d1.awsstatic.com/events/Summits/reinvent2022/SAS306_SaaS-migration-Inside-a-real-world-multi-tenant-transformation.pdf)

### Supabase RLS and Multi-Tenancy
- [Row Level Security -- Supabase Docs](https://supabase.com/docs/guides/database/postgres/row-level-security)
- [RLS Performance and Best Practices -- Supabase Docs](https://supabase.com/docs/guides/troubleshooting/rls-performance-and-best-practices-Z5Jjwv)
- [Custom Claims and RBAC -- Supabase Docs](https://supabase.com/docs/guides/database/postgres/custom-claims-and-role-based-access-control-rbac)
- [Custom Access Token Hook -- Supabase Docs](https://supabase.com/docs/guides/auth/auth-hooks/custom-access-token-hook)
- [JWT Claims Reference -- Supabase Docs](https://supabase.com/docs/guides/auth/jwt-fields)
- [Token Security and Row Level Security -- Supabase Docs](https://supabase.com/docs/guides/auth/oauth-server/token-security)
- [Supabase RLS Best Practices: Production Patterns -- MakerKit](https://makerkit.dev/blog/tutorials/supabase-rls-best-practices)
- [Multi-Tenant Applications with RLS on Supabase -- AntStack](https://www.antstack.com/blog/multi-tenant-applications-with-rls-on-supabase-postgress/)
- [Enforcing RLS in Multi-Tenant Architecture -- DEV Community](https://dev.to/blackie360/-enforcing-row-level-security-in-supabase-a-deep-dive-into-lockins-multi-tenant-architecture-4hd2)
- [Supabase RLS Guide: Policies That Actually Work -- DesignRevision](https://designrevision.com/blog/supabase-row-level-security)

### Billing and Stripe
- [Integrate a SaaS Business on Stripe -- Stripe Docs](https://docs.stripe.com/saas)
- [Build a Subscriptions Integration -- Stripe Docs](https://docs.stripe.com/billing/subscriptions/build-subscriptions)
- [Stripe Subscription Notes from First-Time SaaS Builder -- Medium](https://medium.com/@mustafaturan/stripe-subscription-notes-from-a-first-time-saas-builder-d2034f5d0006)
- [SaaS Stripe Integration: Billing Made Simple 2026 -- DesignRevision](https://designrevision.com/blog/saas-stripe-integration)

### Vibecoded Security
- [45% of Vibe-Coded Apps Have Security Vulnerabilities -- Geminate Solutions](https://geminatesolutions.com/blog/ai-code-audit)
- [Security Risks of Vibe Coding -- Kaspersky](https://www.kaspersky.com/blog/vibe-coding-2025-risks/54584/)
- [Vibe Coding Against OWASP Top 10 2025 -- SoftwareMill](https://softwaremill.com/vibe-coding-against-owasp-top-10-2025/)
- [Vibe Coding Security: Risks and Secure AI Coding -- Checkmarx](https://checkmarx.com/blog/security-in-vibe-coding/)
- [The Risks of Vibe Coding -- Retool](https://retool.com/blog/vibe-coding-risks)

### LGPD and Data Compliance
- [Multi-Tenant SaaS Privacy: Data Isolation and Compliance -- ComplyDog](https://complydog.com/blog/multi-tenant-saas-privacy-data-isolation-compliance-architecture)
- [Brazil LGPD: Complete Data Protection Compliance Guide for SaaS -- ComplyDog](https://complydog.com/blog/brazil-lgpd-complete-data-protection-compliance-guide-saas)
- [SaaS Privacy Compliance Requirements 2025 Guide -- SecurePrivacy](https://secureprivacy.ai/blog/saas-privacy-compliance-requirements-2025-guide)

### Celery Multi-Tenant Context
- [Multi-Tenancy in Django -- Viget](https://www.viget.com/articles/multi-tenancy-in-django/) (tenant context in background jobs pattern)
- [tenant-schemas-celery -- GitHub](https://github.com/maciej-gol/tenant-schemas-celery) (reference implementation for tenant-aware Celery)

### SQLAlchemy Multi-Tenant Patterns
- [Python FastAPI Postgres SQLAlchemy RLS Multitenancy -- Aditya Mattos](https://adityamattos.com/multi-tenancy-in-python-fastapi-and-sqlalchemy-using-postgres-row-level-security)
- [FastAPI Multi-Tenancy Discussion -- GitHub](https://github.com/fastapi/fastapi/discussions/7564)
- [sqlalchemy-tenants -- GitHub](https://github.com/Telemaco019/sqlalchemy-tenants)

### Data Migration
- [Multi-Tenant Schema Migration -- Citus Docs](https://docs.citusdata.com/en/v7.4/develop/migration_mt_schema.html)
- [Multi-Tenant Data Model Transitioning -- Citus Docs](https://docs.citusdata.com/en/v7.1/migration/transitioning.html)
- [Data Migration -- AWS SaaS Storage Strategies Whitepaper](https://docs.aws.amazon.com/whitepapers/latest/multi-tenant-saas-storage-strategies/data-migration.html)

---
*Pitfalls research for: Cyphron v3.0 SaaS Multi-Tenant Conversion*
*Researched: 2026-04-01*
*Supersedes: v2.0 pitfalls research (2026-03-25) for multi-tenant-specific concerns*
*v2.0 infrastructure pitfalls (Supabase pooling, Cloudflare Tunnel, email deliverability, WeasyPrint) remain valid*
