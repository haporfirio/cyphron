---
phase: 09-multi-tenant-foundation
plan: 02
subsystem: backend-auth
tags: [supabase, jwt, multi-tenant, auth, rls]
dependency_graph:
  requires: [09-01]
  provides: [get_current_client_user, get_db_tenant, supabase_service, client_api_router]
  affects: [backend/app/api/deps.py, backend/app/main.py, backend/app/middleware/cf_access.py]
tech_stack:
  added: [supabase-auth>=2.28.0, PyJWT(HS256)]
  patterns: [dual-auth-dependency, db-first-then-supabase, transaction-local-tenant-context, exempt-prefix-middleware]
key_files:
  created:
    - backend/app/schemas/client_auth.py
    - backend/app/services/supabase_service.py
    - backend/app/api/client_api/__init__.py
    - backend/app/api/client_api/auth.py
  modified:
    - backend/app/config.py
    - backend/app/api/deps.py
    - backend/app/middleware/cf_access.py
    - backend/app/main.py
    - backend/.env.example
    - backend/requirements.txt
decisions:
  - "Used supabase-auth (gotrue) package instead of full supabase SDK due to pyiceberg build failure on Python 3.14"
  - "import jwt aliased as pyjwt in deps.py to avoid shadowing with existing jwt usage in auth_service.py"
  - "SyncGoTrueClient initialized with url={SUPABASE_URL}/auth/v1 and service_key as Bearer header"
metrics:
  duration: 6min
  completed: "2026-04-06T16:54:50Z"
  tasks: 2
  files: 10
---

# Phase 09 Plan 02: Client Auth Infrastructure Summary

Supabase JWT validation with dual auth dependencies, atomic signup service, CF Access exemption, and client API router

## What Was Done

### Task 1: Supabase config, schemas, and SDK (c7cb5f6)

- Added 4 Supabase env vars to Settings: SUPABASE_URL, SUPABASE_ANON_KEY, SUPABASE_SERVICE_KEY, SUPABASE_JWT_SECRET
- Added 3 alert email config vars (AI_ALERT_EMAIL_MODEL, AI_ALERT_EMAIL_MAX_TOKENS, ALERT_EMAIL_WINDOW_SECONDS) that were missing from the worktree base
- Added production validation for SUPABASE_JWT_SECRET and SUPABASE_URL in _validate_production_config()
- Created ClientSignupRequest (email, password, name, company_name), ClientSignupResponse, ClientMeResponse schemas
- Added supabase-auth>=2.28.0 to requirements.txt
- Updated .env.example with Supabase section

### Task 2: Auth dependencies, service, middleware, and router (e72e0ca)

- Created get_current_client_user dependency: validates Supabase JWT with PyJWT (HS256, audience="authenticated"), checks email_confirmed_at claim (T-09-04), looks up ClientUser by supabase_uid, sets request.state.tenant_id
- Created get_db_tenant dependency: sets app.current_tenant via PostgreSQL set_config with transaction-local scope (Pitfall 2 mitigation, T-09-06)
- Created SupabaseAdminService using supabase_auth.SyncGoTrueClient with lazy initialization and AdminUserAttributes for create_user
- Implemented atomic signup flow: DB Client + flush -> Supabase Auth create_user -> DB ClientUser + commit. Rollback on Supabase failure (D-02, Pitfall 5)
- Added EXEMPT_PREFIXES = ("/api/client/",) to CF Access middleware with prefix check before token extraction (T-09-05)
- Updated CORS allow_headers to include "Authorization" for Bearer token requests (Pitfall 7)
- Created client_api router at /api/client with auth sub-router containing POST /signup and GET /me endpoints

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] supabase SDK replaced with supabase-auth**
- **Found during:** Task 1
- **Issue:** Full `supabase>=2.28.0` SDK has transitive dependency on `pyiceberg` which fails to build wheels on Python 3.14
- **Fix:** Used `supabase-auth>=2.28.0` (the auth component) directly with `SyncGoTrueClient` instead of `supabase.create_client`. The auth admin API is identical.
- **Files modified:** backend/requirements.txt, backend/app/services/supabase_service.py
- **Commit:** c7cb5f6, e72e0ca

**2. [Rule 2 - Missing functionality] jwt import aliased as pyjwt**
- **Found during:** Task 2
- **Issue:** The existing `backend/app/services/auth_service.py` already imports `jwt` at module level. Using `import jwt` in deps.py is fine (separate module), but the plan's code uses `jwt.decode` and `jwt.PyJWTError` which could be confused with the CF Access middleware's jwt usage. Aliased to `pyjwt` for clarity.
- **Files modified:** backend/app/api/deps.py
- **Commit:** e72e0ca

## Decisions Made

| Decision | Rationale |
|----------|-----------|
| supabase-auth instead of full supabase SDK | pyiceberg (transitive dep) fails on Python 3.14; supabase-auth provides all needed auth admin functionality |
| SyncGoTrueClient with /auth/v1 URL pattern | Supabase Auth API is at {project_url}/auth/v1; service_key passed as Bearer header for admin operations |
| import jwt as pyjwt | Prevents confusion with jwt usage patterns across different modules; explicit alias for Supabase JWT validation |

## Threat Mitigations Applied

| Threat | Mitigation | Location |
|--------|------------|----------|
| T-09-03: Forged JWT | PyJWT validates HS256 signature with SUPABASE_JWT_SECRET, audience="authenticated" | deps.py:get_current_client_user |
| T-09-04: Unverified email | Checks email_confirmed_at claim, returns 403 if null | deps.py:get_current_client_user |
| T-09-05: CF exemption exposes operator routes | EXEMPT_PREFIXES only includes "/api/client/" | cf_access.py |
| T-09-06: Tenant context leak | set_config uses true (transaction-local scope) | deps.py:get_db_tenant |
| T-09-07: Signup race condition | DB first, Supabase second, rollback on failure | supabase_service.py |
| T-09-08: SERVICE_KEY exposure | Only used server-side in lazy-init admin client | supabase_service.py |
| T-09-09: CORS unauthorized origin | allow_origins restricted to settings.FRONTEND_URL | main.py |

## Self-Check: PASSED

All 10 files verified present. Both commit hashes (c7cb5f6, e72e0ca) confirmed in git log.
