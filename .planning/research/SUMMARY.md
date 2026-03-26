# Project Research Summary

**Project:** Cyphron v2.0 — Client-Ready Security Monitoring Platform
**Domain:** Managed security monitoring SaaS for Brazilian SMEs (PMEs)
**Researched:** 2026-03-25
**Confidence:** HIGH

## Executive Summary

Cyphron v2.0 is the hardening and productization of a functioning v1.0 security monitoring MVP. The research consensus is clear: the v1.0 codebase is technically sound but not client-safe. It contains several critical vulnerabilities introduced during rapid prototyping — a default SECRET_KEY that can be discovered, plaintext storage of client API keys and Cloudflare tokens, no session invalidation on password reset, and Docker Compose exposing Postgres and Redis ports publicly. These must be resolved before any real client data enters the system. The recommended sequencing is: security hardening first, infrastructure migration second, client-facing deliverables third, and operational flows fourth. No new infrastructure can be trusted until the security foundation is solid.

The infrastructure transition is configuration-driven rather than architectural. Supabase replaces local Docker Postgres with zero code rewrites — the change is engine configuration only. The recommended approach is the Supabase direct connection (port 5432, session mode) rather than the transaction pooler, which sidesteps the most dangerous pitfall of the migration: asyncpg prepared statement errors with Supavisor. Cloudflare Tunnel eliminates the need for a reverse proxy and opens no inbound ports on the VPS. Cloudflare Access adds a zero-trust identity gate at the network edge, but the backend must also validate the injected JWT header independently — trusting only the edge is a false sense of security explicitly documented by Cloudflare.

The client-facing deliverables (PDF reports, email alerts, automated scheduling) build on existing capabilities that already work. The PDF stack (WeasyPrint + Matplotlib + Jinja2) is proven; what changes is the template design and branding. The email stack (fastapi-mail) already handles password reset; extending it to alert notifications and report delivery is additive. The LGPD compliance framing in reports is the primary differentiator that justifies the R$600/month price point — a technical monitoring report reframed as legal evidence of security governance. Features to explicitly avoid in v2.0: client portal, white-label theming, RBAC, real-time WebSockets, and billing integration. These add complexity without serving the 1-5 client scale.

## Key Findings

### Recommended Stack

The existing v1.0 stack (FastAPI, SQLAlchemy, Celery, React 19, Vite 8, shadcn/ui, WeasyPrint, OpenRouter) is validated and unchanged. V2.0 adds only three new Python packages, one Docker service, and configuration changes.

**New dependencies:**
- `PyJWT[crypto]>=2.12.1` — JWT encoding/decoding, replacing abandoned `python-jose` (last release 2021). Also required for Cloudflare Access RS256 token validation. Drop-in API replacement for HS256 usage.
- `Secweb>=1.30.10` — 16 security headers (CSP, HSTS, X-Frame-Options, etc.) in one ASGI middleware call. Zero external dependencies.
- `structlog>=25.5.0` — Structured JSON audit logging with bound context (user_id, client_id, IP, action). Required for LGPD Art. 50 accountability.
- `cloudflared` (Docker image) — Cloudflare Tunnel service, no Python dependency. Outbound-only connection, no open ports.

**Removals:**
- `python-jose[cryptography]` — replaced by PyJWT.
- Local `postgres` Docker service — replaced by Supabase.

**Configuration-only changes:**
- Supabase: direct connection (port 5432) with `pool_recycle=300` and `pool_pre_ping=True` for WAN stability. No `NullPool` or prepared statement disabling needed when using session mode.
- Alembic: already uses `NullPool`, works against Supabase unchanged.
- Resend as SMTP provider (100 emails/day free tier, simple SMTP relay, compatible with existing `fastapi-mail` config).

See `.planning/research/STACK.md` for version compatibility matrix, migration checklist, and alternatives considered.

### Expected Features

**Must have (table stakes) — v2.0 blockers:**
- Security headers (CSP, HSTS, X-Frame-Options) — any client security audit would find their absence
- Rate limiting on all auth endpoints — brute force protection is basic hygiene; `slowapi` already installed
- Input validation hardening — audit all Pydantic models for length limits and regex patterns
- Audit logging with structlog — LGPD Art. 50 accountability requirement; who did what, when
- SECRET_KEY fail-fast — app must refuse to start if SECRET_KEY matches the known default string
- Credential encryption at rest — client API keys and Cloudflare tokens currently stored in plaintext
- Session invalidation on password reset — current implementation leaves stolen sessions valid
- Supabase migration — local Postgres in Docker is unacceptable for client data
- Cloudflare Tunnel — dashboard must not be publicly accessible; zero-trust is baseline for a security product
- Professional branded PDF report — R$600/month service requires polished deliverables
- Email alert notifications to clients — clients cannot depend solely on operator Telegram

**Should have (differentiators):**
- LGPD compliance section in PDF — maps monitoring to Art. 46/50; turns report into legal evidence
- AI-powered recommendations in alert emails — pipe existing AI summaries into email templates
- Security score trend chart in monthly report — proves improvement over time
- Client onboarding validation wizard — prevents broken monitoring configurations from launching
- Automated monthly report generation and delivery via Celery Beat

**Defer to v3.0:**
- Client login portal — multi-tenant complexity not warranted at 1-5 clients
- White-label theming — only matters with reseller partners
- RBAC — single operator; no roles to manage
- Real-time WebSocket alerts — Telegram + email is sufficient
- Billing/invoicing integration — use external invoicing tool
- i18n — all clients are Brazilian PMEs

See `.planning/research/FEATURES.md` for full feature dependency graph and anti-feature rationale.

### Architecture Approach

The v2.0 architecture adds a hardened middleware stack and replaces local infrastructure with managed cloud services, while keeping all existing component boundaries intact. The VPS runs Docker Compose with no inbound ports — all traffic flows through Cloudflare Tunnel outbound. Authentication is three-layered: Cloudflare Access at the edge, CF Access JWT validation middleware at the origin, and cookie session auth at the application level. Each layer is independently sufficient to block unauthorized access.

**Major components:**
1. `cloudflared` container — establishes encrypted QUIC tunnel to Cloudflare edge; replaces need for reverse proxy
2. FastAPI middleware stack — 5-layer stack in execution order: SecurityHeaders, AuditLog, CloudflareAccessMiddleware, CORS, RateLimiter
3. Supabase PostgreSQL — replaces local Docker Postgres; direct connection (port 5432) with `pool_recycle=300`
4. Celery Worker — adds email sending tasks alongside existing monitor tasks
5. Celery Beat — adds scheduled monthly report generation and email delivery
6. EmailService — new service layer composing Jinja2 email templates; always called via Celery, never in request cycle
7. AuditLog model — new database table for LGPD-compliant audit trail of all mutating operations

**Key pattern — async email via task queue:** API routes never send email directly. They dispatch `send_alert_email.delay(alert_id)`. This keeps API response times fast and email failures isolated from the main flow.

**Key pattern — environment-driven switching:** `CloudflareAccessMiddleware` skips validation when `CF_ACCESS_TEAM_DOMAIN` is empty, enabling local dev without Cloudflare. Same codebase runs in dev (Docker Postgres, no tunnel) and production (Supabase, Cloudflare Tunnel).

See `.planning/research/ARCHITECTURE.md` for complete middleware ordering, Docker Compose configuration, and network topology diagram.

### Critical Pitfalls

1. **Default SECRET_KEY in production** — `config.py` ships with a known default string. If `.env` is missing, the app starts with a known secret enabling session token forgery. Prevention: startup check that calls `sys.exit(1)` if `SECRET_KEY` matches the default. Recovery cost: HIGH.

2. **Cloudflare Tunnel without backend JWT validation** — Cloudflare Access only authenticates at the edge. Anyone who discovers the origin IP via Shodan, DNS history, or certificate transparency logs can bypass Cloudflare entirely. Prevention: `CloudflareAccessMiddleware` validates `CF-Access-JWT-Assertion` on every non-exempt request. Use Docker `expose:` not `ports:` in production compose.

3. **Supabase port confusion (session vs transaction mode)** — Use port 5432 (session/direct connection), which is compatible with asyncpg prepared statements and the existing QueuePool — no code changes needed. Port 6543 (transaction pooler) requires NullPool and disabled statement cache and is the pitfall to avoid. These are not contradictory; they are two different connection modes.

4. **Celery sync workers forget Supabase too** — `database_sync.py` derives its URL via string replacement from `DATABASE_URL`. After migrating, the sync engine must also get `pool_recycle=300` and `pool_pre_ping=True` for WAN stability. Frequently overlooked; causes Celery task failures post-migration.

5. **Plaintext client credentials in database** — `client.api_key` and `client.cloudflare_token` stored as readable strings. A single database breach exposes all client infrastructure access. Prevention: encrypt with `cryptography.fernet`, store key in env var. Must happen before any client data enters the system.

6. **WeasyPrint + web fonts = missing fonts in PDF** — WeasyPrint does not load CDN fonts during PDF generation. Bundle fonts as local WOFF2 files. Use explicit `break-after: page` between sections to prevent tables and charts splitting across pages.

7. **Email deliverability from Hetzner VPS** — Direct SMTP from a VPS IP is near-guaranteed spam in 2026. Use Resend as SMTP relay. Configure SPF, DKIM, and DMARC DNS records before sending the first client email.

See `.planning/research/PITFALLS.md` for complete pitfall list, "Looks Done But Isn't" checklist, and recovery strategies.

## Implications for Roadmap

Based on research, the feature dependency graph from FEATURES.md and the pitfall-to-phase mapping from PITFALLS.md both converge on the same four-phase structure. This structure is not arbitrary — security hardening cannot happen after infrastructure because you cannot secure what is already exposed, and client deliverables cannot be delivered before there is a secure channel to deliver them through.

### Phase 1: Security Hardening

**Rationale:** The critical pitfalls in the existing codebase (default SECRET_KEY, plaintext credentials, session hijacking) exist regardless of where the database lives. Fix these before migrating to Supabase puts real client data at risk. This phase has no external dependencies — it is entirely internal codebase changes.

**Delivers:** A codebase that is safe to put behind a real URL with real client data.

**Addresses from FEATURES.md:** Security headers (Secweb), rate limiting on all auth endpoints, input validation audit, audit logging (structlog), SECRET_KEY fail-fast, credential encryption at rest, session invalidation on password reset, PyJWT migration.

**Avoids from PITFALLS.md:** Default SECRET_KEY (Pitfall 3), plaintext credentials, session hijacking after password reset (Pitfall 10), no CSRF protection, timing attack on API key comparison, no audit logging.

**Research flag:** Well-documented patterns — skip research-phase. All libraries verified, all code changes identified by file and line in PITFALLS.md. Plan `setup_status` field on Client model now even though the onboarding wizard is Phase 4.

### Phase 2: Infrastructure Migration

**Rationale:** Once the codebase is secure, move to managed infrastructure. Supabase provides automatic backups. Cloudflare Tunnel removes all inbound ports. These must be done together — migrating to Supabase without the tunnel still leaves the dashboard publicly reachable.

**Delivers:** Production infrastructure with no inbound ports, managed database with backups, and zero-trust access control.

**Uses from STACK.md:** Supabase direct connection (port 5432), cloudflared Docker service, PyJWT for CF Access RS256 validation, Redis-backed slowapi rate limiting.

**Implements from ARCHITECTURE.md:** Production Docker Compose (no `ports:` mappings), CloudflareAccessMiddleware, CF-Connecting-IP aware rate limiting key function, pool_recycle on both async and sync engines.

**Avoids from PITFALLS.md:** asyncpg prepared statement errors (use port 5432 not 6543), Celery sync worker migration (Pitfall 2), Alembic migration workflow (Pitfall 5: pg_dump + alembic stamp head), cloudflared Docker networking (service names not localhost, Pitfall 9), CF Access JWT validation bypass (Pitfall 4), Docker port exposure.

**Research flag:** Supabase migration has edge cases. Execute migration checklist from STACK.md step by step and verify with `alembic check` and Supabase connection count dashboard. Resolve the log ingest Access policy exception (Service Token vs path bypass) before building the middleware skip-list.

### Phase 3: Professional Client Deliverables

**Rationale:** With secure and stable infrastructure, build the deliverables that justify the service fee. PDF redesign and email delivery are independent of each other but both depend on a trusted email domain (DNS records set up in Phase 2) and a stable database to query.

**Delivers:** Branded PDF reports with LGPD compliance section, transactional email templates for alert notifications and report delivery, automated monthly report scheduling via Celery Beat.

**Features from FEATURES.md:** PDF redesign with Cyphron branding, LGPD compliance section (Art. 46/50), cover page, security score trend chart, email alert notification templates, report delivery via email, automated Celery Beat scheduling.

**Avoids from PITFALLS.md:** WeasyPrint font bundling (Pitfall 6), page break strategy, email deliverability (Pitfall 7: Resend + SPF/DKIM/DMARC), sending from subdomain to protect main domain reputation.

**Research flag:** PDF template redesign has well-documented WeasyPrint constraints — skip research-phase. Email DNS setup (SPF/DKIM/DMARC) is standard but requires Resend dashboard configuration before any test sends.

### Phase 4: Client Operations

**Rationale:** Closes the gap between a working system and a maintainable operation. The onboarding wizard prevents broken monitoring configurations. Alert email notifications to clients complete the communication loop. E2E testing with real data validates everything end-to-end.

**Delivers:** Multi-step client onboarding wizard with per-step validation, alert email notifications dispatched to clients, "what to expect" post-onboarding guidance.

**Features from FEATURES.md:** Client onboarding checklist with step validation (endpoint reachable? Cloudflare token valid? WAF blocking monitor?), alert email notifications to clients, E2E test with real client data.

**Avoids from PITFALLS.md:** Onboarding without pre-flight validation (Pitfall 8), auto-dispatching all scans before onboarding completes, alert emails with only technical data (include plain-language summary and recommended action per UX pitfalls section).

**Research flag:** Onboarding wizard is application-specific UI flow — no external research needed. Follow multi-step validation approach from Pitfall 8 in PITFALLS.md.

### Phase Ordering Rationale

- Phase 1 before Phase 2: Migrating client data to a managed database before fixing exploitable vulnerabilities in the application layer is backwards. Secure the code before exposing it to the internet.
- Phase 2 before Phase 3: Email deliverability requires DNS records tied to the production domain, which requires the tunnel to be operating. PDF reports are only useful if there is a secure channel to deliver them through.
- Phase 3 before Phase 4: Onboarding welcome emails depend on email templates built in Phase 3. Client alert notifications require the email infrastructure to be operational.
- Client model additions (`client_email`, `email_alerts_enabled`, `email_report_enabled`, `setup_status`) should be planned as Phase 2 Alembic migrations even though the features that use them are built in Phases 3 and 4.

### Research Flags

**Needs deeper research or validation during planning:**
- Phase 2: Confirm Supabase session pooler endpoint (port 5432) resolves to IPv4 for Hetzner VPS without needing the paid IPv4 add-on.
- Phase 2: Resolve log ingest Access policy exception (Service Token vs path bypass) before implementing CloudflareAccessMiddleware skip-list.

**Standard patterns — skip research-phase:**
- Phase 1: All libraries verified, all code fixes identified by file and line.
- Phase 3 (PDF): WeasyPrint constraints fully documented; font bundling and page break strategy are known.
- Phase 3 (Email): Resend SMTP relay is commodity integration; fastapi-mail already proven in codebase.
- Phase 4: Application-specific wizard UI; no external API research needed.

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | HIGH | All libraries verified on PyPI with exact versions. Supabase connection config verified against official docs and multiple GitHub issues. Cloudflare Tunnel verified against official Docker Hub and developer tutorials. |
| Features | HIGH | Feature set grounded in existing v1.0 codebase analysis. Anti-features are well-reasoned business decisions, not guesses. LGPD article mapping verified against the law text. |
| Architecture | HIGH | Based on direct codebase inspection (all named source files) and Cloudflare/Supabase official documentation. Middleware ordering verified against FastAPI/Starlette LIFO behavior. |
| Pitfalls | HIGH | 5 of the 10 critical/moderate pitfalls identified via direct code inspection of named files and line numbers. Supabase pitfalls verified against multiple community reports and official guidance. |

**Overall confidence:** HIGH

### Gaps to Address

- **Supabase direct vs session pooler terminology:** ARCHITECTURE.md recommends direct connection (port 5432) and says existing `database.py` needs no code changes. STACK.md documents the NullPool pattern for transaction mode (port 6543) as a safeguard reference. During Phase 2, confirm which URL format is used and test under Celery load before promoting to production.
- **Cloudflare Access log ingest exception:** The `/api/logs/ingest` endpoint uses API key auth. The Access policy must either bypass this path or use a Service Token. This decision affects client onboarding instructions. Resolve before building the CF Access middleware skip-list.
- **Client model email + status fields:** `client_email`, `email_alerts_enabled`, `email_report_enabled`, and `setup_status` are needed in later phases but cheapest to add as Alembic migrations during Phase 2. Flag as Phase 2 migration tasks.

## Sources

### Primary (HIGH confidence)

- Supabase Connection Docs — connection modes, ports, SSL requirements
- Supabase Connection Management Docs — Supavisor transaction vs session mode
- Cloudflare Access + FastAPI Tutorial — official JWT validation guide
- Cloudflare JWT Validation Docs — JWKS endpoint, key rotation every 6 weeks
- Cloudflare Tunnel Docker Hub — official cloudflared image
- PyJWT 2.12.1 PyPI — latest version, Python >=3.9
- Secweb 1.30.10 PyPI — ASGI security headers middleware
- structlog 25.5.0 Docs — structured logging, bound loggers
- WeasyPrint Documentation — CSS rendering engine capabilities and limitations
- Direct code inspection: `auth.py`, `config.py`, `clients.py`, `deps.py`, `database.py`, `database_sync.py`, `celery_app.py`, `auth_service.py`, `security.py`, `log_ingest.py`, `pdf_service.py`, `main.py`, `docker-compose.yml`

### Secondary (MEDIUM confidence)

- Supabase FastAPI Connection Scaling Guide (community) — NullPool pattern validation
- Supabase Pooling + asyncpg Community Analysis — prepared statement incompatibility detail
- Cloudflare Bypass via Exposed Origin IP (security research, Nov 2025) — origin IP leak vectors
- WeasyPrint PDF Performance Guide (community) — page break strategy
- Transactional Email Best Practices 2026 (Mailtrap) — SPF/DKIM/DMARC setup

### Tertiary (informational)

- Supabase asyncpg Issues #39227, #35684, #36618 — community-reported prepared statement failures
- GitHub FastAPI Discussion #11345 — python-jose abandonment discussion
- CVE-2025-68481 — FastAPI Users OAuth vulnerability (relevant security advisory context)

---
*Research completed: 2026-03-25*
*Ready for roadmap: yes*
