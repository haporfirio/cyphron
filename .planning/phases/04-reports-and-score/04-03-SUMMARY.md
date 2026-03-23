---
phase: 04-reports-and-score
plan: 03
subsystem: api, backend
tags: [fastapi, matplotlib, lazy-import, sparkline, log-repo, pdf-service]

# Dependency graph
requires:
  - phase: 04-reports-and-score
    provides: "Report/score endpoints, PDF service, chart service, log repository"
provides:
  - "Working /api/reports/ and /api/scores/ routers that load without heavy optional deps"
  - "Volume sparkline with ISO date+time bucketing and 288-slot pre-fill"
  - "Lazy matplotlib/numpy/weasyprint imports preventing router load failure"
affects: [04-reports-and-score, frontend-charts]

# Tech tracking
tech-stack:
  added: []
  patterns: ["Lazy imports for optional heavy dependencies via helper function pattern"]

key-files:
  created:
    - backend/tests/test_log_repo_sparkline.py
  modified:
    - backend/app/services/chart_service.py
    - backend/app/services/pdf_service.py
    - backend/app/repositories/log_repo.py

key-decisions:
  - "Lazy _get_plt() helper returns (plt, patches, np) tuple for chart functions"
  - "pdf_service chart imports moved into render_html() method body"
  - "Sparkline uses 48h test window to validate cross-day bucket distinction"

patterns-established:
  - "Lazy import pattern: heavy optional deps imported inside function/method, not at module level"

requirements-completed: [REPT-01, REPT-03, SCOR-01, SCOR-02]

# Metrics
duration: 5min
completed: 2026-03-23
---

# Phase 04 Plan 03: Gap Closure - Fix Import Chain and Sparkline Bucketing Summary

**Lazy matplotlib/numpy imports unblocking all 9 report/score endpoints, plus ISO date+time sparkline keys with 288-slot pre-fill**

## Performance

- **Duration:** 5 min
- **Started:** 2026-03-23T17:33:42Z
- **Completed:** 2026-03-23T17:39:06Z
- **Tasks:** 2
- **Files modified:** 4

## Accomplishments
- Fixed silent import chain failure: reports and scores routers now load without matplotlib/numpy/weasyprint installed (7 + 2 = 9 routes visible in Swagger)
- Fixed volume sparkline bucketing: changed strftime from '%H:%M' to '%Y-%m-%d %H:%M' preventing cross-day collisions
- Added pre-fill logic producing ~288 zero-count entries for empty time slots in 24h window
- Created 5 new tests validating sparkline date dimension, pre-fill, ISO format, and sorting

## Task Commits

Each task was committed atomically:

1. **Task 1: Fix import chain -- lazy matplotlib/numpy/weasyprint imports** - `62c93ca` (fix)
2. **Task 2 RED: Add failing sparkline tests** - `c5743f0` (test)
3. **Task 2 GREEN: Fix sparkline bucketing + tests pass** - `c42e2c2` (feat)

_Note: Task 2 was TDD with RED (failing test) and GREEN (implementation) commits._

## Files Created/Modified
- `backend/app/services/chart_service.py` - Lazy _get_plt() helper replaces module-level matplotlib/numpy imports
- `backend/app/services/pdf_service.py` - chart_service imports moved from module-level to render_html() method body
- `backend/app/repositories/log_repo.py` - Sparkline bucketing with ISO date+time keys and pre-filled 288 slots
- `backend/tests/test_log_repo_sparkline.py` - 5 tests for sparkline bucketing: date dimension, pre-fill, format, sorting

## Decisions Made
- Used `_get_plt()` helper function that returns `(plt, patches, np)` tuple -- each chart function calls it as first line
- chart_service imports in pdf_service moved into `render_html()` method body (not class-level or module-level)
- Test for cross-day collision uses hours=48 window to ensure both timestamps at same HH:MM on consecutive days fall within the window

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
- Test mocking required MagicMock (not AsyncMock) for the SQLAlchemy result.scalars().all() chain since those are synchronous calls on the result object
- First test for cross-day collision had timestamps outside the 24h window; adjusted to use hours=48 to properly test same-HH:MM-different-day scenario

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- All 9 report/score endpoints now visible in Swagger
- Sparkline returns proper 288-point data for recharts LineChart rendering
- All 235 existing tests continue to pass with 0 regressions
- Ready for UAT re-verification

## Self-Check: PASSED

- All 4 created/modified files exist on disk
- All 3 task commits (62c93ca, c5743f0, c42e2c2) found in git history
- 5/5 new sparkline tests pass
- 235/235 existing tests pass (0 regressions)

---
*Phase: 04-reports-and-score*
*Completed: 2026-03-23*
