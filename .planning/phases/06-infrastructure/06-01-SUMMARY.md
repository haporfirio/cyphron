---
phase: 06-infrastructure
plan: 01
subsystem: infra
tags: [sqlalchemy, pool-recycle, supabase, cloudflare, rate-limiting, docker, alembic, entrypoint]

# Dependency graph
requires:
  - phase: 01-foundation
    provides: "database.py async engine, database_sync.py sync engine, limiter.py rate limiting, Dockerfile"
  - phase: 05-security-hardening
    provides: "PyJWT RS256 migration, security headers middleware pattern"
provides:
  - "pool_recycle=1800 on async and sync database engines for Supabase WAN stability"
  - "CF-Connecting-IP rate limiter key function for Cloudflare Tunnel"
  - "entrypoint.sh with auto Alembic migration before uvicorn startup"
  - "Dockerfile using CMD entrypoint.sh (not ENTRYPOINT, allows docker-compose override)"
affects: [06-infrastructure, 07-email, 08-onboarding]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "pool_recycle=1800 on all SQLAlchemy engines for managed DB WAN stability"
    - "CF-Connecting-IP header preferred for rate limiting behind Cloudflare"
    - "entrypoint.sh pattern: migration then exec app server"
    - "CMD (not ENTRYPOINT) in Dockerfile for docker-compose command override compatibility"

key-files:
  created:
    - backend/entrypoint.sh
  modified:
    - backend/app/database.py
    - backend/app/database_sync.py
    - backend/app/limiter.py
    - backend/Dockerfile

key-decisions:
  - "pool_recycle=1800 (30 min) for Supabase WAN connection stability"
  - "CF-Connecting-IP with get_remote_address fallback for dev/prod parity"
  - "CMD (not ENTRYPOINT) so celery workers bypass entrypoint via docker-compose command override"
  - "set -e in entrypoint.sh for fail-fast on migration errors"
  - "exec uvicorn for proper signal handling (PID 1 in container)"

patterns-established:
  - "Database pool_recycle: all engines use pool_recycle=1800 for managed DB connections"
  - "Rate limiter key function: _get_real_ip prefers CF-Connecting-IP, falls back to get_remote_address"
  - "Docker entrypoint: migration + exec app server pattern"

requirements-completed: [INFRA-01, INFRA-02, INFRA-06]

# Metrics
duration: 2min
completed: 2026-03-26
---

# Phase 6 Plan 1: Backend Engine Hardening Summary

**pool_recycle=1800 on both database engines for Supabase WAN stability, CF-Connecting-IP rate limiter, and auto-migration Docker entrypoint**

## Performance

- **Duration:** 2 min
- **Started:** 2026-03-26T23:15:01Z
- **Completed:** 2026-03-26T23:17:17Z
- **Tasks:** 2
- **Files modified:** 5

## Accomplishments
- Both async and sync SQLAlchemy engines now recycle connections every 30 minutes, preventing stale connection errors with Supabase over WAN
- Rate limiter uses real client IP from Cloudflare (CF-Connecting-IP header) with transparent fallback for dev environment
- Backend container automatically runs Alembic migrations before starting uvicorn, eliminating manual migration steps on deploy
- Dockerfile uses CMD (not ENTRYPOINT) allowing docker-compose command override for Celery worker/beat services

## Task Commits

Each task was committed atomically:

1. **Task 1: Add pool_recycle to database engines and update rate limiter key function** - `0708270` (feat)
2. **Task 2: Create entrypoint.sh and update Dockerfile** - `595d915` (feat)

## Files Created/Modified
- `backend/app/database.py` - Added pool_recycle=1800 to async engine for Supabase WAN stability
- `backend/app/database_sync.py` - Added pool_recycle=1800 to sync engine for Celery worker stability
- `backend/app/limiter.py` - Replaced get_remote_address with _get_real_ip using CF-Connecting-IP header
- `backend/entrypoint.sh` - New entrypoint: alembic upgrade head then exec uvicorn
- `backend/Dockerfile` - Updated to use entrypoint.sh CMD, added chmod +x

## Decisions Made
- pool_recycle=1800 (30 min) chosen per Supabase documentation for session pooler WAN connections
- CF-Connecting-IP preferred over X-Forwarded-For because Cloudflare guarantees this header and strips/rewrites it (cannot be forged by clients)
- CMD used instead of ENTRYPOINT so docker-compose `command: celery ...` overrides work correctly for worker/beat services
- `set -e` in entrypoint.sh ensures container fails fast if migrations error (no complex retry logic)
- `exec` replaces shell process with uvicorn for proper signal handling (PID 1)
- `#!/bin/sh` (not bash) since python:3.14-slim image may not have bash

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
None

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Database engines hardened for Supabase WAN connections
- Rate limiter ready for Cloudflare Tunnel deployment
- Docker entrypoint handles migrations automatically
- Ready for Plan 02 (docker-compose.prod.yml, Cloudflare Tunnel, nginx) and Plan 03 (CF Access JWT, Client model migration)

## Self-Check: PASSED

All 6 files verified present. Both task commits (0708270, 595d915) verified in git log.

---
*Phase: 06-infrastructure*
*Completed: 2026-03-26*
