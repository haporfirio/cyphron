---
phase: 07-reports
plan: 03
subsystem: celery, automation
tags: [celery-beat, crontab, monthly-report, pdf-generation, email-delivery, async-email]

# Dependency graph
requires:
  - phase: 04-reports-and-score
    provides: PdfService, ReportDataService, Report model, REPORT_SECTIONS
  - phase: 07-reports-plan-02
    provides: send_report_email() async function with PDF attachment
provides:
  - generate_monthly_reports Celery task for automated monthly report generation
  - _run_async_email helper with threading.Thread fallback for nested event loops
  - _collect_sync_report_data sync data collector matching ReportDataService structure
  - Celery Beat schedule entry for 1st of month at 08:00 UTC
affects: [08-client-operations]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Celery task follows score_calculator.py pattern: get_sync_db, iterate clients, per-client try/except"
    - "_run_async_email bridges sync Celery context to async email via asyncio.run() with threading fallback"
    - "getattr() for Phase 6 fields (setup_status, email, email_report_enabled) for cross-worktree compat"

key-files:
  created:
    - backend/app/monitors/report_generator.py
  modified:
    - backend/app/celery_app.py
    - backend/tests/test_reports.py

key-decisions:
  - "hasattr(Client, 'setup_status') check at runtime to gracefully handle Phase 6 field absence"
  - "getattr() for OPERATOR_EMAIL, client.email, client.email_report_enabled for backward compat"
  - "autodiscover_tasks kept as ['app.monitors'] (package-level discovery) instead of per-module list"
  - "Email failure caught and logged as warning, never blocks report generation (Pitfall 5)"

patterns-established:
  - "_run_async_email pattern: asyncio.run() with threading.Thread fallback for gevent/eventlet workers"
  - "Monthly Celery Beat task at 08:00 UTC runs after 06:30 score calculation"

requirements-completed: [RPT-05]

# Metrics
duration: 4min
completed: 2026-03-27
---

# Phase 7 Plan 3: Monthly Report Automation Summary

**Celery Beat monthly task generating published PDF reports for all active clients with email delivery via async bridge pattern**

## Performance

- **Duration:** 4 min
- **Started:** 2026-03-27T04:50:53Z
- **Completed:** 2026-03-27T04:54:53Z
- **Tasks:** 2
- **Files modified:** 3

## Accomplishments
- Celery task generate_monthly_reports processes all active clients with per-client error isolation
- _run_async_email helper bridges sync Celery workers to async email with threading.Thread fallback
- _collect_sync_report_data provides full report data (uptime, SSL, domain, blacklist, CVEs, logs, score trend) via sync queries
- Beat schedule entry fires on 1st of each month at 08:00 UTC (after 06:30 score calculation)
- All 20 tests pass (14 existing + 6 new)

## Task Commits

Each task was committed atomically:

1. **Task 1: Create report_generator.py Celery task** - `4df53dc` (feat)
2. **Task 2: Register in Beat schedule and add tests** - `18c0aaf` (feat)

## Files Created/Modified
- `backend/app/monitors/report_generator.py` - Celery task with generate_monthly_reports, _run_async_email, _collect_sync_report_data
- `backend/app/celery_app.py` - Added generate-monthly-reports Beat schedule entry (crontab day_of_month=1, hour=8)
- `backend/tests/test_reports.py` - Added 6 tests for task registration, schedule, crontab values, autodiscovery, data collector, async helper

## Decisions Made
- Used hasattr(Client, "setup_status") runtime check instead of hardcoded filter, since Phase 6 fields not present in all worktrees -- falls back to processing all clients when field is absent
- Used getattr() for OPERATOR_EMAIL config, client.email, and client.email_report_enabled for safe cross-worktree compatibility
- Kept autodiscover_tasks as package-level ["app.monitors"] rather than expanding to per-module list -- report_generator.py is in the monitors package so it's autodiscovered automatically
- Email send failure logged as warning (never re-raised) per RESEARCH Pitfall 5 -- report generation completes even if email fails

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Adapted for missing Phase 6 Client fields**
- **Found during:** Task 1 (report_generator.py creation)
- **Issue:** Client model in worktree lacks setup_status, email, and email_report_enabled fields (Phase 6 additions)
- **Fix:** Used hasattr(Client, "setup_status") for filter query and getattr() for email/email_report_enabled fields
- **Files modified:** backend/app/monitors/report_generator.py
- **Verification:** Task imports and runs correctly with current Client model
- **Committed in:** 4df53dc (Task 1 commit)

**2. [Rule 3 - Blocking] Adapted for missing OPERATOR_EMAIL config**
- **Found during:** Task 1 (recipient list building)
- **Issue:** Settings class in worktree lacks OPERATOR_EMAIL field (Plan 07-02 addition)
- **Fix:** Used getattr(settings, "OPERATOR_EMAIL", None) with fallback to settings.SMTP_FROM
- **Files modified:** backend/app/monitors/report_generator.py
- **Verification:** Recipient building works with or without OPERATOR_EMAIL field
- **Committed in:** 4df53dc (Task 1 commit)

---

**Total deviations:** 2 auto-fixed (2 blocking)
**Impact on plan:** Both adaptations necessary for cross-worktree compatibility. Functionality identical when Phase 6/07-02 fields are present. No scope creep.

## Issues Encountered
None - all tasks executed smoothly.

## User Setup Required
None - no external service configuration required. Celery Beat automatically includes the monthly task when worker starts.

## Next Phase Readiness
- Monthly automation loop complete: scores calculated daily at 06:30, reports generated monthly at 08:00
- send_report_email integration ready (lazy import handles absence gracefully)
- Frontend "Gerar e Enviar" button (D-13) can be wired in Phase 8

## Self-Check: PASSED

All 3 created/modified files verified on disk. Both task commits (4df53dc, 18c0aaf) verified in git log.

---
*Phase: 07-reports*
*Completed: 2026-03-27*
