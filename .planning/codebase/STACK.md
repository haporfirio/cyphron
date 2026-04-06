# Technology Stack

**Analysis Date:** 2026-04-06

## Languages

**Primary:**
- Python 3.12+ (requires-python in `backend/pyproject.toml`) - All backend logic, monitors, services, APIs
- TypeScript ~5.9.3 (`frontend/package.json`) - All frontend code

**Secondary:**
- HTML/CSS - Jinja2 report templates at `backend/app/templates/`

## Runtime

**Environment:**
- Node.js v24.14.0 - Frontend dev and build tooling
- Python 3.14.3 (host), Python 3.14-slim (Docker image in `backend/Dockerfile`) - Backend execution

**Package Manager:**
- npm - Frontend (`frontend/package.json`)
- pip - Backend (`backend/requirements.txt`)
- Lockfiles: `frontend/package-lock.json` (expected); no backend lockfile (bare requirements.txt)

## Frameworks

**Backend Core:**
- FastAPI >=0.115.12 - REST API framework, entry at `backend/app/main.py`
- Uvicorn >=0.34.3 (standard extras) - ASGI server, exposed on port 8000 (Docker) / 8080 (dev proxy target)
- Pydantic v2 >=2.11.3 - Schema validation and settings management
- pydantic-settings >=2.9.1 - Configuration from env vars via `backend/app/config.py`

**Backend Database/ORM:**
- SQLAlchemy >=2.0.40 with asyncio - Async ORM for FastAPI routes; sync variant for Celery workers
- Alembic >=1.15.2 - Database migrations, 10 versioned migrations at `backend/alembic/versions/`
- asyncpg >=0.30.0 - Async PostgreSQL driver (used by SQLAlchemy async engine)
- psycopg[binary] >=3.3.3 - Sync PostgreSQL driver (used by Celery/sync workers)
- aiosqlite >=0.21.0 - SQLite driver for test isolation

**Background Tasks:**
- Celery >=5.5.3 with Redis broker - Async task queue, defined in `backend/app/celery_app.py`
- Celery Beat - Scheduled task runner (13 recurring schedules, 3-min to monthly frequency)

**Frontend Core:**
- React 19.2.4 - UI framework
- React Router v7.13.1 - Client-side routing
- Vite v8.0.1 - Build tool and dev server
- TanStack Query (React Query) v5.91.2 - Server state management and data fetching
- Zustand v5.0.12 - Client state management (auth state at `frontend/src/stores/authStore.ts`)

**Frontend UI:**
- Tailwind CSS v4.2.2 (via `@tailwindcss/vite` plugin) - Utility CSS framework
- Radix UI v1.4.3 - Headless accessible UI primitives
- shadcn v4.1.0 - Component library scaffolding
- class-variance-authority v0.7.1, clsx v2.1.1, tailwind-merge v3.5.0 - Class utility helpers
- lucide-react v0.577.0 - Icon set
- Recharts v3.8.0 - Chart components
- next-themes v0.4.6 - Dark/light theme management
- sonner v2.0.7 - Toast notifications
- date-fns v4.1.0 - Date formatting utilities

**Security:**
- slowapi >=0.1.9 - Rate limiting middleware, configured in `backend/app/limiter.py`
- PyJWT >=2.12.1 - JWT validation for Cloudflare Access tokens in `backend/app/middleware/cf_access.py`
- pwdlib[bcrypt] >=0.2.1 - Password hashing
- cryptography (via Fernet) - At-rest encryption of credentials, `backend/app/services/encryption_service.py`

**PDF Generation:**
- Playwright >=1.58.0 - Headless Chromium PDF rendering; spawned as subprocess in `backend/app/services/pdf_service.py`
- Jinja2 - HTML template rendering for reports (`backend/app/templates/report/`)
- matplotlib >=3.10.0 - SVG chart generation at `backend/app/services/chart_service.py`
- reportlab >=4.0, pypdf >=4.0 - PDF utilities (secondary path in `backend/app/services/pdf_reportlab_service.py`)

**HTTP Client:**
- httpx >=0.28.1 - Async/sync HTTP requests used throughout backend services

**Testing:**
- pytest >=8.3.5 - Test runner, configured in `backend/pyproject.toml`
- pytest-asyncio >=0.26.0 - Async test support (`asyncio_mode = "auto"`)
- pytest-timeout >=2.3.1 - Per-test timeout (default 30s)

**Code Quality:**
- ruff - Python linter/formatter (`line-length = 120` in `backend/pyproject.toml`)
- ESLint v9.39.4 + typescript-eslint v8.57.0 - Frontend linting (`frontend/eslint.config.js`)
- eslint-plugin-react-hooks, eslint-plugin-react-refresh - React-specific rules

## Key Dependencies

**Critical:**
- `fastapi[standard]` - Core API framework; all routes depend on it
- `sqlalchemy[asyncio]` + `asyncpg` - All data access; async engine configured with `pool_recycle=1800` for Supabase WAN stability (`backend/app/database.py`)
- `celery[redis]` + `redis` - All scheduled monitors; loss of Redis = no monitoring
- `playwright` - PDF report generation; requires `playwright install chromium` in Docker build

**Infrastructure:**
- `pydnsbl` >=1.1.7 - DNSBL blacklist checks against 13+ providers
- `nvdlib` >=0.8.3 - NVD CVE database queries
- `geoip2` >=5.2.0 - MaxMind GeoLite2 IP geolocation (requires separate `.mmdb` file)
- `cloudflare` >=4.3.1 - Official Cloudflare SDK for zone/WAF analytics
- `openai` >=1.40.0 - OpenAI-compatible client (used with OpenRouter endpoint)
- `python-whois` >=0.9.4 - Domain WHOIS lookups for domain monitor

## Configuration

**Environment:**
- All settings managed via `backend/app/config.py` using pydantic-settings `BaseSettings`
- Dev: `backend/.env` (local file)
- Production: `.env.production` (loaded by docker-compose.prod.yml)
- Example files: `.env.example` (root), `backend/.env.example`, `.env.production.example`
- Production startup validation rejects default `SECRET_KEY`, missing `ENCRYPTION_KEY`, and missing Cloudflare Zero Trust config

**Key Config Variables:**
- `DATABASE_URL` - PostgreSQL connection string (Supabase session pooler in production)
- `REDIS_URL` / `REDIS_PASSWORD` - Redis broker for Celery
- `SECRET_KEY` - JWT signing key (password reset tokens)
- `ENCRYPTION_KEY` - Fernet key for at-rest credential encryption
- `CF_AUD_TAG` + `CF_TEAM_DOMAIN` - Cloudflare Zero Trust Access (required in production)
- `OPENROUTER_API_KEY` + `AI_MODEL` - AI summary generation
- `NVD_API_KEY` - NVD API (optional; unauthenticated rate limits apply without it)
- `GEOIP_DB_PATH` - Path to MaxMind GeoLite2 `.mmdb` file
- `TELEGRAM_BOT_TOKEN` - Telegram alert notifications (optional)

**Build:**
- Frontend: `vite build` (TypeScript compile + Vite bundle), output served via Nginx in production
- Backend: No build step; Docker copies source and runs `./entrypoint.sh`
- Docker: `backend/Dockerfile` (Python 3.14-slim + Playwright Chromium), `frontend/Dockerfile` (Nginx static serve)

## Platform Requirements

**Development:**
- Node.js v24+ for frontend
- Python 3.12+ for backend
- Redis (via Docker: `docker compose up redis`)
- PostgreSQL (Supabase remote or local)
- Playwright Chromium for PDF generation (`playwright install chromium`)

**Production:**
- Docker Compose (`docker-compose.prod.yml`) orchestrates: redis, backend, celery-worker, celery-beat, nginx, cloudflared
- Cloudflare Zero Trust tunnel (cloudflared) as the sole ingress - no exposed ports
- Supabase managed PostgreSQL (session pooler, port 5432)
- MaxMind GeoLite2 database file at `data/GeoLite2-Country.mmdb`

---

*Stack analysis: 2026-04-06*
