# Codebase Structure

**Analysis Date:** 2026-04-06

## Directory Layout

```
cyphron/
├── backend/                    # Python FastAPI application + Celery workers
│   ├── app/
│   │   ├── main.py             # FastAPI app factory, middleware, router registration
│   │   ├── config.py           # Pydantic Settings (env-based configuration)
│   │   ├── database.py         # Async SQLAlchemy engine + session factory
│   │   ├── database_sync.py    # Sync SQLAlchemy engine for Celery tasks
│   │   ├── celery_app.py       # Celery app + Beat schedule definitions
│   │   ├── limiter.py          # SlowAPI rate limiter singleton
│   │   ├── seed_phase3.py      # Dev data seeding script
│   │   ├── api/                # FastAPI routers (one per domain)
│   │   │   ├── deps.py         # get_current_user auth dependency
│   │   │   ├── auth.py
│   │   │   ├── clients.py
│   │   │   ├── alerts.py
│   │   │   ├── dashboard.py
│   │   │   ├── monitors.py
│   │   │   ├── reports.py
│   │   │   ├── scores.py
│   │   │   ├── settings.py
│   │   │   └── log_ingest.py
│   │   ├── models/             # SQLAlchemy ORM models
│   │   │   ├── __init__.py     # Re-exports all models
│   │   │   ├── base.py         # DeclarativeBase + TimestampMixin
│   │   │   ├── user.py
│   │   │   ├── session.py
│   │   │   ├── client.py       # Client, Domain, Endpoint
│   │   │   ├── alert.py
│   │   │   ├── monitor_result.py
│   │   │   ├── monitor_config.py
│   │   │   ├── operator_settings.py
│   │   │   ├── access_log.py
│   │   │   ├── log_detection.py
│   │   │   ├── technology.py
│   │   │   ├── cve_finding.py
│   │   │   ├── cloudflare_snapshot.py
│   │   │   ├── ai_summary.py
│   │   │   ├── report.py
│   │   │   ├── security_score.py
│   │   │   ├── audit_log.py
│   │   │   └── email_log.py
│   │   ├── schemas/            # Pydantic request/response models
│   │   │   ├── auth.py
│   │   │   ├── client.py
│   │   │   ├── monitor.py
│   │   │   ├── alert.py
│   │   │   ├── settings.py
│   │   │   └── email_log.py
│   │   ├── repositories/       # Database query layer
│   │   │   ├── user_repo.py
│   │   │   ├── session_repo.py
│   │   │   ├── client_repo.py
│   │   │   ├── alert_repo.py
│   │   │   ├── monitor_repo.py
│   │   │   ├── log_repo.py
│   │   │   ├── report_repo.py
│   │   │   ├── score_repo.py
│   │   │   ├── cve_repo.py
│   │   │   ├── cloudflare_repo.py
│   │   │   ├── ai_summary_repo.py
│   │   │   └── audit_repo.py
│   │   ├── services/           # Business logic layer
│   │   │   ├── auth_service.py
│   │   │   ├── client_service.py
│   │   │   ├── monitor_service.py
│   │   │   ├── alert_service.py
│   │   │   ├── report_service.py
│   │   │   ├── report_data_service.py
│   │   │   ├── pdf_service.py
│   │   │   ├── pdf_reportlab_service.py
│   │   │   ├── score_service.py
│   │   │   ├── ai_summary_service.py
│   │   │   ├── cloudflare_service.py
│   │   │   ├── cve_service.py
│   │   │   ├── attack_detector.py
│   │   │   ├── fingerprint_service.py
│   │   │   ├── geoip_service.py
│   │   │   ├── telegram_service.py
│   │   │   ├── encryption_service.py
│   │   │   ├── log_parser.py
│   │   │   └── chart_service.py
│   │   ├── monitors/           # Celery task definitions (background jobs)
│   │   │   ├── base.py         # Shared helpers: store_result(), get_all_clients_with_relations()
│   │   │   ├── uptime.py
│   │   │   ├── ssl_monitor.py
│   │   │   ├── domain_monitor.py
│   │   │   ├── blacklist.py
│   │   │   ├── cve_scanner.py
│   │   │   ├── log_analyzer.py
│   │   │   ├── cloudflare_monitor.py
│   │   │   ├── ai_summary.py
│   │   │   ├── score_calculator.py
│   │   │   ├── report_generator.py
│   │   │   └── maintenance.py
│   │   ├── middleware/         # Starlette middleware
│   │   │   ├── cf_access.py    # Cloudflare Zero Trust JWT validation
│   │   │   └── security_headers.py
│   │   ├── utils/              # Stateless helpers
│   │   │   ├── audit.py        # record_audit() helper
│   │   │   ├── email.py        # SMTP send helpers
│   │   │   └── security.py     # password hashing, token generation
│   │   └── templates/          # Jinja2 HTML templates
│   │       ├── email/          # Email HTML templates
│   │       └── report/         # PDF report HTML templates
│   │           └── sections/   # Per-section partials
│   ├── alembic/                # Database migrations
│   │   └── versions/           # Migration scripts (001 through 010)
│   ├── seeds/                  # SQL seed files
│   ├── assets/                 # Static backend assets (fonts, images for PDF)
│   ├── tests/                  # Pytest test suite
│   │   └── e2e/                # End-to-end tests
│   ├── Dockerfile
│   ├── entrypoint.sh
│   ├── requirements.txt
│   └── alembic.ini
├── frontend/                   # React + TypeScript SPA
│   ├── src/
│   │   ├── main.tsx            # React root, QueryClient, BrowserRouter bootstrap
│   │   ├── App.tsx             # Route definitions
│   │   ├── api/                # API call functions (one file per domain)
│   │   │   ├── auth.ts
│   │   │   ├── clients.ts
│   │   │   ├── alerts.ts
│   │   │   ├── dashboard.ts
│   │   │   ├── monitors.ts
│   │   │   ├── reports.ts
│   │   │   └── settings.ts
│   │   ├── pages/              # Page-level components (one per route)
│   │   │   ├── DashboardPage.tsx
│   │   │   ├── ClientsPage.tsx
│   │   │   ├── AlertsPage.tsx
│   │   │   ├── AlertDetailPage.tsx
│   │   │   ├── ReportsPage.tsx
│   │   │   ├── SettingsPage.tsx
│   │   │   ├── LoginPage.tsx
│   │   │   ├── ForgotPasswordPage.tsx
│   │   │   └── ResetPasswordPage.tsx
│   │   ├── components/
│   │   │   ├── features/       # Feature-specific components, grouped by domain
│   │   │   │   ├── dashboard/  # ClientRow, MonitorGrid, StatusIndicator, etc.
│   │   │   │   ├── clients/    # ClientForm, ClientList, OnboardingWizard, etc.
│   │   │   │   ├── alerts/     # AlertList, AlertTimeline, SeverityBadge, etc.
│   │   │   │   ├── reports/    # ReportList, ReportEditor, SectionEditor, etc.
│   │   │   │   ├── auth/       # Auth-related components (if any)
│   │   │   │   └── settings/   # Settings components
│   │   │   ├── layout/
│   │   │   │   ├── AppShell.tsx     # Protected layout wrapper (Navbar + Outlet)
│   │   │   │   ├── Navbar.tsx
│   │   │   │   └── ProtectedRoute.tsx
│   │   │   └── ui/             # Generic shadcn/ui primitives (button, dialog, etc.)
│   │   ├── hooks/
│   │   │   └── useAuth.ts      # Session check on mount, login/logout actions
│   │   ├── stores/
│   │   │   └── authStore.ts    # Zustand auth state (user, isAuthenticated, isLoading)
│   │   ├── lib/
│   │   │   ├── api-client.ts   # fetch wrapper with cookie support and ApiError
│   │   │   └── utils.ts        # cn() class utility
│   │   ├── types/
│   │   │   └── index.ts        # All TypeScript interface definitions
│   │   ├── assets/             # Static image assets (logo)
│   │   └── styles/
│   │       └── globals.css     # Tailwind base styles, CSS custom properties
│   ├── public/                 # Vite public directory
│   ├── dist/                   # Build output (gitignored)
│   ├── package.json
│   ├── vite.config.ts
│   └── tsconfig.json
├── nginx/
│   └── nginx.prod.conf         # Nginx production config (API proxy + static file serving)
├── docs/                       # Project documentation and planning
│   ├── superpowers/
│   └── template_pdfs/
├── backups/                    # Database backup files
├── .planning/                  # GSD planning documents
│   ├── codebase/               # Codebase analysis documents (this file's home)
│   ├── phases/                 # Per-phase implementation plans
│   ├── milestones/
│   ├── research/
│   └── debug/
├── docker-compose.yml          # Dev: Redis + Celery worker + Celery beat
├── docker-compose.prod.yml     # Prod: full stack including nginx + cloudflared
├── .env.example                # Root-level env template
├── .env.production.example     # Production env template
├── start.sh                    # Dev startup helper script
└── deploy.sh                   # Production deployment script
```

## Directory Purposes

**`backend/app/api/`:**
- Purpose: HTTP boundary — request routing and input validation only
- Contains: FastAPI APIRouter files, one per domain feature
- Key files: `deps.py` (auth guard), `log_ingest.py` (external machine-facing endpoint)

**`backend/app/models/`:**
- Purpose: Database schema as Python classes
- Contains: SQLAlchemy ORM mapped classes; all imported from `__init__.py`
- Key files: `base.py` (DeclarativeBase + TimestampMixin all other models inherit), `client.py` (central entity with Domain/Endpoint children)

**`backend/app/repositories/`:**
- Purpose: All SQLAlchemy queries isolated here; no SQL in services or API layer
- Contains: Repository classes with async methods

**`backend/app/services/`:**
- Purpose: Business logic, external API integration, orchestration
- Key files: `monitor_service.py` (alert deduplication/escalation), `report_service.py` (report generation orchestrator), `pdf_service.py` (Playwright PDF rendering), `encryption_service.py` (Fernet encrypt/decrypt)

**`backend/app/monitors/`:**
- Purpose: Celery background tasks — each file is one monitoring domain
- Contains: Functions decorated with `@celery_app.task`; uses sync DB exclusively
- Key files: `base.py` (shared helpers used by all monitors), `log_analyzer.py` (largest monitor — rate spike + brute force detection)

**`backend/alembic/versions/`:**
- Purpose: Ordered database migration history
- Naming: `{NNN}_{description}.py` — currently 001 through 010
- Key migration: `010_enable_rls_all_tables.py` — Row Level Security for multi-tenant foundation

**`frontend/src/api/`:**
- Purpose: All backend calls live here; pages/components never call `fetch` directly
- Pattern: Each file exports plain async functions that call `apiClient<T>()`

**`frontend/src/pages/`:**
- Purpose: Route-level components; orchestrate data fetching with `useQuery` and render feature components
- Pattern: One file per route; file named `{Feature}Page.tsx`

**`frontend/src/components/features/`:**
- Purpose: Components tightly coupled to a business domain; not reusable across features
- Organized by feature subdirectory matching domain names

**`frontend/src/components/ui/`:**
- Purpose: Generic, domain-agnostic UI primitives from shadcn/ui
- Contains: `button.tsx`, `dialog.tsx`, `input.tsx`, `badge.tsx`, `skeleton.tsx`, etc.

## Key File Locations

**Entry Points:**
- `backend/app/main.py`: FastAPI application factory
- `backend/app/celery_app.py`: Celery app + full Beat schedule
- `frontend/src/main.tsx`: React SPA bootstrap
- `frontend/src/App.tsx`: Route definitions

**Configuration:**
- `backend/app/config.py`: All backend settings (Pydantic Settings, reads `.env`)
- `backend/.env`: Active dev environment variables (not committed)
- `backend/.env.example`: Template for backend env vars
- `.env.production.example`: Template for production env vars
- `frontend/vite.config.ts`: Vite build config, proxy configuration

**Auth:**
- `backend/app/api/deps.py`: `get_current_user` — used as `Depends()` on all protected routes
- `backend/app/services/auth_service.py`: Session creation, validation, password reset
- `frontend/src/hooks/useAuth.ts`: Session check on mount, login/logout
- `frontend/src/stores/authStore.ts`: Zustand auth state

**Core Data:**
- `backend/app/models/__init__.py`: All ORM models exported
- `frontend/src/types/index.ts`: All TypeScript interfaces

**Database:**
- `backend/app/database.py`: Async session factory (used by FastAPI)
- `backend/app/database_sync.py`: Sync session factory (used by Celery)
- `backend/alembic/versions/`: Migration scripts

**Infrastructure:**
- `nginx/nginx.prod.conf`: Production reverse proxy config
- `docker-compose.prod.yml`: Production service definitions
- `docker-compose.yml`: Dev infrastructure (Redis + Celery only)

## Naming Conventions

**Backend Files:**
- API routers: `{domain}.py` (lowercase, singular noun) — e.g., `clients.py`, `reports.py`
- Models: `{entity}.py` (lowercase, singular) — e.g., `client.py`, `monitor_result.py`
- Repositories: `{entity}_repo.py` — e.g., `client_repo.py`, `alert_repo.py`
- Services: `{domain}_service.py` — e.g., `auth_service.py`, `monitor_service.py`
- Monitors (Celery tasks): `{domain}_monitor.py` or `{domain}.py` — e.g., `ssl_monitor.py`, `uptime.py`

**Frontend Files:**
- Pages: `{Feature}Page.tsx` (PascalCase with Page suffix) — e.g., `DashboardPage.tsx`
- Feature components: PascalCase noun — e.g., `ClientRow.tsx`, `AlertTimeline.tsx`
- UI primitives: lowercase — e.g., `button.tsx`, `dialog.tsx`
- API modules: lowercase domain name — e.g., `auth.ts`, `clients.ts`
- Hooks: `use{Name}.ts` — e.g., `useAuth.ts`
- Stores: `{name}Store.ts` — e.g., `authStore.ts`

**Directories:**
- Backend Python: lowercase with underscores
- Frontend: lowercase for utility dirs (`api/`, `lib/`, `hooks/`, `stores/`), lowercase for domain dirs under `features/`

## Where to Add New Code

**New Backend Feature (e.g., new monitored resource):**
- ORM model: `backend/app/models/{entity}.py` + add to `backend/app/models/__init__.py`
- Migration: new file in `backend/alembic/versions/{NNN}_{description}.py`
- Repository: `backend/app/repositories/{entity}_repo.py`
- Service: `backend/app/services/{domain}_service.py`
- API router: `backend/app/api/{domain}.py` — register in `backend/app/main.py`
- Celery task (if scheduled): `backend/app/monitors/{domain}.py` — register in `celery_app.conf.beat_schedule` and `autodiscover_tasks`
- Schemas: `backend/app/schemas/{domain}.py`

**New Frontend Page:**
- Implementation: `frontend/src/pages/{Feature}Page.tsx`
- Route: add `<Route>` in `frontend/src/App.tsx`
- API calls: `frontend/src/api/{domain}.ts`
- Feature components: `frontend/src/components/features/{domain}/`
- Types: add interfaces to `frontend/src/types/index.ts`

**New UI Primitive:**
- Location: `frontend/src/components/ui/{component}.tsx`
- Pattern: Follow existing shadcn/ui component style

**Shared Backend Utility:**
- Location: `backend/app/utils/{name}.py`
- Must be stateless; no DB session or external calls

**New Middleware:**
- Location: `backend/app/middleware/{name}.py`
- Register via `app.add_middleware()` in `backend/app/main.py`

## Special Directories

**`backend/alembic/versions/`:**
- Purpose: Ordered database migrations; each file has a revision ID and `upgrade()`/`downgrade()` functions
- Generated: Partially (Alembic auto-generates skeleton; content filled manually)
- Committed: Yes

**`frontend/dist/`:**
- Purpose: Vite production build output, served by Nginx in production
- Generated: Yes (`npm run build`)
- Committed: No (gitignored)

**`backend/app/templates/`:**
- Purpose: Jinja2 HTML templates for emails and PDF report sections
- Generated: No
- Committed: Yes

**`.planning/`:**
- Purpose: GSD planning system — codebase docs, phase plans, milestones, research
- Generated: Partially (by GSD commands)
- Committed: Yes

**`backups/`:**
- Purpose: Database backup files
- Generated: Yes (by deploy/backup scripts)
- Committed: No (should be in gitignore)

---

*Structure analysis: 2026-04-06*
