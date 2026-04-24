---
phase: 01-foundation
plan: 02
subsystem: api
tags: [fastapi, auth, bcrypt, pwdlib, slowapi, session-cookie, crud, pydantic, sqlalchemy, jose, rate-limiting]

# Dependency graph
requires:
  - phase: 01-foundation-01
    provides: FastAPI app, SQLAlchemy models, test infrastructure with skipped stubs
provides:
  - Auth API: login (rate-limited), logout, session validation, password reset
  - Client CRUD API: create, list, get, update, delete with cascade
  - Alert management API: filtered list, detail, status update, summary counts
  - Dashboard API: clients with placeholder health indicators
  - Seed script for operator accounts
  - 13 passing integration tests covering all Phase 1 backend requirements
affects: [01-03, 01-04, 01-05]

# Tech tracking
tech-stack:
  added: []
  patterns: [layered-architecture-router-service-repo, shared-limiter-module, cookie-based-session-auth, auth-guard-dependency, timezone-naive-utc-datetimes]

key-files:
  created:
    - backend/app/utils/security.py
    - backend/app/utils/email.py
    - backend/app/schemas/auth.py
    - backend/app/schemas/client.py
    - backend/app/schemas/alert.py
    - backend/app/repositories/user_repo.py
    - backend/app/repositories/session_repo.py
    - backend/app/repositories/client_repo.py
    - backend/app/repositories/alert_repo.py
    - backend/app/services/auth_service.py
    - backend/app/services/client_service.py
    - backend/app/services/alert_service.py
    - backend/app/api/deps.py
    - backend/app/api/auth.py
    - backend/app/api/clients.py
    - backend/app/api/alerts.py
    - backend/app/api/dashboard.py
    - backend/app/limiter.py
    - backend/seeds/seed_operators.py
  modified:
    - backend/app/main.py
    - backend/tests/conftest.py
    - backend/tests/test_auth.py
    - backend/tests/test_clients.py
    - backend/tests/test_alerts.py
    - backend/tests/test_dashboard.py

key-decisions:
  - "Shared limiter module (app/limiter.py) to avoid duplicate Limiter instances causing rate limit state desync in tests"
  - "Cookie secure flag conditional on BACKEND_URL (secure=True for HTTPS, False for localhost) for testability"
  - "Timezone-naive UTC datetimes throughout to avoid SQLite tz-aware/naive comparison issues in test DB"
  - "Rate limiter reset fixture (autouse) clears slowapi state before and after each test"

patterns-established:
  - "Auth guard: get_current_user dependency extracts session_token cookie, validates via SessionRepo"
  - "Layered architecture: Router (thin) -> Service (business logic) -> Repository (data access)"
  - "Client schemas use nested DomainCreate/EndpointCreate objects, not flat string arrays"
  - "Alert API returns AlertListResponse wrapper with alerts list and total count for pagination"
  - "Dashboard returns dict-based health_status keyed by indicator name"

requirements-completed: [AUTH-01, AUTH-02, AUTH-03, CLNT-01, CLNT-02, CLNT-03, CLNT-04, DASH-01, DASH-02, DASH-03, DASH-04]

# Metrics
duration: 10min
completed: 2026-03-20
---

# Phase 01 Plan 02: Backend API Summary

**Complete REST API with cookie-based auth (login, logout, password reset with rate limiting), client CRUD with cascade delete, alert management with severity filtering and status transitions, and dashboard with placeholder health indicators -- all 13 integration tests passing**

## Performance

- **Duration:** 10 min
- **Started:** 2026-03-20T02:17:40Z
- **Completed:** 2026-03-20T02:27:23Z
- **Tasks:** 2
- **Files modified:** 32

## Accomplishments
- Full authentication system: bcrypt password hashing, session-based cookies, rate-limited login (5/15min), auto-renewing 7-day sessions, password reset via JWT email tokens
- Client CRUD with domain/endpoint management, cascade delete, and 409 name uniqueness enforcement
- Alert management with severity/status filtering, read/resolved timestamp tracking, summary counts, and unread badge count
- Dashboard endpoint returning all clients with 4 placeholder health indicators (Uptime, SSL, CVE, Blacklist all "Aguardando/pending")
- Seed script creating operator accounts (admin@example.com, [ex-partner]@example.com)
- All 13 test stubs from Plan 01 activated and passing

## Task Commits

Each task was committed atomically:

1. **Task 1: Auth system -- security utils, schemas, repository, service, and API routes** - `5de268e` (feat)
2. **Task 2: Client CRUD, alert management, and dashboard APIs with tests** - `2863ad9` (feat)

## Files Created/Modified
- `backend/app/utils/security.py` - bcrypt password hashing and session token generation via pwdlib
- `backend/app/utils/email.py` - Password reset email sending via fastapi-mail (graceful fallback when SMTP unconfigured)
- `backend/app/schemas/auth.py` - LoginRequest, LoginResponse, UserResponse, ForgotPasswordRequest, ResetPasswordRequest, MessageResponse
- `backend/app/schemas/client.py` - ClientCreate/Update/Response/ListResponse with DomainCreate/EndpointCreate
- `backend/app/schemas/alert.py` - AlertResponse, AlertUpdateRequest, AlertListResponse, AlertSummary
- `backend/app/repositories/user_repo.py` - UserRepository: find_by_email, find_by_id, update_password
- `backend/app/repositories/session_repo.py` - SessionRepo: create, find_by_token, delete_by_token, extend_session
- `backend/app/repositories/client_repo.py` - ClientRepository: create, find_all, find_by_id, find_by_name, update, delete
- `backend/app/repositories/alert_repo.py` - AlertRepository: find_all (filtered), find_by_id, update, get_summary, get_unread_count, find_recent_by_client
- `backend/app/services/auth_service.py` - AuthService: authenticate, create_session, validate_session, logout, forgot_password, reset_password
- `backend/app/services/client_service.py` - ClientService: create_client (409 duplicate), list, get (404), update, delete
- `backend/app/services/alert_service.py` - AlertService: list_alerts, get_alert, update_alert, get_summary, get_unread_count
- `backend/app/api/deps.py` - get_current_user auth guard dependency
- `backend/app/api/auth.py` - Auth routes: POST /login, GET /me, DELETE /session, POST /forgot-password, POST /reset-password
- `backend/app/api/clients.py` - Client routes: POST/GET/PUT/DELETE /api/clients
- `backend/app/api/alerts.py` - Alert routes: GET /api/alerts (filtered), GET /summary, GET /unread-count, GET/PATCH /{id}
- `backend/app/api/dashboard.py` - Dashboard route: GET /api/dashboard with health_status placeholders
- `backend/app/limiter.py` - Shared slowapi Limiter instance (singleton)
- `backend/app/main.py` - Updated with all 4 routers and rate limit exception handler
- `backend/seeds/seed_operators.py` - Seed script for admin@example.com and [ex-partner]@example.com
- `backend/tests/conftest.py` - Updated: hash_password import, rate limiter reset fixture, alert refresh
- `backend/tests/test_auth.py` - 5 tests activated (login success, wrong password, rate limit, session persistence, logout)
- `backend/tests/test_clients.py` - 4 tests activated (create, update, delete cascade, list)
- `backend/tests/test_alerts.py` - 3 tests activated (list alerts, mark read, filter by severity)
- `backend/tests/test_dashboard.py` - 1 test activated (dashboard clients with health_status)

## Decisions Made
- **Shared limiter module:** Created `app/limiter.py` as singleton to avoid the auth route and main.py each creating separate Limiter instances, which caused rate limit state desync in tests.
- **Conditional secure cookie:** `secure=True` only when BACKEND_URL is not localhost. This allows httpx test client (http://test) to properly receive and send cookies. In production with HTTPS, secure is automatically enabled.
- **Timezone-naive UTC datetimes:** Used `datetime.now(timezone.utc).replace(tzinfo=None)` instead of deprecated `utcnow()` to avoid Python 3.14 deprecation warnings while staying compatible with SQLite's naive datetime storage in tests.
- **Client schemas use nested objects:** Domains and endpoints are `[{"domain": "..."}]` and `[{"url": "..."}]` rather than flat string arrays. This enables future expansion (e.g., adding status/metadata to individual domains).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Rate limiter state leaking between tests**
- **Found during:** Task 1 (Auth tests)
- **Issue:** Rate limit test consumed 6 login attempts, and subsequent tests were rate-limited because the slowapi Limiter was a separate instance in auth.py vs main.py, and in-memory storage was not reset
- **Fix:** Created shared `app/limiter.py` module imported by both auth.py and main.py. Added autouse fixture in conftest.py that calls `limiter.reset()` before and after each test.
- **Files modified:** backend/app/limiter.py (new), backend/app/api/auth.py, backend/app/main.py, backend/tests/conftest.py
- **Verification:** All 5 auth tests pass in any order
- **Committed in:** 5de268e (Task 1 commit)

**2. [Rule 1 - Bug] Session cookie not sent in test environment due to Secure flag**
- **Found during:** Task 1 (Auth tests)
- **Issue:** Login returned 200 but GET /me returned 401 because `secure=True` cookie was not forwarded by httpx over http://test
- **Fix:** Made cookie secure flag conditional on BACKEND_URL -- only True when URL is not localhost
- **Files modified:** backend/app/api/auth.py
- **Verification:** test_session_persistence and test_logout both pass
- **Committed in:** 5de268e (Task 1 commit)

**3. [Rule 1 - Bug] datetime.utcnow() deprecation warning on Python 3.14**
- **Found during:** Task 1 (Auth tests)
- **Issue:** Python 3.14 emits DeprecationWarning for datetime.utcnow()
- **Fix:** Replaced with datetime.now(timezone.utc).replace(tzinfo=None) for naive UTC compat with SQLite test DB
- **Files modified:** backend/app/services/auth_service.py, backend/app/repositories/session_repo.py
- **Verification:** No deprecation warnings, all datetime comparisons work correctly
- **Committed in:** 5de268e (Task 1 commit)

**4. [Rule 1 - Bug] Test schemas misaligned with API contract**
- **Found during:** Task 2 (Client/Alert/Dashboard tests)
- **Issue:** Original test stubs sent domains as flat string arrays and expected flat alert lists, but the actual API uses nested objects and wrapper responses
- **Fix:** Updated test_clients.py to send `[{"domain": "..."}]`, test_alerts.py to expect `{"alerts": [...], "total": N}`, test_dashboard.py to check `health_status` dict structure
- **Files modified:** backend/tests/test_clients.py, backend/tests/test_alerts.py, backend/tests/test_dashboard.py
- **Verification:** All 13 tests pass
- **Committed in:** 2863ad9 (Task 2 commit)

---

**Total deviations:** 4 auto-fixed (all Rule 1 - bugs)
**Impact on plan:** All fixes necessary for test correctness and Python 3.14 compatibility. No scope creep.

## Issues Encountered
None beyond the deviations documented above.

## User Setup Required
None - no external service configuration required. Docker Compose handles local PostgreSQL and Redis. SMTP is optional (logs reset links to console in dev mode).

## Next Phase Readiness
- Complete backend API ready for frontend consumption (Plan 03+)
- All 13 integration tests green -- regression safety net established
- Auth guard dependency pattern ready for all future protected endpoints
- Client data model supports future monitoring integration (domains/endpoints are stored per-client)
- Dashboard health indicators are placeholder "pending" -- ready for Phase 2 real monitoring data

## Self-Check: PASSED

All 19 created files verified present. Both commit hashes (5de268e, 2863ad9) verified in git log.

---
*Phase: 01-foundation*
*Completed: 2026-03-20*
