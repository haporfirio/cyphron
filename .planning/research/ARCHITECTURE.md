# Architecture Research: v2.0 Integration Points

**Domain:** Security Monitoring Platform -- v2.0 Feature Integration
**Researched:** 2026-03-25
**Confidence:** HIGH (existing codebase analyzed, Supabase/Cloudflare docs verified via web search)

## System Overview: v2.0 Target Architecture

```
                              INTERNET
                                 |
                    ┌────────────▼────────────┐
                    │   CLOUDFLARE NETWORK     │
                    │  ┌───────────────────┐   │
                    │  │ Cloudflare Access  │   │  <-- Zero-trust gate
                    │  │ (JWT validation)   │   │      (operator email allow-list)
                    │  └────────┬──────────┘   │
                    │  ┌────────▼──────────┐   │
                    │  │ Cloudflare Tunnel  │   │  <-- Encrypted QUIC tunnel
                    │  │ (edge → origin)    │   │      (no inbound ports open)
                    │  └────────┬──────────┘   │
                    └───────────┼──────────────┘
                                │ encrypted
┌───────────────────────────────▼─────────────────────────────────┐
│                     HETZNER VPS (Docker Compose)                 │
│                                                                  │
│  ┌──────────────┐     ┌──────────────────────────────────────┐  │
│  │ cloudflared  │────▶│          FastAPI (Uvicorn)            │  │
│  │ (container)  │     │  ┌────────────────────────────────┐  │  │
│  └──────────────┘     │  │     Middleware Stack            │  │  │
│                       │  │  1. SecurityHeadersMiddleware   │  │  │
│                       │  │  2. CORSMiddleware              │  │  │
│                       │  │  3. AuditLogMiddleware          │  │  │
│                       │  │  4. CloudflareAccessMiddleware  │  │  │
│                       │  │  5. RateLimiter (slowapi)       │  │  │
│                       │  └────────────────────────────────┘  │  │
│                       │  ┌───────┐ ┌───────┐ ┌───────────┐  │  │
│                       │  │ Auth  │ │Clients│ │ Alerts    │  │  │
│                       │  │Router │ │Router │ │ Router    │  │  │
│                       │  └───────┘ └───────┘ └───────────┘  │  │
│                       │  ┌───────┐ ┌───────┐ ┌───────────┐  │  │
│                       │  │Dashb. │ │Reports│ │ Settings  │  │  │
│                       │  │Router │ │Router │ │ Router    │  │  │
│                       │  └───────┘ └───────┘ └───────────┘  │  │
│                       │  ┌───────┐ ┌───────┐ ┌───────────┐  │  │
│                       │  │Scores │ │LogIng.│ │ Monitors  │  │  │
│                       │  │Router │ │Router │ │ Router    │  │  │
│                       │  └───────┘ └───────┘ └───────────┘  │  │
│                       └──────────────┬───────────────────────┘  │
│                                      │                          │
│              ┌───────────────────────┼───────────────────┐      │
│              ▼                       ▼                   ▼      │
│  ┌───────────────┐    ┌──────────────────┐  ┌────────────────┐ │
│  │     Redis     │    │ Celery Worker    │  │  Celery Beat   │ │
│  │  (broker +    │    │ (monitors +      │  │  (scheduler)   │ │
│  │   cache +     │    │  email tasks)    │  │                │ │
│  │  rate limits) │    │                  │  │                │ │
│  └───────────────┘    └──────────────────┘  └────────────────┘ │
│                                                                  │
└────────────────────────────┬─────────────────────────────────────┘
                             │ outbound only (port 5432 direct)
                             ▼
                 ┌───────────────────────┐
                 │    SUPABASE CLOUD     │
                 │  ┌─────────────────┐  │
                 │  │  PostgreSQL 15  │  │  <-- Managed DB
                 │  │  (direct conn)  │  │      (backups, monitoring)
                 │  └─────────────────┘  │
                 └───────────────────────┘
```

### Component Responsibilities

| Component | Responsibility | New in v2.0? |
|-----------|----------------|--------------|
| **cloudflared** | Establishes encrypted tunnel from Cloudflare edge to local Uvicorn | NEW container |
| **Cloudflare Access** | Zero-trust auth gate, issues JWT for verified operators | NEW (Cloudflare dashboard config) |
| **SecurityHeadersMiddleware** | CSP, HSTS, X-Frame-Options, X-Content-Type-Options | NEW middleware |
| **AuditLogMiddleware** | Logs all mutating requests (POST/PUT/DELETE) with user, IP, action | NEW middleware |
| **CloudflareAccessMiddleware** | Validates CF-Access-JWT-Assertion header on all requests | NEW middleware |
| **FastAPI + Uvicorn** | API server, same as v1.0 but with hardened middleware stack | MODIFIED |
| **Redis** | Celery broker + dedup cache + rate limit storage (slowapi) | MODIFIED (adds rate limit backend) |
| **Celery Worker** | Monitor tasks + NEW email sending tasks | MODIFIED (adds email tasks) |
| **Celery Beat** | Scheduler, adds scheduled report email delivery | MODIFIED (adds email schedule) |
| **Supabase PostgreSQL** | Replaces local Docker Postgres with managed cloud DB | REPLACES local Postgres |
| **Email Service** | New service layer for client notifications and report delivery | NEW service |

---

## 1. Supabase Migration

### Connection Architecture

**Recommendation: Use direct connection (port 5432), not Supavisor pooler.**

Rationale: The VPS is a long-lived server with persistent connections. Direct connections have lower latency (no pooler hop) and full asyncpg compatibility (prepared statements work). With 1-5 clients and a single operator, connection count will never exceed Supabase's direct connection limit (60 on Free, 200 on Pro).

### Connection String Changes

**Current** (local Docker Postgres):
```
DATABASE_URL=postgresql+asyncpg://cyphron:cyphron_dev@postgres:5432/cyphron
```

**v2.0** (Supabase direct):
```
DATABASE_URL=postgresql+asyncpg://postgres.[project-ref]:[password]@aws-0-[region].pooler.supabase.com:5432/postgres
```

Note: Even though the hostname says "pooler", port 5432 routes to Session Mode which behaves as a direct connection. For true direct connection (bypassing Supavisor entirely), use:
```
DATABASE_URL=postgresql+asyncpg://postgres:[password]@db.[project-ref].supabase.co:5432/postgres
```

**IPv4 requirement:** Hetzner VPS likely needs IPv4. Supabase charges ~$4/month for dedicated IPv4 add-on. The session pooler endpoint resolves to IPv4 by default, so using the pooler endpoint on port 5432 (session mode) avoids needing the add-on.

### database.py Changes

```python
# CURRENT - works as-is with Supabase direct connection
engine = create_async_engine(
    settings.DATABASE_URL,
    pool_size=5,        # Application-side pool (keep for direct conn)
    max_overflow=10,
    pool_pre_ping=True, # Important: detects stale connections over WAN
)
```

No code changes needed for `database.py` when using direct connection. The existing `pool_pre_ping=True` is actually more important with Supabase (WAN connections can drop). Consider adding `pool_recycle=300` (5 min) to prevent stale connections over the internet.

If using Supavisor transaction mode (port 6543) instead -- NOT recommended but documented:
```python
from sqlalchemy.pool import NullPool

engine = create_async_engine(
    settings.DATABASE_URL,  # port 6543 URL
    poolclass=NullPool,     # Let Supavisor handle pooling
    connect_args={
        "statement_cache_size": 0,
        "prepared_statement_cache_size": 0,
    },
)
```

### database_sync.py Changes (Celery)

The sync engine for Celery tasks needs the same URL transformation. Current code:
```python
SYNC_DATABASE_URL = settings.DATABASE_URL.replace("+asyncpg", "+psycopg")
```

This works with Supabase -- the `+psycopg` driver (psycopg3) supports direct connections without issues. No code change needed beyond updating the `DATABASE_URL` env var.

**Add `pool_recycle` for WAN stability:**
```python
sync_engine = create_engine(
    SYNC_DATABASE_URL,
    pool_size=5,
    max_overflow=10,
    pool_pre_ping=True,
    pool_recycle=300,  # NEW: recycle connections every 5 min
)
```

### Alembic Migrations

The existing `alembic/env.py` already uses `NullPool` for migrations (good). Migrations will work against Supabase by simply changing the `DATABASE_URL` env var.

**Migration workflow:**
1. Develop locally with Docker Postgres (keep `docker-compose.yml` Postgres for dev)
2. Run `alembic upgrade head` against Supabase URL for deployment
3. Alembic tracks migration state in `alembic_version` table in Supabase

**Important:** Do NOT use Supabase's built-in migration system (SQL files via CLI). Alembic already owns the schema. Mixing two migration systems creates conflicts. Stick with Alembic only.

### What Changes in docker-compose.yml

```yaml
# REMOVE for production (keep for local dev):
# postgres:
#   image: postgres:16
#   ...

# KEEP:
redis:
  image: redis:7-alpine
  # No longer needs external port mapping in production
  expose:
    - "6379"
  restart: unless-stopped
```

### Data Migration Strategy

1. Create Supabase project (same region as Hetzner -- eu-central-1 Frankfurt)
2. Run `alembic upgrade head` against Supabase to create schema
3. Use `pg_dump` from local Postgres + `psql` to Supabase for data (if any test data worth keeping)
4. Update `.env` with new `DATABASE_URL`
5. Verify all 12 Celery tasks connect and execute

---

## 2. Cloudflare Tunnel Integration

### Docker Compose Addition

```yaml
services:
  cloudflared:
    image: cloudflare/cloudflared:latest
    command: tunnel --no-autoupdate run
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

  backend:
    build: ./backend
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000
    environment:
      DATABASE_URL: ${DATABASE_URL}
      REDIS_URL: redis://redis:6379/0
      # ... other env vars
    expose:
      - "8000"  # Internal only, no ports: mapping
    depends_on:
      - redis
    restart: unless-stopped
```

### Traffic Flow

```
Internet → Cloudflare Edge → Access JWT check → Tunnel (QUIC) →
  cloudflared container → http://backend:8000 → Uvicorn/FastAPI
```

**Key points:**
- `cloudflared` routes to `http://backend:8000` via Docker internal network
- No `ports:` mapping needed on any service -- nothing is exposed to the internet
- The tunnel config (created in Cloudflare Dashboard) maps `cyphron.yourdomain.com` to `http://backend:8000`
- SSL termination happens at Cloudflare edge, traffic inside Docker is plain HTTP (acceptable since it never leaves the host)

### Tunnel Configuration (Cloudflare Dashboard)

Two ingress rules needed:
1. `cyphron.yourdomain.com` → `http://backend:8000` (API + frontend)
2. `cyphron.yourdomain.com/api/logs/*` → `http://backend:8000` (log ingest, may have separate Access policy)

### Frontend Serving

For production, build the React app and serve it from FastAPI (or add an nginx container). Simplest approach:

```yaml
  frontend:
    build: ./frontend
    # nginx serving built React SPA
    expose:
      - "80"
```

Then cloudflared routes `cyphron.yourdomain.com` to `http://frontend:80` and `cyphron.yourdomain.com/api/*` to `http://backend:8000`. Alternatively, serve the static build from FastAPI using `StaticFiles` mount.

---

## 3. Cloudflare Access JWT Validation

### How It Layers with Existing Auth

The system has TWO authentication layers:

```
Layer 1: Cloudflare Access (network level)
  - Validates operator email via identity provider (e.g., email OTP, Google)
  - Injects CF-Access-JWT-Assertion header
  - Blocks ALL unauthenticated requests before they reach the server
  - Exception: /api/logs/ingest (API key auth, may bypass Access or use Service Token)

Layer 2: Existing Cookie Auth (application level)
  - session_token cookie, validated against Session table
  - Stays as-is -- provides application-level identity
  - Double-layer is intentional: Access = who can reach the server, Cookie = who is logged in
```

### Middleware Implementation

```python
# backend/app/middleware/cloudflare_access.py

import httpx
import jwt
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
from app.config import settings

class CloudflareAccessMiddleware(BaseHTTPMiddleware):
    """Validates Cloudflare Access JWT on every request.

    Skips validation for:
    - /api/logs/ingest (uses API key auth + CF Service Token)
    - Health check endpoint (/)
    """

    SKIP_PATHS = {"/", "/api/logs/ingest"}

    def __init__(self, app):
        super().__init__(app)
        self._keys = None

    async def dispatch(self, request: Request, call_next):
        if request.url.path in self.SKIP_PATHS:
            return await call_next(request)

        if not settings.CF_ACCESS_TEAM_DOMAIN:
            # Access not configured (dev mode)
            return await call_next(request)

        token = request.headers.get("CF-Access-JWT-Assertion")
        if not token:
            return JSONResponse(status_code=403, content={"detail": "Access denied"})

        if not await self._validate_token(token):
            return JSONResponse(status_code=403, content={"detail": "Invalid access token"})

        return await call_next(request)

    async def _validate_token(self, token: str) -> bool:
        keys = await self._get_public_keys()
        for key in keys:
            try:
                jwt.decode(
                    token,
                    key=key,
                    audience=settings.CF_ACCESS_AUD,
                    algorithms=["RS256"],
                )
                return True
            except jwt.InvalidTokenError:
                continue
        return False

    async def _get_public_keys(self):
        if self._keys is None:
            certs_url = f"https://{settings.CF_ACCESS_TEAM_DOMAIN}/cdn-cgi/access/certs"
            async with httpx.AsyncClient() as client:
                resp = await client.get(certs_url)
                self._keys = resp.json().get("public_certs", [])
                # Convert to RSA keys for PyJWT...
        return self._keys
```

### Config Additions

```python
# config.py - new settings
CF_ACCESS_TEAM_DOMAIN: str = ""   # e.g., "myteam.cloudflareaccess.com"
CF_ACCESS_AUD: str = ""           # Application Audience (AUD) Tag
```

### Log Ingest Special Case

The `/api/logs/ingest` endpoint uses API key auth (X-Api-Key header), not cookie auth. Client servers send logs here programmatically. Two options:

1. **Cloudflare Service Token:** Create a Service Token in Access, client uses CF-Access-Client-Id + CF-Access-Client-Secret headers. Access validates at the edge.
2. **Bypass Access for this path:** Create a separate Access policy that allows the log ingest path without user auth, relying solely on the existing API key validation.

**Recommendation:** Use Service Token approach. It adds an Access-level gate while keeping the existing API key validation as a second factor.

---

## 4. Hardening Middleware Stack

### Middleware Ordering (Critical)

FastAPI middleware executes in LIFO order (last added = first to execute on request). The correct order in `main.py`:

```python
# main.py - middleware registration order
# (Listed top-to-bottom = execution order on REQUEST)

# 5. Rate limiter (innermost - applied per-route via decorator)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# 4. CORS (needs to run before auth for preflight)
app.add_middleware(CORSMiddleware, ...)

# 3. Cloudflare Access validation (rejects unauthorized)
app.add_middleware(CloudflareAccessMiddleware)

# 2. Audit logging (logs all requests with auth context)
app.add_middleware(AuditLogMiddleware)

# 1. Security headers (outermost - applied to ALL responses)
app.add_middleware(SecurityHeadersMiddleware)
```

**Execution on request:** SecurityHeaders -> AuditLog -> CF Access -> CORS -> Route Handler
**Execution on response:** Route Handler -> CORS -> CF Access -> AuditLog -> SecurityHeaders

### Security Headers Middleware

```python
# backend/app/middleware/security_headers.py

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    # Pre-computed constant headers (zero per-request overhead)
    HEADERS = {
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "X-XSS-Protection": "0",  # Disabled per modern best practice
        "Referrer-Policy": "strict-origin-when-cross-origin",
        "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
        "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
        "Content-Security-Policy": (
            "default-src 'self'; "
            "script-src 'self'; "
            "style-src 'self' 'unsafe-inline'; "  # shadcn needs inline styles
            "img-src 'self' data:; "
            "font-src 'self'; "
            "connect-src 'self'; "
            "frame-ancestors 'none'"
        ),
    }

    async def dispatch(self, request, call_next):
        response = await call_next(request)
        for key, value in self.HEADERS.items():
            response.headers[key] = value
        return response
```

### Audit Log Middleware

```python
# backend/app/middleware/audit_log.py

class AuditLogMiddleware(BaseHTTPMiddleware):
    """Logs all mutating requests for security audit trail.

    Stored in a new audit_log table, NOT in application logs.
    """
    MUTATING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}

    async def dispatch(self, request, call_next):
        response = await call_next(request)

        if request.method in self.MUTATING_METHODS:
            await self._log_action(request, response)

        return response

    async def _log_action(self, request, response):
        # Extract user from cookie (if authenticated)
        # Store: timestamp, user_id, method, path, status_code, ip_address
        ...
```

**New model required:** `AuditLog` table with columns: id, timestamp, user_id (nullable), method, path, status_code, ip_address, user_agent, request_body_hash (for non-GET).

### Rate Limiting Enhancement

Current: `limiter = Limiter(key_func=get_remote_address)` -- in-memory storage.

**v2.0:** Use Redis backend for persistence across restarts and distributed safety:

```python
# backend/app/limiter.py
from slowapi import Limiter
from slowapi.util import get_remote_address
from app.config import settings

limiter = Limiter(
    key_func=get_remote_address,
    storage_uri=settings.REDIS_URL,  # NEW: Redis-backed
    default_limits=["200/minute"],    # NEW: global default
)
```

**Per-endpoint limits to add:**
| Endpoint | Limit | Rationale |
|----------|-------|-----------|
| POST /api/auth/login | 5/minute | Brute force prevention |
| POST /api/auth/forgot-password | 3/minute | Abuse prevention |
| POST /api/logs/ingest | 100/minute | Already exists, keep |
| GET /api/dashboard/* | 60/minute | Prevent scraping |
| POST /api/reports/*/pdf | 10/minute | CPU-intensive |

### IP Address Behind Cloudflare Tunnel

**Critical:** When behind Cloudflare Tunnel, `request.client.host` will be the cloudflared container IP, NOT the real client IP. The real IP is in the `CF-Connecting-IP` header.

```python
# Updated key function for slowapi
def get_real_ip(request: Request) -> str:
    """Extract real client IP from Cloudflare headers, fall back to remote address."""
    return (
        request.headers.get("CF-Connecting-IP")
        or request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
        or request.client.host
    )

limiter = Limiter(key_func=get_real_ip, storage_uri=settings.REDIS_URL)
```

---

## 5. Email Service Architecture

### New Components

```
backend/app/
├── services/
│   └── email_service.py      # NEW - email composition + sending
├── templates/
│   ├── report/                # EXISTING - PDF templates
│   └── email/                 # NEW - email HTML templates
│       ├── base.html          # Base email layout (Cyphron branding)
│       ├── alert_notification.html
│       ├── report_delivery.html
│       └── welcome.html       # Onboarding welcome
├── monitors/
│   └── email_tasks.py         # NEW - Celery tasks for email
└── config.py                  # MODIFIED - add SMTP settings (already has stubs)
```

### Email Service Layer

```python
# backend/app/services/email_service.py

class EmailService:
    """Composes and sends emails using Jinja2 templates.

    NOT called directly from API routes. Instead:
    - Celery tasks call this for async sending
    - API routes dispatch Celery tasks
    """

    def __init__(self):
        self.env = Environment(loader=FileSystemLoader(_EMAIL_TEMPLATE_DIR))
        self.mail_config = _get_mail_config()

    async def send_alert_notification(
        self, client_email: str, alert: Alert, client_name: str
    ) -> bool:
        """Send alert notification to client with clear, non-technical language."""
        ...

    async def send_report(
        self, client_email: str, report: Report, pdf_bytes: bytes
    ) -> bool:
        """Send monthly report PDF as attachment."""
        ...

    async def send_welcome(
        self, client_email: str, client_name: str, setup_info: dict
    ) -> bool:
        """Send onboarding welcome with setup instructions."""
        ...
```

### Celery Integration

```python
# backend/app/monitors/email_tasks.py

@celery_app.task(name="app.monitors.email_tasks.send_alert_email")
def send_alert_email(alert_id: int, client_id: int):
    """Send alert notification email. Called by alert_service after alert creation."""
    with get_sync_db() as db:
        # Fetch alert + client
        # Use EmailService to compose and send
        ...

@celery_app.task(name="app.monitors.email_tasks.send_report_email")
def send_report_email(report_id: int, client_id: int):
    """Send report PDF via email. Can be triggered manually or by schedule."""
    ...
```

**Integration point with existing alert flow:**
In `services/monitor_service.py`, after `create_or_escalate_alert()`, dispatch email task:
```python
# In create_or_escalate_alert, after Telegram notification:
if client.email and client.email_notifications_enabled:
    from app.monitors.email_tasks import send_alert_email
    send_alert_email.delay(alert.id, client.id)
```

### Client Model Addition

The `Client` model needs new fields for email notifications:
```python
# New fields on Client model
client_email: str | None       # Contact email for notifications
email_alerts_enabled: bool     # Toggle for alert emails
email_report_enabled: bool     # Toggle for report delivery
```

### SMTP Configuration

The config.py already has SMTP stubs (`SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`). The `utils/email.py` already has `_get_mail_config()` using `fastapi-mail`. Reuse this foundation.

---

## 6. Deploy Architecture

### Production docker-compose.yml

```yaml
services:
  cloudflared:
    image: cloudflare/cloudflared:latest
    command: tunnel --no-autoupdate run
    environment:
      TUNNEL_TOKEN: ${CLOUDFLARE_TUNNEL_TOKEN}
    depends_on:
      backend:
        condition: service_healthy
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "cloudflared", "tunnel", "ready"]
      interval: 30s
      timeout: 10s
      retries: 3

  backend:
    build: ./backend
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2
    environment:
      DATABASE_URL: ${DATABASE_URL}          # Supabase direct conn
      REDIS_URL: redis://redis:6379/0
      SECRET_KEY: ${SECRET_KEY}
      CF_ACCESS_TEAM_DOMAIN: ${CF_ACCESS_TEAM_DOMAIN}
      CF_ACCESS_AUD: ${CF_ACCESS_AUD}
      SMTP_HOST: ${SMTP_HOST}
      SMTP_PORT: ${SMTP_PORT}
      SMTP_USER: ${SMTP_USER}
      SMTP_PASSWORD: ${SMTP_PASSWORD}
      SMTP_FROM: ${SMTP_FROM}
      OPENROUTER_API_KEY: ${OPENROUTER_API_KEY}
      NVD_API_KEY: ${NVD_API_KEY}
      GEOIP_DB_PATH: ${GEOIP_DB_PATH}
      FRONTEND_URL: https://cyphron.yourdomain.com
    expose:
      - "8000"
    depends_on:
      - redis
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/"]
      interval: 30s
      timeout: 5s
      retries: 3

  redis:
    image: redis:7-alpine
    expose:
      - "6379"
    volumes:
      - redis-data:/data
    restart: unless-stopped
    command: redis-server --appendonly yes  # Persistence for rate limits

  celery-worker:
    build: ./backend
    command: celery -A app.celery_app worker --loglevel=info --concurrency=4
    environment:
      DATABASE_URL: ${DATABASE_URL}
      REDIS_URL: redis://redis:6379/0
      # ... same env vars as backend
    depends_on:
      - redis
    restart: unless-stopped

  celery-beat:
    build: ./backend
    command: celery -A app.celery_app beat --loglevel=info
    environment:
      DATABASE_URL: ${DATABASE_URL}
      REDIS_URL: redis://redis:6379/0
    depends_on:
      - redis
    restart: unless-stopped

volumes:
  redis-data:
```

**Key differences from v1.0:**
- No `postgres` service (replaced by Supabase)
- Added `cloudflared` service
- No `ports:` on any service (nothing exposed)
- Redis has persistence (`appendonly yes`) for rate limit state
- Backend has healthcheck for cloudflared dependency
- 2 Uvicorn workers (Hetzner VPS has at least 2 cores)

### Network Topology

```
┌──────────────────────────────────────────────────────┐
│  Hetzner VPS (2 vCPU, 4GB RAM, Helsinki/Falkenstein) │
│  Firewall: ALL inbound BLOCKED                        │
│  Only outbound allowed (for tunnel + Supabase)        │
│                                                        │
│  Docker internal network (bridge):                     │
│    cloudflared ──→ backend:8000                        │
│    backend     ──→ redis:6379                          │
│    celery-*    ──→ redis:6379                          │
│                                                        │
│  Outbound connections:                                 │
│    cloudflared ──→ Cloudflare Edge (QUIC)              │
│    backend     ──→ Supabase (port 5432, TLS)           │
│    celery-*    ──→ Supabase (port 5432, TLS)           │
│    celery-*    ──→ External APIs (NVD, Cloudflare, etc)│
│    backend     ──→ SMTP server (port 587, TLS)         │
└──────────────────────────────────────────────────────┘
```

---

## 7. New Project Structure (Changes Only)

```
backend/app/
├── middleware/              # NEW directory
│   ├── __init__.py
│   ├── security_headers.py # CSP, HSTS, X-Frame-Options
│   ├── audit_log.py        # Audit trail for mutating requests
│   └── cloudflare_access.py# CF Access JWT validation
├── services/
│   ├── email_service.py    # NEW - email composition
│   └── ...                 # existing services unchanged
├── monitors/
│   ├── email_tasks.py      # NEW - Celery email tasks
│   └── ...                 # existing monitors unchanged
├── templates/
│   ├── report/             # EXISTING - PDF templates
│   └── email/              # NEW - email HTML templates
├── models/
│   ├── audit_log.py        # NEW - audit trail model
│   └── ...                 # Client model modified (email fields)
├── config.py               # MODIFIED - CF Access settings, pool_recycle
├── database.py             # MODIFIED - pool_recycle for WAN
├── database_sync.py        # MODIFIED - pool_recycle for WAN
├── limiter.py              # MODIFIED - Redis backend, real IP function
└── main.py                 # MODIFIED - middleware stack ordering
```

---

## Architectural Patterns

### Pattern 1: Defense in Depth (Layered Auth)

**What:** Multiple independent authentication layers, each sufficient to block unauthorized access.
**When to use:** When protecting sensitive data (client security information).
**Trade-offs:** Slightly more complex setup, but any single layer failure still leaves protection.

```
Cloudflare Access (Layer 1) → blocks at the edge
  ↓ only verified operators pass
CF Access JWT Middleware (Layer 2) → validates JWT server-side
  ↓ prevents tunnel bypass
Cookie Session Auth (Layer 3) → application identity
  ↓ provides user context for audit logging
```

### Pattern 2: Async Email via Task Queue

**What:** Never send emails in the request/response cycle. Always dispatch to Celery.
**When to use:** All email sending.
**Trade-offs:** Slight delay (seconds) but API responses stay fast and email failures do not break the main flow.

```
API Route → create alert → dispatch send_alert_email.delay(alert_id)
                              ↓ (Celery picks up)
                        EmailService.send_alert_notification()
                              ↓ (SMTP)
                        Client receives email
```

### Pattern 3: Environment-Driven Architecture Switching

**What:** Same codebase, different infrastructure behavior based on env vars.
**When to use:** Supporting both local dev (Docker Postgres, no Cloudflare) and production (Supabase, Cloudflare Tunnel).

```python
# CloudflareAccessMiddleware skips validation when CF_ACCESS_TEAM_DOMAIN is empty
# database.py uses whatever DATABASE_URL is set (local or Supabase)
# email_service skips sending when SMTP_HOST is empty (existing pattern)
```

---

## Data Flow Changes

### Alert Notification Flow (v2.0)

```
Celery Monitor Task
    ↓ detects anomaly
MonitorService.create_or_escalate_alert()
    ↓ creates/updates Alert record
    ├──→ TelegramService.send_alert_to_operators()  [existing]
    └──→ send_alert_email.delay(alert_id)            [NEW]
              ↓ (Celery worker picks up)
         EmailService.send_alert_notification()
              ↓
         Client receives email with:
         - Clear non-technical description
         - Recommended action
         - Link to dashboard (if client portal exists, future)
```

### Report Delivery Flow (v2.0)

```
Operator creates report (existing flow)
    ↓ clicks "Send to Client"
API: POST /api/reports/{id}/send
    ↓ dispatches Celery task
send_report_email.delay(report_id)
    ↓ (Celery worker)
    ├──→ PdfService.generate_pdf()   [existing]
    └──→ EmailService.send_report()   [NEW, attaches PDF]
              ↓
         Client receives PDF report via email
```

### Request Flow (v2.0 hardened)

```
Client Browser
    ↓ HTTPS
Cloudflare Edge (DDoS, WAF, caching)
    ↓ Access JWT check
Cloudflare Tunnel (QUIC encrypted)
    ↓
cloudflared container
    ↓ HTTP (internal Docker network)
FastAPI Middleware Stack:
    1. SecurityHeadersMiddleware → adds security headers to response
    2. AuditLogMiddleware → logs mutating requests
    3. CloudflareAccessMiddleware → validates CF-Access-JWT-Assertion
    4. CORSMiddleware → handles preflight
    5. Route handler → cookie auth via get_current_user dependency
    ↓
Response with security headers
```

---

## Anti-Patterns

### Anti-Pattern 1: Mixing Migration Systems

**What people do:** Use Supabase CLI migrations alongside Alembic.
**Why it is wrong:** Two systems tracking schema state independently. They will conflict, leading to failed migrations or missing changes.
**Do this instead:** Use Alembic exclusively. Supabase is just a PostgreSQL host. Ignore Supabase's migration features.

### Anti-Pattern 2: Sending Emails Synchronously in API Handlers

**What people do:** Call SMTP directly in the request handler and wait for delivery.
**Why it is wrong:** SMTP connections can take 2-10 seconds. API response blocks. If SMTP server is down, the request fails even though the business action (creating an alert) succeeded.
**Do this instead:** Always use `task.delay()` to dispatch email to Celery. The API route returns immediately.

### Anti-Pattern 3: Trusting request.client.host Behind Proxy

**What people do:** Use `get_remote_address` for rate limiting behind Cloudflare Tunnel.
**Why it is wrong:** The IP will always be the cloudflared container's Docker IP (e.g., 172.18.0.x). Rate limiting becomes per-container, not per-client. One abusive user is indistinguishable from legitimate traffic.
**Do this instead:** Read `CF-Connecting-IP` header. Cloudflare guarantees this is the real client IP.

### Anti-Pattern 4: Using Supavisor Transaction Mode with asyncpg

**What people do:** Connect asyncpg to Supabase port 6543 (transaction pooler) without disabling prepared statement cache.
**Why it is wrong:** asyncpg uses prepared statements by default. Transaction mode shares connections between requests, so prepared statements created by one request may not exist when another request tries to use them. Results in "prepared statement does not exist" errors under load.
**Do this instead:** Use direct connection (port 5432) for long-lived VPS servers. If pooler is needed, use session mode.

---

## Scaling Considerations

| Scale | Architecture Adjustments |
|-------|--------------------------|
| 1-5 clients (current) | Single VPS, direct Supabase connection, 1 Celery worker with 4 concurrency |
| 5-15 clients | Same architecture, increase Celery concurrency to 8, add `pool_recycle` monitoring, consider Supabase Pro plan |
| 15-50 clients | Add second Celery worker container, consider switching to Supavisor session mode for connection management, add Redis Sentinel or use managed Redis |
| 50+ clients | SaaS pivot (v3.0). Multi-tenant with RLS. Multiple VPS or Kubernetes. This is out of scope for current milestone. |

### First Bottleneck: Celery Worker Throughput

With 12 scheduled tasks and 1-5 clients, the single worker with 4 concurrency is sufficient. At ~10 clients, uptime checks (every 3 min x 10 clients x N endpoints) may queue up. Solution: increase concurrency or add a second worker container.

### Second Bottleneck: Database Connections

At ~15 clients, connection count grows: 2 Uvicorn workers (5 pool each = 10) + Celery (5 pool = 5) + Beat (1) = ~16 connections. Supabase Free allows 60, Pro allows 200. Not a concern until much later.

---

## Integration Points

### External Services

| Service | Integration Pattern | v2.0 Changes |
|---------|---------------------|--------------|
| Supabase | SQLAlchemy async engine, direct conn port 5432 | NEW: replaces local Postgres |
| Cloudflare Tunnel | Docker container, routes to backend:8000 | NEW: replaces direct port exposure |
| Cloudflare Access | JWT validation middleware | NEW: network-level auth |
| SMTP Provider | fastapi-mail via Celery tasks | NEW: client notifications |
| Cloudflare API | Existing httpx calls from monitors | No change |
| NVD API | Existing httpx calls from CVE scanner | No change |
| OpenRouter | Existing OpenAI SDK calls from AI summary | No change |
| Telegram | Existing httpx calls from telegram_service | No change |

### Internal Boundaries (New)

| Boundary | Communication | Notes |
|----------|---------------|-------|
| cloudflared to backend | HTTP via Docker network | cloudflared proxies all traffic |
| AuditLogMiddleware to DB | Async write via repository | New AuditLog model |
| AlertService to EmailTasks | Celery task dispatch (.delay) | Loose coupling, fire-and-forget |
| ReportRouter to EmailTasks | Celery task dispatch (.delay) | Triggered by operator action |

---

## Build Order (Dependency-Driven)

Based on component dependencies, the recommended implementation order:

```
Phase 1: Hardening (no external dependencies, hardens existing code)
  ├── SecurityHeadersMiddleware
  ├── AuditLogMiddleware + AuditLog model + migration
  ├── Rate limiter Redis backend + real IP extraction
  ├── JWT/session review (expiration, revocation)
  ├── Input validation audit across all endpoints
  └── Secret management (.env audit)

Phase 2: Infrastructure (Supabase + Cloudflare)
  ├── Supabase project creation + migration
  ├── database.py + database_sync.py WAN adjustments
  ├── Test all 12 Celery tasks against Supabase
  ├── Cloudflare Tunnel setup + cloudflared container
  ├── CloudflareAccessMiddleware
  ├── Production docker-compose.yml
  └── Deploy to Hetzner VPS

Phase 3: Professional Reports (builds on deployed infra)
  ├── PDF template redesign
  ├── LGPD compliance section
  ├── Email service + templates
  └── Report email delivery (Celery task)

Phase 4: Client Operations (builds on email service)
  ├── Client model email fields + migration
  ├── Alert email notifications (Celery task)
  ├── Onboarding flow (checklist + welcome email)
  └── E2E test with real client data
```

**Rationale:** Hardening must come first because deploying insecure code to production is worse than not deploying. Supabase + Cloudflare come second because they establish the production platform. Reports and email build on the deployed infrastructure. Client operations come last because they integrate all previous phases.

---

## Sources

- [Supabase: Connect to your database](https://supabase.com/docs/guides/database/connecting-to-postgres) -- connection modes, ports, pooler config
- [Supabase: Using SQLAlchemy with Supabase](https://supabase.com/docs/guides/troubleshooting/using-sqlalchemy-with-supabase-FUqebT) -- NullPool, prepared statement cache
- [Supabase: Supavisor FAQ](https://supabase.com/docs/guides/troubleshooting/supavisor-faq-YyP5tI) -- when to use pooler vs direct
- [Supabase: IPv4 Address](https://supabase.com/docs/guides/platform/ipv4-address) -- IPv4 add-on for VPS
- [Cloudflare: Validate Access token with FastAPI](https://developers.cloudflare.com/cloudflare-one/tutorials/fastapi/) -- official JWT validation tutorial
- [Cloudflare Tunnel Docker Compose](https://docker.recipes/devops/cloudflared-tunnel) -- container config patterns
- [Cloudflare Tunnel Health Checks](https://jacobhands.com/blog/cloudflare-tunnel-health-checks-using-docker-compose/) -- healthcheck config
- [Secure Hetzner Docker via Cloudflare Zero Trust](https://www.stefanko.ch/posts/zero-entry-docker/) -- full Hetzner + Tunnel architecture
- [Secweb: Security Middlewares for FastAPI](https://github.com/tmotagam/Secweb) -- CSP, HSTS middleware patterns
- [SlowAPI: Rate Limiter for FastAPI](https://github.com/laurentS/slowapi) -- Redis backend, per-endpoint limits
- [fastapi-mail](https://sabuhish.github.io/fastapi-mail/) -- Jinja2 templates, async sending
- [fastapi-cloudflare-access-jwt](https://pypi.org/project/fastapi-cloudflare-access-jwt/) -- dedicated package for CF Access validation

---
*Architecture research for: Cyphron v2.0 Client-Ready*
*Researched: 2026-03-25*
