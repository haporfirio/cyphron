# Pitfalls Research: Cyphron v2.0 Client-Ready

**Domain:** Security monitoring platform hardening, Supabase migration, Cloudflare zero-trust, professional reports, email notifications
**Researched:** 2026-03-25
**Confidence:** HIGH (code-verified + official documentation + multiple community sources)

> This document supersedes the v1.0 pitfalls research. It focuses specifically on pitfalls when **adding** hardening, Supabase migration, Cloudflare Tunnel/Access, professional PDF reports, client email notifications, and onboarding flow to the existing Cyphron codebase.

---

## Critical Pitfalls

Mistakes that cause data loss, security breaches, extended downtime, or require architectural rewrites.

### Pitfall 1: asyncpg Prepared Statement Errors with Supabase Transaction Pooler

**What goes wrong:**
After migrating to Supabase, the FastAPI async engine throws `DuplicatePreparedStatementError` or `prepared statement "__asyncpg_stmt_1__" already exists` errors. Queries fail intermittently under load. The existing `database.py` uses `create_async_engine` with asyncpg and default connection pooling -- this configuration is fundamentally incompatible with Supabase's Supavisor transaction pooler (port 6543).

**Why it happens:**
asyncpg creates prepared statements by default for performance. Supabase's transaction pooler (PgBouncer/Supavisor) runs in transaction mode, which reassigns connections between transactions. A prepared statement created on connection A is invalid when the pooler assigns connection B for the next query. The current `database.py` uses `pool_size=5, max_overflow=10` with QueuePool -- this creates a local pool ON TOP of Supabase's external pool, causing double-pooling and connection exhaustion.

**How to avoid:**
1. Use `NullPool` to delegate all connection management to Supavisor
2. Disable asyncpg statement caching: `connect_args={"statement_cache_size": 0, "prepared_statement_cache_size": 0}`
3. Connect via Supabase transaction pooler port (6543), not direct port (5432)
4. Add `sslmode=require` and `connect_timeout=10` to the connection string
5. The engine configuration must change from:
   ```python
   # CURRENT (broken with Supabase)
   engine = create_async_engine(settings.DATABASE_URL, pool_size=5, max_overflow=10, pool_pre_ping=True)
   ```
   to:
   ```python
   # CORRECT for Supabase
   from sqlalchemy.pool import NullPool
   engine = create_async_engine(
       settings.DATABASE_URL,  # must use port 6543
       poolclass=NullPool,
       connect_args={"statement_cache_size": 0, "prepared_statement_cache_size": 0},
   )
   ```

**Warning signs:**
- Intermittent `InvalidCachedStatementError` or `DuplicatePreparedStatementError`
- Queries work fine in testing (low concurrency) but fail under real Celery + API load
- Connection count on Supabase dashboard exceeds expected limits
- 4x slower queries if using NullPool without understanding the tradeoff (~800ms vs ~200ms)

**Phase to address:** Phase 2 (Infrastructure) -- Supabase migration

**Confidence:** HIGH -- verified via Supabase official docs, GitHub issue #39227, and multiple community reports

---

### Pitfall 2: Celery Sync Workers + Supabase = Different Connection String, Different Driver, Different Gotchas

**What goes wrong:**
The current `database_sync.py` converts `postgresql+asyncpg://` to `postgresql+psycopg://` via string replacement. After Supabase migration, this breaks because: (a) the connection string format changes (includes project ref, pooler hostname), (b) psycopg (sync driver) needs different SSL and pooling settings than asyncpg, and (c) Celery workers create a new connection per task via `get_sync_db()` context manager, which is fine for local Postgres but will exhaust Supabase connection limits rapidly with 12 scheduled tasks.

**Why it happens:**
The codebase has two completely separate database configurations: `database.py` (async for FastAPI) and `database_sync.py` (sync for Celery). Developers fix the async config for Supabase and forget the sync config, or assume the same connection string works for both drivers. Additionally, Celery tasks like `check_all_endpoints` (every 3 minutes) create a new sync session per invocation, and each session opens a connection to the remote Supabase instance.

**How to avoid:**
1. Maintain TWO separate Supabase connection strings: one for asyncpg (FastAPI), one for psycopg2/psycopg (Celery)
2. For the sync engine, also use `NullPool` -- Celery workers should not maintain their own connection pool to a remote database
3. Add `pool_pre_ping=True` and `connect_args={"connect_timeout": 10, "sslmode": "require"}` to the sync engine
4. Consider adding `pool_recycle=300` (5 min) if keeping QueuePool, to prevent stale connections from Supabase idle timeouts
5. Test Celery tasks specifically with Supabase latency -- a 3-minute uptime check that takes 50ms locally may take 500ms+ with remote DB round-trips
6. Monitor Supabase connection count dashboard during Celery beat execution

**Warning signs:**
- Celery tasks fail with `connection refused` or `timeout` after migration
- `database_sync.py` still references `localhost` or uses the wrong port
- Supabase dashboard shows connection limit warnings (free tier: ~60 direct connections)
- Tasks that ran in 200ms now take 2-5 seconds due to network latency

**Phase to address:** Phase 2 (Infrastructure) -- must be tested simultaneously with async migration

**Confidence:** HIGH -- observed pattern in existing code + documented Supabase connection limits

---

### Pitfall 3: Security Hardening Without Understanding What the Vibecoded App Actually Exposes

**What goes wrong:**
The security audit focuses on adding new security features (rate limiting, headers, etc.) without first cataloging what the existing code already exposes. Specific vulnerabilities found in the current codebase:

1. **Default SECRET_KEY in production:** `config.py` line 7 has `SECRET_KEY: str = "change-me-in-production-use-secrets-token-urlsafe-32"` -- if `.env` is missing or misconfigured, the app runs with a known secret, allowing session token forgery and password reset token crafting
2. **API keys stored in plaintext:** `clients.py` stores `api_key = secrets.token_hex(32)` directly on the Client model with no encryption at rest
3. **Cloudflare tokens stored in plaintext:** `client.cloudflare_token` is set directly from user input with no encryption
4. **No CSRF protection:** Cookie-based auth with `samesite="lax"` but no CSRF token -- state-changing operations (DELETE, POST, PATCH) rely solely on the cookie
5. **Session token never rotated on privilege change:** Password reset does not invalidate existing sessions
6. **No password complexity validation:** `reset_password` accepts any `new_password` string
7. **CORS allows credentials with configurable origin:** If `FRONTEND_URL` is misconfigured, any origin can make authenticated requests
8. **Docker Compose exposes Postgres on port 5432 and Redis on 6379:** Both are publicly accessible with no authentication

**Why it happens:**
Rapid prototyping ("vibecoding") prioritizes functionality over security. In 5 days and 133 commits, security was deferred for later. This is normal for MVPs but becomes critical when handling real client data.

**How to avoid:**
1. Create a security audit checklist BEFORE adding new features:
   - [ ] SECRET_KEY is generated randomly at deploy time and stored in secrets manager
   - [ ] All sensitive fields (api_key, cloudflare_token, smtp_password) encrypted at rest
   - [ ] Password complexity enforcement (min 12 chars, mixed case, special chars)
   - [ ] Session invalidation on password change
   - [ ] Docker Compose does NOT expose DB/Redis ports externally in production
   - [ ] CORS origin is an exact match, not configurable via env in production
2. Audit EVERY endpoint for: authentication required? Input validated? Output sanitized?
3. Run `pip-audit --strict` on all dependencies
4. Generate a new SECRET_KEY: `python -c "import secrets; print(secrets.token_urlsafe(32))"`

**Warning signs:**
- `.env` file missing in production and app starts with default SECRET_KEY
- Supabase dashboard shows plaintext client tokens in the clients table
- Redis accessible without password from outside the Docker network
- No failed login attempt logging

**Phase to address:** Phase 1 (Security Hardening) -- this is the FIRST thing to do, before any other feature work

**Confidence:** HIGH -- verified by direct code inspection of auth.py, config.py, clients.py, docker-compose.yml

---

### Pitfall 4: Cloudflare Tunnel Without Backend JWT Validation = False Sense of Security

**What goes wrong:**
The team sets up Cloudflare Tunnel + Access, sees the login screen on the Cloudflare side, and assumes the backend is now protected. But Cloudflare Access only authenticates at the edge -- the backend must ALSO validate the `Cf-Access-Jwt-Assertion` header to confirm requests actually came through Access. Without this validation, anyone who discovers the origin IP (via Shodan, DNS history, certificate transparency logs) can bypass Cloudflare entirely and hit the backend directly.

**Why it happens:**
Cloudflare Tunnel is designed to make the origin "invisible" by not requiring open ports. This gives a false sense of security -- developers think "no open ports = no direct access possible." But the origin IP can leak through email headers, DNS records, or SSL certificate fingerprints. Additionally, the existing FastAPI auth (`get_current_user` in deps.py) checks the session cookie but has no concept of Cloudflare Access tokens.

**How to avoid:**
1. **Always validate Cf-Access-Jwt-Assertion in the backend** -- add a FastAPI middleware that:
   - Fetches the team's public key from `https://<team-domain>.cloudflareaccess.com/cdn-cgi/access/certs`
   - Validates the JWT signature, expiration, and audience claim
   - Rejects requests without a valid Cloudflare Access JWT (except health checks and log ingest API)
2. **Bind the backend to 127.0.0.1 only** -- do not bind to 0.0.0.0 in production
3. **Configure cloudflared to validate Access JWT** using `access: required` in tunnel config
4. **Never expose the origin IP** -- use Cloudflare DNS proxy for all records
5. The log ingest endpoint (`/api/logs/ingest`) uses API key auth, not cookies -- this endpoint needs special handling in the Cloudflare Access policy (service token or bypass for specific paths)

**Warning signs:**
- Backend accessible directly via IP:port without Cloudflare
- No Cf-Access-Jwt-Assertion validation middleware in FastAPI
- Cloudflare Access policies only cover some paths, not the entire application
- Log ingest endpoint blocked by Access (breaks client log forwarding)

**Phase to address:** Phase 2 (Infrastructure) -- Cloudflare Tunnel setup

**Confidence:** HIGH -- Cloudflare official docs explicitly state: "Unless your application is connected to Access through Cloudflare Tunnel, your application must validate the token to ensure the security of your origin"

---

### Pitfall 5: Supabase Migration Breaks Alembic Migrations and Existing Data

**What goes wrong:**
The migration from local Postgres to Supabase fails in one of several ways: (a) Alembic migration history is lost because Supabase starts with a fresh database, (b) existing data is not migrated or is partially migrated with broken foreign keys, (c) Supabase has its own `auth` schema and system tables that conflict with SQLAlchemy models, (d) the `public` schema in Supabase has Row Level Security (RLS) infrastructure that interferes with direct table access.

**Why it happens:**
Teams treat "migrate to Supabase" as "just change the connection string." In reality, Supabase is a managed Postgres with opinionated defaults: RLS is available but must be understood even if not used, the `auth` schema exists by default, and certain extensions or configurations may differ from local Postgres 16.

**How to avoid:**
1. **Export existing data BEFORE migration:** `pg_dump` the local database, then `psql` restore to Supabase
2. **Mark all existing Alembic migrations as applied:** After importing the schema, run `alembic stamp head` on Supabase to sync migration history
3. **Test schema compatibility:** Run `alembic check` against Supabase to verify all models match
4. **Do NOT enable RLS for v2.0** -- it adds complexity that is unnecessary for a single-operator system. RLS belongs in the future multi-tenant phase
5. **Verify Supabase extensions:** Ensure `uuid-ossp`, `pgcrypto`, etc. are enabled if your models depend on them
6. **Backup strategy:** Supabase has automatic daily backups on paid plans, but test the restore process before relying on it

**Warning signs:**
- `alembic upgrade head` on Supabase creates duplicate tables or fails with "relation already exists"
- Foreign key constraints fail during data import due to ordering
- Queries return empty results after migration (data not transferred)
- Supabase dashboard shows tables in unexpected schemas

**Phase to address:** Phase 2 (Infrastructure) -- requires a migration plan document before execution

**Confidence:** MEDIUM -- Supabase Postgres is standard Postgres, but edge cases with managed features are common

---

## Moderate Pitfalls

### Pitfall 6: WeasyPrint Professional PDF Redesign Hits CSS Rendering Walls

**What goes wrong:**
The PDF redesign aims for "professional" output (matching design agencies) but WeasyPrint's CSS support has specific gaps that cause layout frustration: (a) CSS Grid works but advanced features like `min-content`/`max-content`/`fit-content()` sizing are not supported, (b) page breaks inside complex components (multi-column layouts, nested flexbox) produce unexpected results, (c) web fonts require explicit bundling -- Google Fonts or CDN fonts do not load during PDF generation, (d) interactive CSS features (`:hover`, `:focus`) are silently ignored but waste debugging time.

**Why it happens:**
Designers create mockups in Figma/browser that use modern CSS features extensively. The template developer ports these to HTML/CSS assuming WeasyPrint = browser rendering. It does not. WeasyPrint is based on its own rendering engine, not Chromium.

**How to avoid:**
1. **Use explicit page breaks:** Add `break-after: page` between sections -- this turns a global layout problem into local ones and also dramatically improves performance for large reports
2. **Bundle all fonts:** The current `styles.css` likely references system or web fonts -- bundle Geist or Inter as local WOFF2 files in the templates directory
3. **Stick to Flexbox for layout** -- it has better WeasyPrint support than Grid for complex cases
4. **Test PDF rendering early and often** -- generate a sample PDF after every template change, not at the end
5. **Use SVG for charts** (already done with Matplotlib/chart_service) -- this is correct, do NOT switch to canvas-based charting
6. **Design for A4 print from the start** -- margins, page breaks, and content sizing should be designed for 210mm x 297mm, not screen

**Warning signs:**
- "It looks perfect in the HTML preview but breaks in the PDF"
- Page breaks splitting tables or charts in half
- Missing fonts in the PDF (fallback to Times New Roman)
- PDF generation taking >30 seconds for a single report

**Phase to address:** Phase 3 (Professional Reports)

**Confidence:** HIGH -- verified via WeasyPrint documentation and existing pdf_service.py code review

---

### Pitfall 7: Email Deliverability Failure Undermines Client Communication

**What goes wrong:**
Alert emails and report delivery emails land in spam, get rate-limited, silently bounce, or never arrive. The client never receives the security alert email, creating a dangerous gap in the monitoring service. The current `config.py` has SMTP settings but no validation, no delivery tracking, and no fallback.

**Why it happens:**
Direct SMTP from a VPS IP is almost guaranteed to hit spam filters in 2025/2026. Google and Yahoo now require SPF, DKIM, and DMARC authentication for all senders. A Hetzner VPS IP is likely already flagged by multiple reputation lists. Additionally, sending from `cyphron.com` without proper DNS records means emails fail authentication checks.

**How to avoid:**
1. **Use a transactional email service** -- Resend, Postmark, or Amazon SES. Do NOT use direct SMTP from the VPS
2. **Configure DNS records BEFORE sending any email:**
   - SPF: `v=spf1 include:_spf.provider.com ~all`
   - DKIM: 2048-bit key via the email provider
   - DMARC: Start with `v=DMARC1; p=none; rua=mailto:dmarc@cyphron.com` then tighten to `p=quarantine` after verification
3. **Separate transactional from marketing domains** -- send alerts from `alerts.cyphron.com` to protect the main domain reputation
4. **Implement delivery tracking:** Log whether the email provider accepted the message, and surface delivery failures in the dashboard
5. **Always duplicate email content in the dashboard** -- email is a notification channel, not the source of truth
6. **Rate limit client notification emails** -- do not send 50 alert emails in an hour to the same client contact

**Warning signs:**
- Email provider returning 550/553 errors (rejected by recipient)
- SPF/DKIM/DMARC check failures in email headers
- Client says "I never received the alert/report"
- Gmail marking emails as spam despite valid content

**Phase to address:** Phase 3 (Reports) and Phase 4 (Client operations) -- DNS records should be set up in Phase 2 (Infrastructure)

**Confidence:** HIGH -- Gmail/Yahoo sender requirements are well-documented 2024/2025 policy changes

---

### Pitfall 8: Onboarding Flow Missing Validation Steps = Broken Monitoring for New Clients

**What goes wrong:**
The client onboarding flow creates the client record and starts monitoring, but skips critical validation: (a) endpoints return 403/401 because the client's WAF blocks the monitoring IP, (b) Cloudflare token is invalid or has insufficient permissions, (c) DNS for the client's domain is misconfigured, (d) log forwarding is not set up or the API key is not deployed to the client's server. The operator discovers these issues days later when the dashboard shows all monitors in error state.

**Why it happens:**
The current `create_client` endpoint in `clients.py` immediately dispatches all monitor tasks (`_dispatch_initial_scans`) without verifying that the prerequisites are met. It fires `check_all_endpoints.delay()`, `check_all_certificates.delay()`, etc. blindly. There is no validation step between "client created" and "monitoring started."

**How to avoid:**
1. **Build a multi-step onboarding wizard** with validation at each step:
   - Step 1: Client info (name, contact email, domains) -- validate DNS resolution
   - Step 2: Endpoints -- validate HTTP reachability from the monitoring server
   - Step 3: Cloudflare integration -- validate token + zone ID with API call
   - Step 4: Log forwarding -- generate API key, provide setup instructions, verify first log batch received
   - Step 5: Review + activate monitoring
2. **Do NOT auto-dispatch all monitors on client creation** -- wait for the onboarding wizard to complete
3. **Add a "setup status" field to the Client model** with states: `configuring`, `validating`, `active`, `paused`
4. **Include a 7-day baseline learning period** indicator (already planned from v1.0 pitfalls)
5. **Generate setup documentation for each client** -- a PDF/page with instructions for: adding monitoring IP to WAF allowlist, setting up log forwarding, etc.

**Warning signs:**
- New client dashboard shows all metrics as "N/A" or error state for days
- Uptime monitor immediately flags the client site as "down" (when it is actually blocking the monitor)
- Client receives alert emails before their monitoring is properly configured

**Phase to address:** Phase 4 (Client Operations) -- but the Client model changes (setup status field) should be planned in Phase 1

**Confidence:** HIGH -- verified by code inspection of clients.py `_dispatch_initial_scans` pattern

---

### Pitfall 9: Docker Networking Breaks When Adding cloudflared Container

**What goes wrong:**
Adding the `cloudflared` container to `docker-compose.yml` creates networking issues: (a) cloudflared cannot reach the FastAPI backend because they are on different Docker networks, (b) cloudflared resolves `localhost` to its own container, not the host or the backend container, (c) TLS verification fails between cloudflared and the backend because the backend uses HTTP internally, (d) the existing port mappings (5432, 6379) in docker-compose.yml expose services that should be internal-only in production.

**Why it happens:**
The current `docker-compose.yml` is designed for development: Postgres on 5432, Redis on 6379, both mapped to the host. In production with Cloudflare Tunnel, the backend should ONLY be accessible through cloudflared, not directly. Developers add cloudflared to the compose file without restructuring the network topology.

**How to avoid:**
1. **Create a production docker-compose.prod.yml** separate from the dev compose file
2. **Remove external port mappings** for Postgres and Redis in production -- they should only be accessible within the Docker network
3. **Use Docker service names for cloudflared routing:** `service: http://backend:8000` (where `backend` is the FastAPI container name), NOT `http://localhost:8000`
4. **Set `noTLSVerify: true`** in cloudflared config since internal communication is HTTP
5. **Keep Redis accessible to Celery workers** within the Docker network -- do NOT route Redis through Cloudflare Tunnel
6. **Verify DNS resolution** between containers before deploying: `docker exec cloudflared nslookup backend`

**Warning signs:**
- cloudflared logs showing "502 Bad Gateway" errors
- Backend container unreachable from cloudflared container
- Redis/Postgres still accessible from the internet on the VPS
- Celery workers unable to connect to Redis after network restructuring

**Phase to address:** Phase 2 (Infrastructure) -- Cloudflare Tunnel setup

**Confidence:** HIGH -- 502 errors with Docker + Cloudflare Tunnel are the #1 reported issue in community forums

---

### Pitfall 10: Password Reset Flow Allows Session Hijacking After Reset

**What goes wrong:**
The current `reset_password` implementation in `auth_service.py` changes the password but does NOT invalidate existing sessions. If an attacker has stolen a session token, the legitimate user can reset their password and still be compromised -- the attacker's stolen session remains valid for up to 7 days (`SESSION_EXPIRE_DAYS = 7`).

**Why it happens:**
The vibecoded auth flow treats password reset and session management as separate concerns. The `reset_password` method only calls `update_password` -- it does not call `delete_all_sessions_for_user`. Similarly, there is no session revocation on password change from the settings page (if one existed).

**How to avoid:**
1. After password reset: invalidate ALL sessions for that user (`DELETE FROM sessions WHERE user_id = ?`)
2. After password change: invalidate all sessions EXCEPT the current one
3. Add a `revoked_at` or `is_valid` check to `validate_session` that checks against a user-level `sessions_invalidated_at` timestamp
4. Implement a "logout all devices" feature accessible from settings
5. Log all authentication events (login, logout, password reset, session creation) to an audit table

**Warning signs:**
- No `delete_all_sessions` method in `SessionRepo`
- Password reset tests only verify the password changed, not that old sessions were invalidated
- No audit log for authentication events

**Phase to address:** Phase 1 (Security Hardening)

**Confidence:** HIGH -- verified by code inspection of auth_service.py lines 78-89

---

## Technical Debt Patterns

Shortcuts that seem reasonable but create long-term problems.

| Shortcut | Immediate Benefit | Long-term Cost | When Acceptable |
|----------|-------------------|----------------|-----------------|
| Using `str.replace("+asyncpg", "+psycopg")` for sync DB URL | Quick way to derive sync URL | Breaks when Supabase URL format differs from local Postgres format | Never in production -- use separate config vars |
| Storing api_key/cloudflare_token as plaintext | Faster CRUD development | Single DB breach exposes all client credentials | Never for a security product |
| Default SECRET_KEY in config.py | App starts without .env file | Allows token forgery if .env is missing in prod | Development only, must fail-fast in production |
| Single docker-compose.yml for dev and prod | Simpler setup | Port exposures, wrong volumes, no cloudflared | MVP only -- split before first client |
| Auto-dispatching all scans on client creation | Immediate data for new client | Monitors fail on unconfigured clients, wasted API calls | Only after onboarding validation is in place |
| `get_sync_db()` creating new session per call | Simple Celery task pattern | Connection exhaustion with remote DB | Acceptable locally, must use pooling for remote |

## Integration Gotchas

Common mistakes when connecting to external services in this specific stack.

| Integration | Common Mistake | Correct Approach |
|-------------|----------------|------------------|
| Supabase + asyncpg | Using default QueuePool with transaction pooler | Use NullPool + `statement_cache_size=0` + port 6543 |
| Supabase + psycopg (Celery) | Reusing the async connection string with driver substitution | Maintain separate connection string with SSL and timeout settings |
| Cloudflare Tunnel + Docker | Using `localhost` in cloudflared config to reach backend | Use Docker service name (e.g., `http://backend:8000`) |
| Cloudflare Access + FastAPI | Trusting Cloudflare edge auth without backend validation | Validate `Cf-Access-Jwt-Assertion` header in FastAPI middleware |
| Cloudflare Access + Log Ingest API | Access blocks the log ingest endpoint (uses API key, not cookies) | Create a Service Token policy or bypass rule for `/api/logs/ingest` |
| WeasyPrint + Web Fonts | Referencing Google Fonts CDN in CSS | Bundle fonts as local WOFF2 files in the templates directory |
| Transactional Email + Hetzner VPS | Sending via direct SMTP from VPS IP | Use Resend/Postmark/SES with proper SPF/DKIM/DMARC |
| Alembic + Supabase | Running `alembic upgrade head` on fresh Supabase DB | Import schema via pg_dump/pg_restore, then `alembic stamp head` |

## Performance Traps

Patterns that work at small scale but fail as the system grows.

| Trap | Symptoms | Prevention | When It Breaks |
|------|----------|------------|----------------|
| NullPool + remote DB for every request | 800ms avg query latency (vs 200ms with local pool) | Use session pooler (port 5432) for FastAPI if latency matters, or accept tradeoff | Noticeable immediately with Supabase |
| Celery sync tasks creating new DB connection each run | Connection exhaustion, Supabase limit hit | Use connection recycling, `pool_recycle=300`, monitor connection count | At 5+ clients with 12 scheduled tasks |
| WeasyPrint global pagination for large reports | PDF generation >30s, memory spike | Use `break-after: page` between sections for local pagination | Reports with >15 pages |
| Loading all clients with all relations in every Celery task | Slow task execution, ORM N+1 queries | Use `joinedload` for needed relations only, filter inactive clients | At 10+ clients |
| Uptime checks every 3 minutes for all clients | Each check opens HTTP + DB connections | Stagger checks across the interval, not all at timestamp :00 | At 20+ endpoints across clients |

## Security Mistakes

Security issues specific to this domain and codebase.

| Mistake | Risk | Prevention |
|---------|------|------------|
| Default SECRET_KEY `"change-me-in-production..."` | Session forgery, password reset token crafting | Fail-fast on startup if SECRET_KEY matches the default |
| Plaintext api_key and cloudflare_token in DB | DB breach exposes all client infrastructure access | Encrypt with `cryptography.fernet`, store key in env var |
| No session invalidation on password reset | Stolen sessions survive password reset | Delete all user sessions after password change |
| Docker Compose exposes Postgres 5432 and Redis 6379 | Anyone on the network can access DB and cache | Remove port mappings in production compose file |
| No CSRF protection on state-changing endpoints | Cross-site request forgery via cookie auth | Add CSRF tokens or use SameSite=Strict + custom header check |
| Log ingest API key compared via `==` (timing attack) | API key brute-force via timing analysis | Use `hmac.compare_digest()` for constant-time comparison |
| No rate limiting on log ingest beyond 100/min | Resource exhaustion via bulk log submission | Add per-client rate limits and payload size limits |
| Password reset token uses app SECRET_KEY | Key compromise affects both sessions AND password resets | Use a separate signing key for password reset tokens |
| No audit logging for sensitive operations | Cannot trace who did what, LGPD compliance gap | Log all auth events, client CRUD, report access, data exports |

## UX Pitfalls

Common user experience mistakes in onboarding and operational flows.

| Pitfall | User Impact | Better Approach |
|---------|-------------|-----------------|
| Onboarding dumps all config at once | Operator overwhelmed, skips validation steps | Multi-step wizard with validation at each step |
| No feedback during onboarding validation | Operator unsure if endpoint check passed | Show real-time validation results (green check / red X) per item |
| Alert email with technical data only | Client cannot understand the alert or its severity | Include plain-language summary, severity badge, and recommended action in client-facing emails |
| Report sent without preview | Operator sends report with formatting issues to client | Require preview confirmation before email send |
| Generic "monitoring started" message after onboarding | No guidance on what happens next | Show a "what to expect" summary: "First results in ~5 minutes, baseline complete in 7 days" |
| No learning mode indicator in dashboard | Operator sees anomaly alerts during baseline period | Show "Learning mode" badge for clients in baseline period, suppress anomaly alerts |

## "Looks Done But Isn't" Checklist

Things that appear complete but are missing critical pieces.

- [ ] **Supabase migration:** Connection string changed and FastAPI works -- but Celery workers still using old config or wrong pooling settings
- [ ] **Cloudflare Tunnel working:** Site accessible through tunnel -- but backend does not validate Cf-Access-Jwt-Assertion, origin IP still reachable
- [ ] **Security headers added:** CSP/HSTS/X-Frame-Options in responses -- but Docker still exposes raw DB/Redis ports, SECRET_KEY still default
- [ ] **PDF redesign complete:** Template looks great in HTML preview -- but fonts missing in actual PDF, page breaks splitting tables
- [ ] **Email sending works:** Emails delivered to operator's inbox -- but SPF/DKIM not configured, emails go to client's spam folder
- [ ] **Onboarding wizard built:** Client can be created via form -- but no pre-flight validation (endpoint reachable? WAF blocking? Cloudflare token valid?)
- [ ] **Rate limiting in place:** slowapi configured on auth endpoints -- but log ingest has no per-client limits, no rate limiting on bulk operations
- [ ] **Audit logging added:** Auth events logged -- but no logging for data access, report downloads, client data exports (LGPD requirement)
- [ ] **Session security fixed:** Sessions have expiry -- but password reset does not invalidate sessions, no "logout all devices" capability
- [ ] **Client email notifications work:** Alert emails sent -- but no delivery tracking, no unsubscribe mechanism, no email preferences per client

## Recovery Strategies

When pitfalls occur despite prevention, how to recover.

| Pitfall | Recovery Cost | Recovery Steps |
|---------|---------------|----------------|
| Supabase prepared statement errors | LOW | Change engine config to NullPool + disable caching, redeploy. No data loss. |
| Celery connection exhaustion on Supabase | LOW | Restart workers, adjust pool settings, add connection limits. No data loss. |
| SECRET_KEY was default in production | HIGH | Generate new key, invalidate ALL sessions (force re-login), rotate password reset tokens, audit for unauthorized access. |
| Plaintext credentials exposed via DB breach | CRITICAL | Rotate ALL client API keys and Cloudflare tokens, notify affected clients, encrypt fields, conduct forensic analysis. |
| Cloudflare Access bypassed via origin IP | HIGH | Bind backend to 127.0.0.1, add JWT validation middleware, scan for origin IP exposure in DNS/certificate records. |
| Alembic migrations broken on Supabase | MEDIUM | Drop and recreate from pg_dump of working local DB, `alembic stamp head`, verify data integrity. |
| Email deliverability failed (spam) | MEDIUM | Switch to transactional email service, configure SPF/DKIM/DMARC, warm up sending domain over 2-4 weeks. |
| Client monitoring broken after onboarding | LOW | Pause monitoring, run validation checks, fix configuration, re-enable. Communicate delay to client. |
| PDF rendering broken in production | LOW | Test with exact production Docker image, bundle fonts, fix CSS. WeasyPrint output is deterministic per environment. |
| Docker network misconfiguration with cloudflared | LOW | Check docker network connectivity, use service names not IPs, add `noTLSVerify`. No data loss. |

## Pitfall-to-Phase Mapping

How roadmap phases should address these pitfalls.

| Pitfall | Prevention Phase | Verification |
|---------|------------------|--------------|
| Default SECRET_KEY | Phase 1 (Hardening) | App fails to start if SECRET_KEY equals default string |
| Plaintext credentials in DB | Phase 1 (Hardening) | Query DB and verify fields are encrypted blobs, not readable strings |
| Session hijacking after password reset | Phase 1 (Hardening) | Reset password, verify old session returns 401 |
| No CSRF protection | Phase 1 (Hardening) | Attempt cross-origin POST with valid cookie -- should be rejected |
| No audit logging | Phase 1 (Hardening) | Perform sensitive operations, verify audit table has entries |
| Supabase async connection config | Phase 2 (Infrastructure) | Load test: 50 concurrent requests, no prepared statement errors |
| Supabase sync (Celery) connection config | Phase 2 (Infrastructure) | Run all 12 Celery beat tasks, verify no connection errors in Supabase dashboard |
| Alembic migration to Supabase | Phase 2 (Infrastructure) | `alembic check` returns no differences; row counts match local DB |
| Cloudflare Tunnel Docker networking | Phase 2 (Infrastructure) | Site accessible via tunnel URL; direct IP returns connection refused |
| Cloudflare Access JWT validation | Phase 2 (Infrastructure) | Request without Cf-Access-Jwt-Assertion header returns 403 |
| Docker production port exposure | Phase 2 (Infrastructure) | `nmap` VPS shows only ports 80/443 (or no ports if tunnel-only) |
| WeasyPrint font and layout issues | Phase 3 (Reports) | Generate PDF on production Docker image, verify fonts and page breaks |
| Email SPF/DKIM/DMARC setup | Phase 3 (Reports) | Send test email, check headers show `spf=pass`, `dkim=pass`, `dmarc=pass` |
| Email delivery tracking | Phase 3 (Reports) | Send email, verify delivery status logged in database |
| Onboarding validation steps | Phase 4 (Operations) | Create client via wizard, verify each step validates before proceeding |
| Client alert email quality | Phase 4 (Operations) | Send test alert email, verify plain-language summary and recommended action visible |
| Log ingest API key timing attack | Phase 1 (Hardening) | Verify `hmac.compare_digest` used in `verify_api_key` |

## Sources

- [Supabase SQLAlchemy Troubleshooting Guide](https://supabase.com/docs/guides/troubleshooting/using-sqlalchemy-with-supabase-FUqebT) (official docs)
- [Supabase Connection Management](https://supabase.com/docs/guides/database/connection-management) (official docs)
- [asyncpg + Supabase Pooler Issue #39227](https://github.com/supabase/supabase/issues/39227) (community report, verified)
- [Supabase Pooling and asyncpg Don't Mix](https://medium.com/@patrickduch93/supabase-pooling-and-asyncpg-dont-mix-here-s-the-real-fix-44f700b05249) (community analysis)
- [FastAPI + Supabase Connection Scaling Guide](https://dev.to/papansarkar101/supabase-connection-scaling-the-essential-guide-for-fastapi-developers-348o) (community guide)
- [Solving SQLAlchemy Connection Issues in Celery Workers](https://ryan-zheng.medium.com/solving-sqlalchemy-connection-issues-in-celery-workers-9d7cbf299221) (community analysis)
- [Cloudflare Access JWT Validation](https://developers.cloudflare.com/cloudflare-one/access-controls/applications/http-apps/authorization-cookie/validating-json/) (official docs)
- [Cloudflare Bypass via Exposed Origin IP](https://medium.com/@terp0x0/cloudflare-bypass-via-exposed-origin-ip-the-power-of-shodan-recon-fb7a8cef8ce6) (security research, Nov 2025)
- [Cloudflare Tunnel Docker 502 Errors](https://community.cloudflare.com/t/can-t-access-docker-container-via-cloudflare-tunnel-502-error/638663) (community report)
- [WeasyPrint Documentation](https://doc.courtbouillon.org/weasyprint/stable/) (official docs)
- [WeasyPrint PDF Performance Guide](https://cliffordgama.com/tech/speed-up-weasyprint-pdf-generation/) (community guide)
- [Transactional Email Best Practices 2026](https://mailtrap.io/blog/transactional-emails-best-practices/) (industry guide)
- [Email Authentication Requirements 2025](https://www.mailgun.com/state-of-email-deliverability/chapter/email-authentication-requirements/) (Mailgun analysis)
- [CVE-2025-68481: FastAPI Users OAuth Vulnerability](https://github.com/advisories/GHSA-5j53-63w8-8625) (relevant FastAPI security advisory)
- Direct code inspection of: `auth.py`, `config.py`, `clients.py`, `deps.py`, `database.py`, `database_sync.py`, `celery_app.py`, `auth_service.py`, `security.py`, `log_ingest.py`, `pdf_service.py`, `main.py`, `docker-compose.yml`

---
*Pitfalls research for: Cyphron v2.0 Client-Ready*
*Researched: 2026-03-25*
*Supersedes: v1.0 pitfalls research (2026-03-19)*
