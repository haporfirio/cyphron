---
phase: 01-foundation
plan: 05
subsystem: integration
tags: [seed-data, e2e-verification, postgresql, alembic, docker-compose]

# Dependency graph
requires:
  - phase: 01-foundation-02
    provides: Backend API endpoints for auth, clients, alerts, dashboard
  - phase: 01-foundation-04
    provides: Frontend pages for dashboard, clients, alerts
provides:
  - Sample data (3 clients, 6 alerts) for development and visual verification
  - Local environment configuration (.env)
  - Human-verified end-to-end Phase 1 functionality
---

## What was built

Seeded the application with sample data and verified all Phase 1 requirements end-to-end through the browser.

## Key files

### Created
- `backend/.env` — Local dev environment config (DATABASE_URL, SECRET_KEY, FRONTEND_URL)
- `backend/seeds/seed_sample_data.py` — Idempotent seed script: 3 clients, 6 alerts across severities
- `backend/alembic/versions/002_add_unique_constraints_and_indexes.py` — Unique constraints on domains/endpoints per client, indexes for alert filtering

### Modified
- `backend/app/models/alert.py` — Fixed PostgreSQL enum with `values_callable` for lowercase values
- `backend/app/models/client.py` — Fixed PostgreSQL enum with `values_callable`
- `backend/app/api/auth.py` — Added rate limiting to forgot/reset-password endpoints
- `backend/app/schemas/auth.py` — Added password min length validator on reset
- `backend/app/main.py` — Dynamic CORS origin from settings.FRONTEND_URL
- `frontend/vite.config.ts` — Added Vite dev proxy for `/api` to backend
- `frontend/src/pages/LoginPage.tsx` — Redirect authenticated users; use useAuth hook
- `frontend/src/pages/DashboardPage.tsx` — Error state with retry button
- `frontend/src/pages/AlertsPage.tsx` — Error state with retry button
- `frontend/src/pages/AlertDetailPage.tsx` — Error state with retry button, null-safe access
- `frontend/src/components/features/dashboard/ExpandedClientView.tsx` — Null-safe recent_alerts
- `frontend/src/components/layout/ProtectedRoute.tsx` — Use useAuth hook for session check on mount
- `frontend/package.json` — Added tw-animate-css dependency

## Deviations

1. **PostgreSQL enum mismatch** — SQLAlchemy was sending uppercase enum names (CRITICAL) instead of lowercase values (critical). Fixed with `values_callable` on all Enum columns.
2. **Missing tw-animate-css** — Package was imported in globals.css but not installed, breaking all Tailwind utility classes. Installed the dependency.
3. **ProtectedRoute stuck in loading** — Was using `useAuthStore` directly without triggering `getMe()` session check. Switched to `useAuth()` hook.
4. **Added migration 002** — Unique constraints on domains/endpoints per client and indexes for alert filtering were needed for data integrity.

## Self-Check: PASSED

- [x] Sample data seeded (3 clients, 6 alerts)
- [x] Backend tests pass
- [x] Frontend compiles without errors
- [x] Login page renders correctly
- [x] Human verification: approved by operator
