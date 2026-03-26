---
phase: 05-security-hardening
plan: 01
subsystem: security
tags: [pyjwt, security-headers, csp, hsts, config-validation, error-handling, middleware]

# Dependency graph
requires:
  - phase: 04-reports-and-score
    provides: "Complete v1.0 codebase with python-jose JWT and no security headers"
provides:
  - "SecurityHeadersMiddleware with CSP, HSTS, X-Frame-Options, X-Content-Type-Options"
  - "_validate_production_config() startup check for SECRET_KEY and ENCRYPTION_KEY"
  - "PyJWT migration replacing python-jose throughout auth_service"
  - "Generic exception handler suppressing stack traces in production"
  - "ENCRYPTION_KEY config field ready for Plan 03 Fernet encryption"
affects: [05-02, 05-03, 05-04]

# Tech tracking
tech-stack:
  added: [PyJWT]
  removed: [python-jose]
  patterns: [security-headers-middleware, production-config-validation, generic-error-handler]

key-files:
  created:
    - backend/app/middleware/__init__.py
    - backend/app/middleware/security_headers.py
    - backend/tests/test_config_validation.py
    - backend/tests/test_security_headers.py
    - backend/tests/test_error_handling.py
  modified:
    - backend/app/config.py
    - backend/app/main.py
    - backend/app/services/auth_service.py
    - backend/requirements.txt
    - backend/.env.example

key-decisions:
  - "Exception catch in SecurityHeadersMiddleware dispatch (BaseHTTPMiddleware propagates exceptions past exception handler layer)"
  - "Separate CSP policies for prod (strict) and dev (Vite HMR ws://localhost:* compatible)"
  - "HSTS conditionally excluded on localhost to avoid breaking dev browsers"

patterns-established:
  - "is_prod detection: not settings.BACKEND_URL.startswith('http://localhost')"
  - "SecurityHeadersMiddleware catches unhandled exceptions in dispatch to ensure headers on error responses"
  - "_DEFAULT_SECRET_KEYS set for extensible default key detection"

requirements-completed: [HARD-01, HARD-06, HARD-09, HARD-10]

# Metrics
duration: 5min
completed: 2026-03-26
---

# Phase 5 Plan 01: Security Foundation Summary

**Production config validation, CSP/HSTS security headers middleware, PyJWT migration from python-jose, and generic 500 error suppression**

## Performance

- **Duration:** 5 min
- **Started:** 2026-03-26T13:15:26Z
- **Completed:** 2026-03-26T13:21:00Z
- **Tasks:** 3
- **Files modified:** 10

## Accomplishments
- Config validation refuses startup in production with default SECRET_KEY or missing ENCRYPTION_KEY (HARD-06)
- Security headers middleware adds CSP, X-Frame-Options DENY, X-Content-Type-Options nosniff on all responses, HSTS in production only (HARD-01)
- PyJWT replaces abandoned python-jose library with InvalidTokenError replacing JWTError (HARD-09)
- Generic exception handler returns `{"detail": "Internal server error"}` without stack traces for unhandled errors (HARD-10)
- 10 new tests + 5 existing auth tests all pass

## Task Commits

Each task was committed atomically:

1. **Task 1: Config validation, PyJWT migration, and requirements update** - `4d4e2bb` (feat)
2. **Task 2: Security headers middleware and production error handler** - `3aef2f9` (feat)
3. **Task 3: Tests for config validation, headers, JWT, and error handler** - `784a51d` (test)

## Files Created/Modified
- `backend/app/config.py` - Added ENCRYPTION_KEY field, _validate_production_config() startup check
- `backend/app/middleware/__init__.py` - New middleware package
- `backend/app/middleware/security_headers.py` - SecurityHeadersMiddleware with CSP, HSTS, X-Frame-Options, X-Content-Type-Options
- `backend/app/main.py` - Registered SecurityHeadersMiddleware and generic_exception_handler
- `backend/app/services/auth_service.py` - Migrated from python-jose to PyJWT
- `backend/requirements.txt` - Replaced python-jose with PyJWT>=2.12.1
- `backend/.env.example` - Added ENCRYPTION_KEY with generation instructions
- `backend/tests/test_config_validation.py` - 3 tests for HARD-06 config validation
- `backend/tests/test_security_headers.py` - 3 tests for HARD-01 headers
- `backend/tests/test_error_handling.py` - 4 tests for HARD-10 error suppression and HARD-09 PyJWT source check

## Decisions Made
- Exception handling moved into SecurityHeadersMiddleware.dispatch because BaseHTTPMiddleware re-raises exceptions from call_next before they reach app.add_exception_handler(Exception, ...). The middleware now catches exceptions and returns generic 500 with security headers applied.
- Dev CSP includes ws://localhost:* and 'unsafe-inline' for Vite HMR compatibility; prod CSP is strict with only 'unsafe-inline' in style-src for shadcn/Radix.
- HSTS excluded on localhost to avoid browsers caching HSTS for localhost domain.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] BaseHTTPMiddleware exception propagation breaks generic_exception_handler**
- **Found during:** Task 3 (test_unhandled_exception_returns_generic_500 failed)
- **Issue:** BaseHTTPMiddleware.call_next re-raises exceptions upward past the Starlette ExceptionMiddleware layer where app.add_exception_handler registers handlers. Unhandled exceptions in endpoints crash through the security headers middleware instead of being caught by generic_exception_handler.
- **Fix:** Added try/except in SecurityHeadersMiddleware.dispatch to catch exceptions from call_next, log the full traceback server-side, and return JSONResponse with generic 500 + security headers.
- **Files modified:** backend/app/middleware/security_headers.py
- **Verification:** test_unhandled_exception_returns_generic_500 now passes; HTTPException 404 still passes through correctly
- **Committed in:** 784a51d (Task 3 commit)

---

**Total deviations:** 1 auto-fixed (1 bug)
**Impact on plan:** Essential fix for HARD-10 to work with BaseHTTPMiddleware. No scope creep.

## Issues Encountered
None beyond the deviation documented above.

## Known Stubs
None - all functionality is fully wired.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- ENCRYPTION_KEY config field ready for Plan 03 Fernet credential encryption
- Security headers active on all responses for Plans 02-04
- PyJWT in place for any future JWT operations (CF Access validation in Phase 6)

## Self-Check: PASSED

All 10 created/modified files verified present. All 3 task commits verified in git log.

---
*Phase: 05-security-hardening*
*Completed: 2026-03-26*
