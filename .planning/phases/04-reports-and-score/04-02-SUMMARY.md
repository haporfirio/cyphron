---
phase: 04-reports-and-score
plan: 02
subsystem: api, pdf, celery
tags: [fastapi, weasyprint, jinja2, celery, anthropic, pdf, rest-api]

# Dependency graph
requires:
  - phase: 04-reports-and-score
    provides: "Report/SecurityScore models, score_service, chart_service, PDF templates"
  - phase: 03-deep-monitoring
    provides: "Monitor repos (uptime, SSL, domain, blacklist, CVE, logs, CF, AI summary)"
provides:
  - "Report CRUD API (POST, GET, PATCH, DELETE)"
  - "Report preview (HTML) and PDF export endpoints"
  - "Score API (GET latest, POST recalculate)"
  - "Dashboard security_score field per client"
  - "Celery daily score calculation task at 06:30 UTC"
  - "ReportDataService aggregating 30-day monitor data"
  - "ReportService with 11-section generation and AI prefill"
  - "PdfService with Jinja2 HTML rendering and WeasyPrint PDF"
affects: [04-03-PLAN, 04-04-PLAN, 04-05-PLAN, frontend-reports, frontend-scores]

# Tech tracking
tech-stack:
  added: []
  patterns: [report-data-aggregation, ai-prefill-report, asyncio-to-thread-pdf, sync-celery-score-calculation]

key-files:
  created:
    - backend/app/repositories/report_repo.py
    - backend/app/repositories/score_repo.py
    - backend/app/services/report_data_service.py
    - backend/app/services/report_service.py
    - backend/app/services/pdf_service.py
    - backend/app/api/reports.py
    - backend/app/api/scores.py
    - backend/app/monitors/score_calculator.py
    - backend/tests/test_reports.py
    - backend/tests/test_score_calculator.py
  modified:
    - backend/app/api/dashboard.py
    - backend/app/celery_app.py
    - backend/app/main.py

key-decisions:
  - "ReportDataService instantiates all monitor repos internally for single-session coherence"
  - "AI prefill uses claude-3-5-haiku-latest (fast) with 1000 max_tokens per section"
  - "PDF generation runs via asyncio.to_thread() to avoid blocking the event loop"
  - "Score calculator uses sync DB queries matching ai_summary Celery task pattern"

patterns-established:
  - "Report API follows clients.py pattern: Depends(get_db) + Depends(get_current_user)"
  - "PDF export uses StreamingResponse with Content-Disposition attachment header"
  - "Section update via PATCH merges by key, preserving unmodified sections"
  - "Celery score task mirrors ai_summary pattern: get_sync_db, iterate clients, per-client try/except"

requirements-completed: [REPT-01, REPT-02, REPT-03, REPT-04, SCOR-01, SCOR-02]

# Metrics
duration: 6min
completed: 2026-03-23
---

# Phase 4 Plan 2: Backend API Layer Summary

**Report CRUD/PDF/preview API, score API with on-demand recalculation, dashboard score integration, and Celery daily score calculator at 06:30 UTC**

## Performance

- **Duration:** 6 min
- **Started:** 2026-03-23T14:24:26Z
- **Completed:** 2026-03-23T14:30:53Z
- **Tasks:** 2
- **Files modified:** 13

## Accomplishments
- Report API with full CRUD, HTML preview, and PDF export (WeasyPrint via thread pool)
- Score API returning latest score with breakdown and on-demand recalculation endpoint
- Dashboard API extended with security_score per client from ScoreRepository
- Celery Beat task calculating scores for all clients daily at 06:30 UTC
- ReportDataService aggregating data from 7 monitor repositories in a single 30-day window
- ReportService generating 11-section reports with optional AI prefill via Anthropic
- 21 tests across report API and score calculator, all passing

## Task Commits

Each task was committed atomically:

1. **Task 1: Repositories + data aggregation service + AI prefill + PDF service** - `2892a58` (feat)
2. **Task 2: Report API + Score API + Dashboard extension + Celery task** - `f5a4910` (feat)

## Files Created/Modified
- `backend/app/repositories/report_repo.py` - Report CRUD with joinedload client relationship
- `backend/app/repositories/score_repo.py` - SecurityScore get_latest and create
- `backend/app/services/report_data_service.py` - 30-day data aggregation from all monitor repos
- `backend/app/services/report_service.py` - 11-section report generation with AI prefill
- `backend/app/services/pdf_service.py` - Jinja2 HTML rendering + WeasyPrint PDF conversion
- `backend/app/api/reports.py` - REST endpoints: POST, GET, PATCH, DELETE, preview, PDF
- `backend/app/api/scores.py` - REST endpoints: GET latest score, POST recalculate
- `backend/app/api/dashboard.py` - Added security_score field per client
- `backend/app/monitors/score_calculator.py` - Celery task for daily score calculation
- `backend/app/celery_app.py` - Added calculate-scores-daily at 06:30 UTC
- `backend/app/main.py` - Registered reports_router and scores_router
- `backend/tests/test_reports.py` - 14 report API and service tests
- `backend/tests/test_score_calculator.py` - 7 Celery score calculator tests

## Decisions Made
- ReportDataService instantiates all monitor repos internally to maintain single-session coherence across all data collection calls
- AI prefill uses claude-3-5-haiku-latest model for speed (not sonnet) with 1000 max_tokens per section, matching the report service's need for concise section content
- PDF generation runs via asyncio.to_thread() per RESEARCH Pitfall 6 to avoid blocking the FastAPI event loop
- Score calculator follows the same sync DB pattern as ai_summary Celery task (get_sync_db, iterate clients, per-client try/except)
- Section PATCH uses key-based merging: only modified fields are updated, preserving existing section data

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fixed test route path assertions**
- **Found during:** Task 2 (test creation)
- **Issue:** Test assertions checked for "/" but FastAPI router routes include full prefix "/api/reports/"
- **Fix:** Updated test assertions to use full prefixed paths
- **Files modified:** backend/tests/test_reports.py
- **Verification:** All 21 tests pass
- **Committed in:** f5a4910 (part of task commit)

---

**Total deviations:** 1 auto-fixed (1 bug)
**Impact on plan:** Minor test assertion fix. No scope creep.

## Issues Encountered
None beyond the auto-fixed deviation above.

## Known Stubs
None -- all repositories, services, API endpoints, and Celery tasks contain real implementation logic. No placeholder or mock data.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- All backend APIs ready for frontend consumption in Plans 03-05
- POST /api/reports/ generates complete reports with aggregated data
- GET /api/reports/{id}/pdf exports PDF via WeasyPrint
- GET /api/scores/{client_id} returns latest score with category breakdown
- Dashboard API now includes security_score per client
- Celery Beat schedule includes daily score calculation at 06:30 UTC

## Self-Check: PASSED

All 10 created files verified present. Both commit hashes (2892a58, f5a4910) verified in git log. 21/21 tests passing.

---
*Phase: 04-reports-and-score*
*Completed: 2026-03-23*
