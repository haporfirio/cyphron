# Stack Research: v2.0 Cyphron Client-Ready

**Domain:** Security monitoring platform -- stack additions for client-ready hardening, Supabase migration, Cloudflare Tunnel/Access, professional PDF reports, and email notifications
**Researched:** 2026-03-25
**Confidence:** HIGH (verified against official docs, PyPI, and Supabase documentation)

**Scope:** This document covers ONLY new libraries/changes needed for v2.0. The existing stack (FastAPI, SQLAlchemy, Celery, React 19, Vite 8, shadcn/ui, WeasyPrint, OpenRouter) is validated and unchanged.

---

## Already In Place (DO NOT ADD)

These libraries are already in `requirements.txt` and actively used -- no changes needed:

| Library | Current Version | Used For | Status |
|---------|----------------|----------|--------|
| `slowapi` | >=0.1.9 | Rate limiting (limiter.py) | Working, applied to app.state |
| `fastapi-mail` | >=1.4.2 | Email sending (utils/email.py) | Working, sends password reset |
| `python-jose[cryptography]` | >=3.4.0 | JWT for password reset | Working, but REPLACE (see below) |
| `weasyprint` | >=68.0 | PDF generation | Working |
| `matplotlib` | >=3.10.0 | Chart SVGs | Working |
| `jinja2` | (transitive) | HTML templates for PDF | Working via pdf_service.py |
| `httpx` | >=0.28.1 | Async HTTP client | Working |

---

## New Dependencies to Add

### 1. Supabase Migration (Database Layer Changes)

No new library installs needed. The existing `asyncpg` + `psycopg` + `SQLAlchemy` stack works with Supabase. The change is **configuration-only**.

| Change | What | Why |
|--------|------|-----|
| `database.py` engine config | Add `NullPool` + disable statement cache | Supavisor transaction mode (port 6543) breaks asyncpg prepared statements |
| `database_sync.py` engine config | Add `NullPool` + disable statement cache | Same issue for Celery sync connections via psycopg |
| `config.py` env vars | Add `SUPABASE_DB_URL` / separate transaction vs session URLs | Different ports for API (6543) vs migrations (5432) |
| `alembic/env.py` | Use session-mode URL (port 5432) | Alembic needs stateful connection; transaction mode breaks DDL |

**Critical Configuration Pattern for Supabase + asyncpg:**

```python
# database.py -- API connections via Transaction Mode (port 6543)
from sqlalchemy.pool import NullPool

engine = create_async_engine(
    settings.DATABASE_URL,  # postgresql+asyncpg://...supabase.co:6543/postgres
    poolclass=NullPool,  # Let Supavisor manage pooling
    connect_args={
        "statement_cache_size": 0,
        "prepared_statement_cache_size": 0,
        "ssl": "require",  # Supabase requires SSL
    },
)
```

```python
# alembic/env.py -- Migrations via Session Mode (port 5432)
# Use MIGRATION_DATABASE_URL env var pointing to port 5432
connectable = create_async_engine(
    settings.MIGRATION_DATABASE_URL,  # postgresql+asyncpg://...supabase.co:5432/postgres
    poolclass=NullPool,
    connect_args={
        "ssl": "require",
    },
)
```

**Supabase Connection Ports:**

| Port | Mode | Use Case | Prepared Statements |
|------|------|----------|-------------------|
| 5432 | Session (Supavisor) | Alembic migrations, admin scripts | Supported |
| 6543 | Transaction (Supavisor) | API traffic, Celery workers | NOT supported -- must disable cache |

**IPv4 Consideration:** Supabase direct connections default to IPv6. If Hetzner VPS doesn't have IPv6, use Supavisor ports (5432/6543) which support both IPv4 and IPv6. Hetzner VPS does support IPv6 by default, so this should not be an issue.

**Confidence:** HIGH -- verified via Supabase official docs, multiple GitHub issues (#39227, #35684, #36618), and SQLAlchemy issue #6467.

---

### 2. Security Hardening

#### 2a. Replace python-jose with PyJWT

| Library | Version | Purpose | Why |
|---------|---------|---------|-----|
| `PyJWT[crypto]` | >=2.12.1 | JWT encoding/decoding | python-jose is abandoned (last release 2021, last commit ~2023). PyJWT is actively maintained (latest 2.12.1, March 2026). Drop-in replacement for HS256 usage in auth_service.py. Also required for Cloudflare Access JWT validation (RS256). |

**Migration:** `from jose import jwt` becomes `import jwt` (PyJWT). The `jwt.encode()` and `jwt.decode()` APIs are nearly identical for HS256. For Cloudflare Access RS256 validation, PyJWT's `jwt.decode(token, key, algorithms=["RS256"], audience=...)` works directly.

**Remove:** `python-jose[cryptography]` from requirements.txt after migration.

**Confidence:** HIGH -- PyJWT 2.12.1 verified on PyPI, Cloudflare's official FastAPI tutorial uses PyJWT.

#### 2b. Security Headers Middleware

| Library | Version | Purpose | Why |
|---------|---------|---------|-----|
| `Secweb` | >=1.30.10 | Security headers (CSP, HSTS, X-Frame, etc.) | 16 security headers in one call. Zero external dependencies. ASGI middleware (no ContextVar issues). Works with FastAPI out of the box. One line: `SecWeb(app=app)`. |

**Integration:**

```python
# main.py
from Secweb import SecWeb

app = FastAPI(title="Cyphron API")
SecWeb(app=app, Option={
    "hsts": {"max-age": 31536000, "includeSubDomains": True},
    "csp": {
        "default-src": ["'self'"],
        "script-src": ["'self'"],
        "style-src": ["'self'", "'unsafe-inline'"],  # WeasyPrint needs this
        "img-src": ["'self'", "data:"],
    },
    "referrer": ["strict-origin-when-cross-origin"],
})
```

**Headers covered:** CSP, HSTS, X-Content-Type-Options, X-Frame-Options, X-XSS-Protection, Referrer-Policy, Cross-Origin-Embedder-Policy, Cross-Origin-Opener-Policy, Cross-Origin-Resource-Policy, X-DNS-Prefetch-Control, X-Download-Options, X-Permitted-Cross-Domain-Policies, Origin-Agent-Cluster, Clear-Site-Data, Cache-Control.

**Alternative considered:** `secure.py` -- simpler API but less middleware, fewer headers. Secweb is more comprehensive and purpose-built for FastAPI/Starlette.

**Confidence:** HIGH -- Secweb 1.30.10 verified on PyPI (Jan 2026), follows MDN/OWASP recommendations.

#### 2c. Structured Audit Logging

| Library | Version | Purpose | Why |
|---------|---------|---------|-----|
| `structlog` | >=25.5.0 | Structured JSON logging | Bound loggers carry context (user_id, client_id, action) across calls. Processor pipeline transforms log entries. JSON output for machine parsing. Console renderer for dev. Production-standard in Python ecosystem. |

**Integration approach:** Replace `logging.getLogger(__name__)` calls with structlog bound loggers. Use a middleware to bind request context (user_id, IP, request_id) automatically.

```python
# Audit logging pattern
import structlog
logger = structlog.get_logger()

# In endpoint or service
logger.info("client.created", client_id=client.id, user_id=user.id, action="create")
logger.warning("auth.failed_login", email=email, ip=request.client.host)
logger.info("report.exported", report_id=report.id, format="pdf", client_id=client.id)
```

**Why NOT just stdlib logging:** stdlib `logging` outputs unstructured text. For audit trails you need queryable fields (who, what, when, from where). structlog's JSON output integrates with any log aggregator (Loki, Elasticsearch, Datadog).

**Why NOT `fastapi-structlog` or `structlog-config`:** These are convenience wrappers. Use structlog directly -- it's simpler, more flexible, and you avoid wrapper-specific bugs. Configure once in `main.py`.

**Confidence:** HIGH -- structlog 25.5.0 verified via docs site, widely adopted, maintained by Hynek Schlawack.

#### 2d. Rate Limiting (Already Present -- Enhance)

`slowapi` is already installed and configured. For v2.0, the work is applying `@limiter.limit()` decorators to all sensitive endpoints (auth, log_ingest, report export). No new library needed.

---

### 3. Cloudflare Tunnel + Access

#### 3a. Cloudflare Tunnel (Docker Compose)

No Python library needed. Add a `cloudflared` service to `docker-compose.yml`:

```yaml
cloudflared:
  image: cloudflare/cloudflared:latest
  command: tunnel run
  environment:
    TUNNEL_TOKEN: ${CLOUDFLARE_TUNNEL_TOKEN}
  depends_on:
    - backend
  restart: unless-stopped
  healthcheck:
    test: ["CMD", "cloudflared", "tunnel", "ready"]
    interval: 30s
    timeout: 10s
    retries: 3
```

**How it works:** cloudflared makes an outbound connection to Cloudflare's edge. Cloudflare routes `cyphron.yourdomain.com` traffic through the tunnel to the backend container. No ports exposed, no SSL to manage, no reverse proxy needed.

**Tunnel configuration:** Done via Cloudflare Zero Trust dashboard (not config files). The `TUNNEL_TOKEN` is generated when creating the tunnel in the dashboard.

**Confidence:** HIGH -- cloudflared Docker image is official from Cloudflare, well-documented.

#### 3b. Cloudflare Access JWT Validation

| Library | Version | Purpose | Why |
|---------|---------|---------|-----|
| `PyJWT[crypto]` | >=2.12.1 | Validate CF Access JWT (RS256) | Same library as 2a above. Cloudflare's official FastAPI tutorial uses PyJWT for Access token validation. Fetches JWKS from `https://<team>.cloudflareaccess.com/cdn-cgi/access/certs`. |

**No additional library needed** -- PyJWT (already added in 2a) handles RS256 validation with JWKS. The `httpx` client (already installed) fetches the public keys.

**Implementation pattern (from Cloudflare official docs):**

```python
import jwt
import httpx

CF_TEAM_DOMAIN = "https://cyphron.cloudflareaccess.com"
CF_CERTS_URL = f"{CF_TEAM_DOMAIN}/cdn-cgi/access/certs"
CF_POLICY_AUD = "your-application-audience-tag"

async def get_cf_public_keys():
    async with httpx.AsyncClient() as client:
        resp = await client.get(CF_CERTS_URL)
        jwks = resp.json()
    return {
        key["kid"]: jwt.algorithms.RSAAlgorithm.from_jwk(key)
        for key in jwks["keys"]
    }

async def verify_cf_token(token: str):
    keys = await get_cf_public_keys()  # Cache this!
    header = jwt.get_unverified_header(token)
    key = keys[header["kid"]]
    return jwt.decode(token, key, algorithms=["RS256"], audience=CF_POLICY_AUD)
```

**Alternative considered:** `fastapi-cloudflare-access-jwt` (v0.1.1) -- tiny package that wraps exactly this pattern. Requires Python >=3.12. However, it's a micro-package (0.1.1, single maintainer, Dec 2024 release). Better to implement the ~20 lines yourself using PyJWT + httpx, both of which are already dependencies.

**Important:** Cache the JWKS keys with a TTL (e.g., 1 hour). Cloudflare rotates signing keys every 6 weeks. Match `kid` from JWT header to the correct key -- never fetch a single "current" key.

**Confidence:** HIGH -- Cloudflare official tutorial at `developers.cloudflare.com/cloudflare-one/tutorials/fastapi/`.

---

### 4. Email Notifications (Transactional Emails)

`fastapi-mail` is already installed and working for password reset emails. For v2.0, extend its usage to:

1. **Alert notifications to clients** -- New email templates with alert details and recommendations
2. **Report delivery** -- Attach PDF to email, send to client
3. **Onboarding welcome email** -- Initial client setup confirmation

**No new library needed.** `fastapi-mail` supports:
- HTML templates via Jinja2 (already using inline HTML)
- File attachments (for PDF reports)
- Multiple recipients
- Async sending

**Enhancement:** Move from inline HTML strings to Jinja2 template files for email bodies. Create `backend/app/templates/email/` directory with reusable email templates (base layout, alert notification, report delivery, welcome).

**SMTP Provider recommendation for production:**

| Provider | Free Tier | Why |
|----------|-----------|-----|
| **Resend** | 100 emails/day (3,000/month) | Modern API, great deliverability, simple SMTP relay. Best for 1-5 clients generating ~50-100 emails/month. |
| Amazon SES | 62,000/month (if from EC2) | Cheapest at scale, but complex setup (domain verification, DKIM, bounce handling). Overkill for 1-5 clients. |
| Brevo (ex-Sendinblue) | 300 emails/day | Good free tier, includes SMTP relay. Backup option. |

**Recommendation:** Use Resend. Set `SMTP_HOST=smtp.resend.com`, `SMTP_PORT=465` (SSL), `SMTP_USER=resend`, `SMTP_PASSWORD=re_xxxx` in env vars. Already compatible with `fastapi-mail` SMTP config.

**Confidence:** HIGH -- fastapi-mail already proven in codebase, Resend SMTP docs verified.

---

### 5. PDF Report Improvements

**No new libraries needed.** The existing WeasyPrint + Jinja2 + Matplotlib stack is sufficient for professional PDF reports.

**What changes:**
- **New Jinja2 templates** -- Redesign `backend/app/templates/report/base.html` and `styles.css` with Cyphron branding (Orbit Navy #0A1024 + Electric Blue #0066FF)
- **CSS print optimization** -- Use `@page` rules, `break-after: page`, explicit page breaks for predictable layout
- **LGPD compliance section** -- New template section mapping monitored items to LGPD articles (Art. 46, 50)
- **Cover page** -- Professional cover with client logo, period, Cyphron branding
- **Table of contents** -- CSS `target-counter()` for automatic page numbers

**Performance tip:** WeasyPrint is CPU-bound. The codebase already calls it via `asyncio.to_thread()` (noted in pdf_service.py comments). For professional PDFs with charts, ensure Matplotlib SVGs are inlined (already done via chart_service.py).

**Optional enhancement (LOW priority):**

| Library | Version | Purpose | When |
|---------|---------|---------|------|
| `cairosvg` | >=2.7.0 | SVG to PNG conversion | Only if WeasyPrint has issues rendering complex SVGs. Unlikely needed since current SVG approach works. |

**Confidence:** HIGH -- WeasyPrint CSS capabilities verified, current implementation is solid foundation.

---

## Complete New Dependencies Summary

### requirements.txt additions

```
# v2.0 additions
PyJWT[crypto]>=2.12.1
Secweb>=1.30.10
structlog>=25.5.0
```

### requirements.txt removals

```
# Remove (replaced by PyJWT)
python-jose[cryptography]>=3.4.0
```

### docker-compose.yml additions

```yaml
# Add cloudflared service
cloudflared:
  image: cloudflare/cloudflared:latest
  command: tunnel run
  environment:
    TUNNEL_TOKEN: ${CLOUDFLARE_TUNNEL_TOKEN}
  depends_on:
    - backend
  restart: unless-stopped
```

### config.py new env vars

```python
# Supabase
MIGRATION_DATABASE_URL: str = ""  # Session mode (port 5432) for Alembic

# Cloudflare Access
CF_TEAM_DOMAIN: str = ""  # e.g., https://cyphron.cloudflareaccess.com
CF_POLICY_AUD: str = ""   # Application audience tag

# Email (already exist, just document for production)
# SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, SMTP_FROM
```

---

## Alternatives Considered

| Category | Recommended | Alternative | Why Not |
|----------|-------------|-------------|---------|
| JWT library | PyJWT | python-jose | python-jose abandoned since 2021; PyJWT actively maintained |
| JWT library | PyJWT | Authlib | Heavier, JOSE/OAuth2 features we don't need |
| Security headers | Secweb | secure.py | Fewer headers, less FastAPI-specific |
| Security headers | Secweb | Custom middleware | Reinventing the wheel; Secweb covers 16 headers |
| Structured logging | structlog | loguru | loguru is simpler but lacks processor pipeline for audit context |
| Structured logging | structlog | python-json-logger | Less flexible, no bound loggers |
| CF Access validation | PyJWT (DIY) | fastapi-cloudflare-access-jwt | Micro-package (v0.1.1), single maintainer; 20 lines of code not worth a dependency |
| Email provider | Resend SMTP | Amazon SES | Complex setup for 1-5 clients |
| Email library | fastapi-mail (existing) | aiosmtplib direct | fastapi-mail wraps aiosmtplib with Jinja2 integration |
| PDF | WeasyPrint (existing) | Puppeteer/Playwright | Requires Node.js; heavier runtime |
| Connection pooler | Supavisor (managed) | PgBouncer self-hosted | Supabase includes Supavisor; no need to manage PgBouncer |

---

## What NOT to Add

| Avoid | Why | Already Covered By |
|-------|-----|-------------------|
| `supabase-py` (Supabase Python SDK) | We use SQLAlchemy, not Supabase client. The SDK is for Supabase's REST API (PostgREST), which we don't need. | SQLAlchemy + asyncpg |
| `pgbouncer` container | Supabase already provides Supavisor as managed connection pooler | Supavisor (ports 5432/6543) |
| `python-jose` | Abandoned, security risk | PyJWT |
| `starlette-csrf` | Cyphron uses cookie-based sessions with SameSite; CSRF protection is via SameSite + CORS | CORS middleware + SameSite cookies |
| `celery-redbeat` | Alternative Redis-backed scheduler | Celery Beat (already works) |
| `flower` | Nice-to-have but not in v2.0 scope | Manual Celery log inspection |
| `sentry-sdk` | Good for production but not v2.0 scope | structlog for now; add Sentry in v2.1 |
| `nginx` / reverse proxy | Cloudflare Tunnel eliminates the need | cloudflared container |
| Additional charting libraries | Matplotlib SVGs already work for PDF charts | matplotlib + chart_service.py |

---

## Version Compatibility Matrix

| Package A | Compatible With | Notes |
|-----------|-----------------|-------|
| PyJWT[crypto]>=2.12.1 | Python >=3.9 | Uses `cryptography` backend for RS256 |
| Secweb>=1.30.10 | FastAPI (any), Starlette (any) | ASGI middleware, no version lock |
| structlog>=25.5.0 | Python >=3.8, stdlib logging | Wraps stdlib; no conflicts |
| asyncpg>=0.30.0 | Supavisor transaction mode | Requires `statement_cache_size=0` |
| psycopg>=3.3.3 | Supavisor session/transaction mode | Sync driver for Celery; works with both |
| cloudflared (Docker) | Docker Compose v2+ | Standalone container, no Python dep |
| Alembic>=1.15.2 | Supabase session mode (port 5432) | Must use session-mode URL for DDL |

---

## Migration Checklist (Supabase)

1. Create Supabase project (free tier: 500MB, 2 projects)
2. Note connection strings: Transaction (6543) and Session (5432)
3. Update `DATABASE_URL` to Supabase transaction-mode string
4. Add `MIGRATION_DATABASE_URL` with session-mode string
5. Update `database.py`: add `NullPool`, disable statement cache, add SSL
6. Update `database_sync.py`: same changes for psycopg sync engine
7. Update `alembic/env.py`: use `MIGRATION_DATABASE_URL`
8. Run `alembic upgrade head` against Supabase (session mode)
9. Verify Celery workers connect successfully (transaction mode)
10. Remove `postgres` service from docker-compose.yml

---

## Sources

- [Supabase Connection Docs](https://supabase.com/docs/guides/database/connecting-to-postgres) -- Connection modes, ports, SSL requirements (HIGH confidence)
- [Supabase Connection Management](https://supabase.com/docs/guides/database/connection-management) -- Supavisor transaction vs session mode (HIGH confidence)
- [Supavisor + asyncpg Issue #287](https://github.com/supabase/supavisor/issues/287) -- Prepared statement incompatibility (HIGH confidence)
- [Supabase Issue #39227](https://github.com/supabase/supabase/issues/39227) -- asyncpg burst request failures with poolers (HIGH confidence)
- [SQLAlchemy Issue #6467](https://github.com/sqlalchemy/sqlalchemy/issues/6467) -- statement_cache_size configuration for pgbouncer (HIGH confidence)
- [Supabase Session Mode Deprecation](https://github.com/orgs/supabase/discussions/32755) -- Port 6543 is transaction-only since Feb 2025 (HIGH confidence)
- [Cloudflare Tunnel Docker](https://hub.docker.com/r/cloudflare/cloudflared) -- Official Docker image (HIGH confidence)
- [Cloudflare Access + FastAPI Tutorial](https://developers.cloudflare.com/cloudflare-one/tutorials/fastapi/) -- Official JWT validation guide (HIGH confidence)
- [Cloudflare JWT Validation Docs](https://developers.cloudflare.com/cloudflare-one/access-controls/applications/http-apps/authorization-cookie/validating-json/) -- JWKS endpoint, key rotation (HIGH confidence)
- [PyJWT 2.12.1 on PyPI](https://pypi.org/project/PyJWT/) -- Latest version, Python >=3.9 (HIGH confidence)
- [Secweb 1.30.10 on PyPI](https://pypi.org/project/Secweb/) -- Latest version, 16 security headers (HIGH confidence)
- [structlog 25.5.0 Docs](https://www.structlog.org/en/stable/getting-started.html) -- Latest version (HIGH confidence)
- [FastAPI Discussion #11345](https://github.com/fastapi/fastapi/discussions/11345) -- python-jose abandonment discussion (HIGH confidence)
- [Supabase FastAPI Connection Guide](https://medium.com/@papansarkar101/supabase-connection-scaling-the-essential-guide-for-fastapi-developers-2dc5c428b638) -- NullPool pattern (MEDIUM confidence)

---
*Stack research for: Cyphron v2.0 Client-Ready*
*Researched: 2026-03-25*
