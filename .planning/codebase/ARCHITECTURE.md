# Architecture

**Analysis Date:** 2026-04-06

## Pattern Overview

**Overall:** Layered monolith with async API + background task processing

**Key Characteristics:**
- Clear separation between API layer (FastAPI), service layer, and repository layer on the backend
- Celery + Redis handles all scheduled monitoring jobs (uptime, SSL, CVE, logs, etc.) independently of HTTP requests
- Frontend is a pure SPA (React + React Query) that communicates exclusively via a JSON REST API using httpOnly cookies for session management
- No shared code between frontend and backend — types are duplicated across TypeScript (`frontend/src/types/index.ts`) and Python schemas (`backend/app/schemas/`)
- Two database sessions: async (`asyncpg`) for FastAPI routes, sync (`psycopg`) for Celery tasks

## Layers

**API Layer (HTTP):**
- Purpose: Route incoming HTTP requests, validate input, enforce auth/rate-limits, delegate to services
- Location: `backend/app/api/`
- Contains: FastAPI routers, one file per domain (`auth.py`, `clients.py`, `alerts.py`, `dashboard.py`, `monitors.py`, `reports.py`, `scores.py`, `settings.py`, `log_ingest.py`)
- Depends on: Service layer, Repository layer (via `Depends(get_db)`)
- Used by: Frontend SPA, external log senders (via `/api/logs/ingest`)

**Service Layer:**
- Purpose: Business logic, orchestration between repositories, external API calls
- Location: `backend/app/services/`
- Contains: `auth_service.py`, `client_service.py`, `monitor_service.py`, `report_service.py`, `report_data_service.py`, `pdf_service.py`, `pdf_reportlab_service.py`, `score_service.py`, `alert_service.py`, `ai_summary_service.py`, `cloudflare_service.py`, `cve_service.py`, `attack_detector.py`, `fingerprint_service.py`, `geoip_service.py`, `telegram_service.py`, `encryption_service.py`, `log_parser.py`, `chart_service.py`
- Depends on: Repository layer, external HTTP clients (HTTPX), AI API (OpenRouter)
- Used by: API layer, background monitors

**Repository Layer:**
- Purpose: All database access; encapsulates SQLAlchemy queries
- Location: `backend/app/repositories/`
- Contains: `user_repo.py`, `session_repo.py`, `client_repo.py`, `alert_repo.py`, `monitor_repo.py`, `log_repo.py`, `report_repo.py`, `score_repo.py`, `cve_repo.py`, `cloudflare_repo.py`, `ai_summary_repo.py`, `audit_repo.py`
- Depends on: SQLAlchemy models, `AsyncSession`
- Used by: Service layer, API layer (rarely, for simple CRUD where no business logic is needed)

**Data Models:**
- Purpose: SQLAlchemy ORM table definitions
- Location: `backend/app/models/`
- Key models: `User`, `Session`, `Client`, `Domain`, `Endpoint`, `Alert`, `MonitorResult`, `MonitorConfig`, `AccessLog`, `LogDetection`, `Technology`, `CveFinding`, `CloudflareSnapshot`, `AiSummary`, `Report`, `SecurityScore`, `AuditLog`, `EmailLog`
- All exported from `backend/app/models/__init__.py`

**Schemas (I/O contracts):**
- Purpose: Pydantic models for request validation and response serialization
- Location: `backend/app/schemas/`
- Contains: `auth.py`, `client.py`, `monitor.py`, `alert.py`, `settings.py`, `email_log.py`

**Background Tasks (Celery):**
- Purpose: Scheduled monitoring jobs that run independently of HTTP requests
- Location: `backend/app/monitors/`
- Contains: `uptime.py`, `ssl_monitor.py`, `domain_monitor.py`, `blacklist.py`, `cve_scanner.py`, `log_analyzer.py`, `cloudflare_monitor.py`, `ai_summary.py`, `score_calculator.py`, `report_generator.py`, `maintenance.py`
- Depends on: Service layer, sync database (`get_sync_db`)
- Uses sync SQLAlchemy sessions (not async) because Celery workers are synchronous

**Middleware:**
- Purpose: Cross-cutting concerns applied to all requests
- Location: `backend/app/middleware/`
- Contains: `cf_access.py` (Cloudflare Zero Trust JWT validation), `security_headers.py` (CSP, HSTS, X-Frame-Options)

**Utilities:**
- Purpose: Standalone helpers with no business logic
- Location: `backend/app/utils/`
- Contains: `audit.py` (write to audit_log), `email.py` (SMTP), `security.py` (password hashing, token generation)

**Frontend UI Layer:**
- Purpose: React SPA — all user interactions
- Location: `frontend/src/`
- Pages: `frontend/src/pages/` (one file per route)
- Components: `frontend/src/components/` (features/, layout/, ui/)
- API calls: `frontend/src/api/` (one file per domain, calls `apiClient`)
- State: `frontend/src/stores/authStore.ts` (Zustand — auth only)
- Server state: React Query (TanStack Query) throughout pages

## Data Flow

**Standard API Request (e.g., fetch dashboard data):**

1. Browser calls `GET /api/dashboard` with `credentials: "include"` (cookie sent automatically)
2. Nginx proxies request to FastAPI backend (`backend:8000`)
3. `CloudflareAccessMiddleware` validates `Cf-Access-Jwt-Assertion` header (production only)
4. `SecurityHeadersMiddleware` sets security headers on response
5. FastAPI route in `backend/app/api/dashboard.py` receives request
6. `get_current_user` dependency extracts `session_token` cookie, queries `SessionRepo`, returns `User`
7. Route handler instantiates relevant service(s) with `AsyncSession`
8. Service queries repository; repository executes SQLAlchemy async query against Supabase PostgreSQL
9. Data returned as Pydantic response model → JSON
10. Frontend React Query cache updated; component re-renders

**Background Monitor Flow (e.g., uptime check):**

1. Celery Beat fires `check-uptime-every-3-minutes` task
2. `backend/app/monitors/uptime.py` Celery task runs in worker process
3. Task opens sync DB session via `get_sync_db()` (psycopg, not asyncpg)
4. Loads all clients with endpoints from `backend/app/monitors/base.py:get_all_clients_with_relations()`
5. Per-client interval guard in `monitor_service.should_check_client()` skips recently-checked clients
6. HTTP check performed; result stored via `base.store_result()`
7. Alert logic in `monitor_service.py` handles deduplication, escalation (HIGH→CRITICAL after 10 min), anti-flapping
8. Telegram notification dispatched on new HIGH/CRITICAL alerts via `telegram_service.py`

**Log Ingest Flow:**

1. Client's web server POSTs log lines to `POST /api/logs/ingest` with `X-API-Key` header
2. API key hashed and matched against `clients.api_key_hash` column
3. Log lines parsed by `log_parser.py`, stored in `access_logs` table
4. Celery task `check-rate-spikes-every-5-min` scans for anomalies; `check-brute-force-every-5-min` scans for brute force patterns
5. Detections stored in `log_detections`; alerts raised if thresholds exceeded

**State Management:**
- Auth state: Zustand store (`useAuthStore`) — persists across page navigations
- Server state: React Query — data fetching, caching, background refetch (60-second interval on Dashboard)
- No other global state stores; component-level state for UI (dialogs, forms)

## Key Abstractions

**Repository Pattern:**
- Purpose: Isolate all SQL from business logic
- Examples: `backend/app/repositories/client_repo.py`, `backend/app/repositories/alert_repo.py`
- Pattern: Class with `__init__(self, session: AsyncSession)`, methods named `find_*`, `create`, `update`, `delete_*`

**Celery Task (Monitor):**
- Purpose: Encapsulate one type of scheduled check
- Examples: `backend/app/monitors/uptime.py`, `backend/app/monitors/ssl_monitor.py`
- Pattern: `@celery_app.task` decorated function; opens sync DB session; calls `store_result()`; calls `monitor_service` for alert logic

**Auth Dependency:**
- Purpose: Protect routes — reusable FastAPI dependency
- Location: `backend/app/api/deps.py:get_current_user`
- Pattern: `Depends(get_current_user)` in route signature; raises `401` if session invalid

**API Client (Frontend):**
- Purpose: Single fetch wrapper with cookie support and error normalization
- Location: `frontend/src/lib/api-client.ts`
- Pattern: All `frontend/src/api/*.ts` files import and call `apiClient<T>(path, options)`

## Entry Points

**FastAPI Application:**
- Location: `backend/app/main.py`
- Triggers: Uvicorn process (`python -m uvicorn app.main:app`)
- Responsibilities: Registers all routers, attaches middleware, configures CORS, defines `/health` endpoint

**Celery Worker:**
- Location: `backend/app/celery_app.py`
- Triggers: `celery -A app.celery_app worker` subprocess
- Responsibilities: Executes background tasks; Beat scheduler fires all periodic jobs

**Frontend SPA:**
- Location: `frontend/src/main.tsx`
- Triggers: Browser loads `index.html`; Vite bundles → `frontend/dist/`
- Responsibilities: Bootstraps React, QueryClient, BrowserRouter, mounts `<App />`

**Log Ingest (External API):**
- Location: `backend/app/api/log_ingest.py`, route `POST /api/logs/ingest`
- Triggers: Client web servers POST nginx/apache log lines
- Responsibilities: API key auth, bulk log parsing, storage

## Error Handling

**Strategy:** Catch exceptions at the middleware and route level; return generic 500 in production; log full tracebacks server-side only

**Patterns:**
- `main.py` registers `generic_exception_handler` for all unhandled `Exception` — logs traceback, returns `{"detail": "Internal server error"}`
- `SecurityHeadersMiddleware` also catches exceptions that escape through `call_next` (FastAPI BaseHTTPMiddleware quirk)
- Route-level `HTTPException` used for expected failures (401 unauthorized, 404 not found, 400 bad request)
- Repository layer lets SQLAlchemy exceptions propagate — caught at service or route level
- Celery tasks: exceptions logged by Celery; no crash propagation to the HTTP server

## Cross-Cutting Concerns

**Logging:** Python stdlib `logging`; each module creates `logger = logging.getLogger(__name__)`; Uvicorn captures stdout/stderr to `backend/uvicorn_stdout.log`

**Validation:** Pydantic v2 on all request bodies (schemas); Pydantic Settings for config (`backend/app/config.py`); startup guard `_validate_production_config()` fails fast on missing production secrets

**Authentication:**
- Human operators: cookie-based session (`session_token` httpOnly cookie, stored in `sessions` table, 7-day expiry with rolling renewal)
- Machine clients (log ingest): API key header (`X-API-Key`), hashed with SHA-256 and compared to `clients.api_key_hash`
- Production perimeter: Cloudflare Zero Trust (`cf_access.py` middleware validates RS256 JWT on every non-health request)

**Audit Logging:** `backend/app/utils/audit.py:record_audit()` called on all sensitive actions (login, logout, password change, client CRUD, report generation) — writes to `audit_logs` table

**Encryption at Rest:** Sensitive client credentials (API keys, Cloudflare tokens) stored encrypted using Fernet symmetric encryption via `backend/app/services/encryption_service.py`; raw values never persisted

---

*Architecture analysis: 2026-04-06*
