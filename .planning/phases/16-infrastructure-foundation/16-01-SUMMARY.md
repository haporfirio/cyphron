---
phase: 16-infrastructure-foundation
plan: 01
subsystem: infra
tags: [docker, fly-io, dockerfile, entrypoint, multi-process, celery, uvicorn, healthcheck]

# Dependency graph
requires: []
provides:
  - "Production Dockerfile with HEALTHCHECK and flexible ENTRYPOINT"
  - "fly.toml with 3 process groups (web, worker, beat) and release_command migrations"
  - "Optimized .dockerignore excluding logs, tests, seeds, debug scripts"
  - "Entrypoint that accepts fly.toml arguments or falls back to dev mode"
affects: [16-02, 16-03, 16-04, deploy]

# Tech tracking
tech-stack:
  added: [fly-io]
  patterns: [multi-process-entrypoint, release-command-migrations]

key-files:
  created: [backend/fly.toml]
  modified: [backend/Dockerfile, backend/entrypoint.sh, backend/.dockerignore]

key-decisions:
  - "ENTRYPOINT instead of CMD for fly.toml argument passing to entrypoint.sh"
  - "Migrations via release_command (runs once) not per-process entrypoint"
  - "Beat process gets 256mb vs 512mb for web/worker (lower resource needs)"
  - "auto_stop_machines=false for web (always-on backend)"
  - "Only non-sensitive vars in fly.toml [env], all secrets via fly secrets set"

patterns-established:
  - "Multi-process pattern: entrypoint.sh with exec $@ for fly.toml commands, fallback for dev"
  - "Fly.io process groups: web (uvicorn), worker (celery worker), beat (celery beat)"

requirements-completed: [BACK-01, BACK-02, BACK-03, BACK-04]

# Metrics
duration: 3min
completed: 2026-04-15
---

# Phase 16 Plan 01: Backend Fly.io Infrastructure Summary

**Production Dockerfile with HEALTHCHECK + flexible entrypoint, fly.toml with 3 process groups (web/worker/beat), and optimized .dockerignore**

## Performance

- **Duration:** 3 min
- **Started:** 2026-04-15T21:49:41Z
- **Completed:** 2026-04-15T21:52:56Z
- **Tasks:** 2
- **Files modified:** 4

## Accomplishments
- Dockerfile adapted with ENTRYPOINT (replaces CMD) and HEALTHCHECK for container health monitoring
- Entrypoint.sh now accepts arguments from fly.toml process commands or falls back to dev behavior (migrations + uvicorn)
- fly.toml created with 3 process groups (web, worker, beat), release_command for one-time migrations, GRU region
- .dockerignore optimized to exclude logs (2.4MB+), tests, seeds, debug scripts, and sensitive files

## Task Commits

Each task was committed atomically:

1. **Task 1: Adaptar Dockerfile e entrypoint.sh para Fly.io multi-process** - `3690bba` (feat)
2. **Task 2: Criar fly.toml e otimizar .dockerignore** - `0eb3892` (feat)

## Files Created/Modified
- `backend/Dockerfile` - Production image with HEALTHCHECK and ENTRYPOINT for multi-process
- `backend/entrypoint.sh` - Flexible entrypoint: exec $@ for fly.toml args, fallback dev mode
- `backend/fly.toml` - Fly.io config: 3 process groups, release_command, GRU region, VM sizing
- `backend/.dockerignore` - Optimized: excludes logs, tests, seeds, debug scripts, .env files

## Decisions Made
- ENTRYPOINT over CMD: fly.toml process commands become entrypoint arguments via exec $@
- release_command for migrations: runs once before deploy, not in every process
- Beat gets 256mb (lightweight scheduler) vs 512mb for web/worker
- auto_stop_machines=false: web backend always available
- Only BACKEND_URL and FRONTEND_URL in fly.toml [env]; all secrets deferred to fly secrets set (Plan 04)

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None

## Threat Surface Scan

No new threat surfaces beyond what the plan's threat model already covers. The fly.toml [env] contains only BACKEND_URL and FRONTEND_URL (non-sensitive). All secrets will be configured via `fly secrets set` in Plan 04.

## User Setup Required

None - no external service configuration required for this plan. Fly.io account setup and secrets configuration happen in Plan 04.

## Next Phase Readiness
- Backend infrastructure files ready for `fly deploy`
- Docker build verified locally (exits 0, entrypoint args work)
- Next: Plan 02 (frontend Vercel config) and Plan 03 (CI/CD pipeline) can proceed in parallel
- Plan 04 will configure secrets via `fly secrets set` before first deploy

## Self-Check: PASSED

- All 4 target files exist (Dockerfile, entrypoint.sh, fly.toml, .dockerignore)
- Commit 3690bba found (Task 1)
- Commit 0eb3892 found (Task 2)
- Docker build exits 0, entrypoint args work

---
*Phase: 16-infrastructure-foundation*
*Completed: 2026-04-15*
