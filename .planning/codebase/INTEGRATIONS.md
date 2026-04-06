# External Integrations

**Analysis Date:** 2026-04-06

## APIs & External Services

**AI / Large Language Models:**
- OpenRouter (OpenAI-compatible) - AI security summaries in Brazilian Portuguese
  - SDK/Client: `openai` >=1.40.0 (pointed at `https://openrouter.ai/api/v1`)
  - Auth: `OPENROUTER_API_KEY`
  - Default model: `meta-llama/llama-3.3-70b-instruct` (configurable via `AI_MODEL`)
  - Token limits: 500 on-demand, 1500 daily per config
  - Implementation: `backend/app/services/ai_summary_service.py`
  - Celery task: `generate-daily-summaries` at 06:00 UTC daily

**Cloudflare (Data Plane - WAF/Analytics):**
- Cloudflare GraphQL Analytics API + REST - WAF events, DDoS stats, bot scores, bandwidth
  - SDK/Client: `cloudflare` >=4.3.1 (SDK used for token validation only), `httpx` for GraphQL
  - Auth: per-client `cf_api_token` stored encrypted in DB; per-client `cf_zone_id`
  - Endpoints used: `https://api.cloudflare.com/client/v4/graphql`, `https://api.cloudflare.com/client/v4/zones/{zone_id}/analytics/dashboard`
  - Implementation: `backend/app/services/cloudflare_service.py`
  - Celery task: `pull-cloudflare-every-hour`

**Cloudflare (Control Plane - Zero Trust Access):**
- Cloudflare Zero Trust / Access - JWT-based authentication for all incoming requests in production
  - Auth: RS256 JWT validated against `https://{CF_TEAM_DOMAIN}/cdn-cgi/access/certs`
  - Config: `CF_AUD_TAG` (application audience tag), `CF_TEAM_DOMAIN`
  - Implementation: `backend/app/middleware/cf_access.py`
  - Behavior: skipped entirely in dev (when `CF_AUD_TAG` is empty); exempt path: `/health`

**Cloudflare (Tunnel - Ingress):**
- cloudflared - Reverse tunnel for production ingress (no exposed ports)
  - Docker image: `cloudflare/cloudflared:latest`
  - Config: `TUNNEL_TOKEN`
  - Defined in `docker-compose.prod.yml`

**NVD (National Vulnerability Database):**
- NIST NVD API - CVE/vulnerability data for detected technologies
  - SDK/Client: `nvdlib` >=0.8.3
  - Auth: `NVD_API_KEY` (optional; unauthenticated requests apply stricter rate limits)
  - Implementation: `backend/app/services/cve_service.py`, `backend/app/monitors/cve_scanner.py`
  - Celery task: `scan-cves-weekly` (Monday 04:00 UTC)

**Telegram Bot API:**
- Telegram - Operator alert notifications (HIGH and CRITICAL severity only)
  - Client: `httpx` POST to `https://api.telegram.org/bot{token}/sendMessage`
  - Auth: `TELEGRAM_BOT_TOKEN`
  - Per-operator: `telegram_chat_id` and `telegram_enabled` flags in operator settings
  - Per-client muting: `MonitorConfig.telegram_muted`
  - Implementation: `backend/app/services/telegram_service.py`

**DNSBL Providers (DNS-based Blacklists):**
- Multiple DNSBL providers - IP reputation checks for client infrastructure
  - Client: `pydnsbl` >=1.1.7 (`DNSBLIpChecker`)
  - Providers: Spamhaus (zen), Barracuda, SpamCop, SORBS (4 lists), UCEPROTECT (2 lists), WPBL, PSBL, Abuse.ch drone, DroneBL, Redhawk
  - No auth required (DNS-based)
  - Implementation: `backend/app/monitors/blacklist.py`
  - Celery task: `check-blacklist-every-hour`

**MaxMind GeoIP:**
- MaxMind GeoLite2 - IP-to-country geolocation for log analysis and attack detection
  - Client: `geoip2` >=5.2.0 (local file reader, no network calls at runtime)
  - Auth: GeoLite2 database file at path `GEOIP_DB_PATH` (default: `data/GeoLite2-Country.mmdb`)
  - Implementation: `backend/app/services/geoip_service.py`
  - Note: database file must be obtained separately from MaxMind and mounted into the container

## Data Storage

**Databases:**
- PostgreSQL via Supabase (managed)
  - Production connection: Supabase session pooler via `DATABASE_URL` (format: `postgresql+asyncpg://postgres.[ref]:[password]@aws-0-[region].pooler.supabase.com:5432/postgres`)
  - Dev connection: local PostgreSQL via `DATABASE_URL` in `backend/.env`
  - Client: SQLAlchemy async engine with asyncpg driver (`backend/app/database.py`)
  - Sync client for Celery workers: psycopg3 via `backend/app/database_sync.py`
  - Schema managed by Alembic; 10 migrations at `backend/alembic/versions/`
  - Pool config: `pool_size=5`, `max_overflow=10`, `pool_recycle=1800` (Supabase WAN stability)
  - Row Level Security: migration 010 enables RLS on all tables (`backend/alembic/versions/010_enable_rls_all_tables.py`)

**File Storage:**
- Local filesystem - Generated PDF reports stored at `/app/reports/` inside container
  - Docker volume `reports` mounted into both `backend` and `celery-worker` containers (production)
  - No external object storage (S3, GCS, etc.) currently used

**Caching / Message Broker:**
- Redis 7 Alpine - Celery broker and result backend; also used for distributed locks
  - Dev: unauthenticated, `REDIS_URL=redis://localhost:6379/0`
  - Production: password-protected, `REDIS_URL=redis://:${REDIS_PASSWORD}@redis:6379/0`
  - Docker image: `redis:7-alpine` with `128m` memory limit
  - Distributed locks: `cyphron:cve_scan_lock:{client_id}` keys with 300s TTL in `backend/app/monitors/cve_scanner.py`

## Authentication & Identity

**Auth Provider:**
- Custom session-based authentication (no third-party auth provider)
  - Implementation: `backend/app/services/auth_service.py`
  - Sessions stored in PostgreSQL `sessions` table, validated per request
  - Session tokens: `secrets.token_urlsafe()` (opaque, stored as SHA-256 hash)
  - Session duration: `SESSION_EXPIRE_DAYS` (default 7), auto-renewed when >50% life consumed
  - Max sessions per user: 5 (oldest evicted on overflow)
  - Passwords: bcrypt via `pwdlib[bcrypt]`
  - Password reset: JWT tokens (HS256, 15-minute expiry) via `backend/app/utils/security.py`
  - Frontend state: Zustand store in `frontend/src/stores/authStore.ts`
  - Session cookie sent with `credentials: "include"` in all API calls (`frontend/src/lib/api-client.ts`)

**Production Auth Gate:**
- Cloudflare Zero Trust Access sits in front of all backend requests
  - JWT assertion validated by `CloudflareAccessMiddleware` before any route runs
  - Provides an additional perimeter-level authentication layer on top of session auth

## Monitoring & Observability

**Error Tracking:**
- None configured - no Sentry, Datadog, or similar
- Python standard `logging` module used throughout backend; errors logged server-side
- Generic 500 handler returns `{"detail": "Internal server error"}` in production (hides stack traces) - `backend/app/main.py`

**Logs:**
- Python stdlib `logging` - structured per-module loggers (`logger = logging.getLogger(__name__)`)
- No centralized log aggregation (no Loki, CloudWatch, etc.)
- Log retention: `LOG_RETENTION_DAYS=90` for access logs (configurable)

## CI/CD & Deployment

**Hosting:**
- Production: Docker Compose on a self-hosted server behind Cloudflare Tunnel
- Services: redis, backend (FastAPI+Uvicorn), celery-worker, celery-beat, nginx (frontend static), cloudflared

**CI Pipeline:**
- None detected - no `.github/`, `.gitlab-ci.yml`, or similar CI config files present

## Email

**Provider:**
- SMTP (any compatible provider, e.g., Gmail)
  - Config: `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`
  - Implementation: `backend/app/utils/email.py` (stdlib `smtplib`, async-wrapped with `asyncio.to_thread`)
  - Supports TLS (port 587 via STARTTLS) and SSL (port 465)
  - Templates: Jinja2 HTML at `backend/app/templates/email/`
  - Uses: password reset emails, incident notifications, monthly status emails
  - Optional: system works without SMTP; actions log a warning and skip sending

## Webhooks & Callbacks

**Incoming:**
- Log ingest endpoint: `POST /api/log-ingest/{client_token}` - receives access log lines from client infrastructure
  - Defined in `backend/app/api/log_ingest.py`
  - Authenticated via per-client `log_ingest_token` (no Cloudflare Access bypass needed for this endpoint)

**Outgoing:**
- None - the system pushes via Telegram Bot API and Email; no generic outgoing webhooks

---

*Integration audit: 2026-04-06*
