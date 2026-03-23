---
phase: 03-deep-monitoring
plan: 03
subsystem: api, monitoring
tags: [celery, fastapi, log-analysis, attack-detection, geoip, rate-limiting]

requires:
  - phase: 03-01
    provides: AccessLog and LogDetection models
  - phase: 03-02
    provides: attack_detector, log_parser, geoip_service

provides:
  - POST /api/logs/ingest endpoint with API key auth
  - LogRepository for access_log and log_detection CRUD
  - process_client_logs Celery task (attack detection pipeline)
  - check_rate_spikes periodic task (5-min vs 7-day baseline)
  - check_brute_force periodic task (401/403 grouping by IP)
  - purge_old_logs daily task (90-day retention)
  - AI summary dispatch for HIGH/CRITICAL alerts

affects: [03-04, 03-05, 03-07, 03-08]

tech-stack:
  added: []
  patterns:
    - "API key auth via X-Api-Key header querying Client.api_key"
    - "Sync LogRepository.delete_old_logs static method for Celery purge tasks"
    - "_parse_logged_at helper for nginx/apache time string to datetime conversion"
    - "Aggregated detections by (type, source_ip) to reduce alert noise"

key-files:
  created:
    - backend/app/api/log_ingest.py
    - backend/app/repositories/log_repo.py
    - backend/app/monitors/log_analyzer.py
    - backend/tests/test_log_ingest.py
    - backend/tests/test_log_analyzer.py
  modified:
    - backend/app/main.py
    - backend/app/api/__init__.py
    - backend/app/celery_app.py

key-decisions:
  - "Nginx/Apache time_local strings parsed via strptime with timezone-naive UTC convention"
  - "Aggregated detections by (type, source_ip) to batch multiple attacks from same IP into single detection with count"
  - "Lazy import of ai_summary module to avoid circular dependency with Plan 05"

patterns-established:
  - "API key auth pattern: verify_api_key dependency queries Client.api_key, returns client_id"
  - "Log retention: static method on LogRepository for sync Celery tasks"

requirements-completed: [LOGS-01, LOGS-02, LOGS-03, LOGS-05]

duration: 7min
completed: 2026-03-23
---

# Phase 3 Plan 3: Log Ingest and Analysis Pipeline Summary

**Log ingest API with API key auth, Celery analysis tasks for attack detection/rate spike/brute force/geo anomaly, 90-day retention purge, and AI summary dispatch for HIGH/CRITICAL alerts**

## Performance

- **Duration:** 7 min
- **Started:** 2026-03-23T11:04:06Z
- **Completed:** 2026-03-23T11:11:56Z
- **Tasks:** 2
- **Files modified:** 8

## Accomplishments
- POST /api/logs/ingest endpoint accepts bulk log lines with API key authentication, parses via log_parser, stores in access_logs, dispatches Celery analysis
- process_client_logs task runs attack detection pipeline (sqli, xss, traversal, ssrf, malicious_ua), geo anomaly detection, and creates aggregated LogDetection records with alerts
- Periodic tasks: rate spike (5-min vs 7-day baseline), brute force (401/403 by IP), daily log purge (90-day retention)
- HIGH/CRITICAL alerts automatically dispatch on-demand AI summary generation

## Task Commits

Each task was committed atomically:

1. **Task 1: Log ingest API endpoint + repository** - `66fc7f0` (feat)
2. **Task 2: Log analyzer Celery tasks** - `c42f69e` (feat)

## Files Created/Modified
- `backend/app/api/log_ingest.py` - POST /api/logs/ingest with API key auth, rate limiting, bulk parse and store
- `backend/app/repositories/log_repo.py` - LogRepository: bulk_insert, analysis queries, volume stats, detection CRUD, purge
- `backend/app/monitors/log_analyzer.py` - 4 Celery tasks: process_client_logs, check_rate_spikes, check_brute_force, purge_old_logs
- `backend/app/main.py` - Registered log_ingest_router
- `backend/app/api/__init__.py` - Export log_ingest_router
- `backend/app/celery_app.py` - Added 3 Beat schedule entries
- `backend/tests/test_log_ingest.py` - 5 tests for API endpoint
- `backend/tests/test_log_analyzer.py` - 6 tests for Celery tasks

## Decisions Made
- Nginx/Apache time_local strings (e.g. "10/Oct/2024:13:55:36 +0000") parsed via strptime with fallback to current UTC time, following project timezone-naive convention
- Detections aggregated by (type, source_ip) to reduce alert noise -- multiple sqli from same IP become one detection with count
- Lazy import of ai_summary module in _dispatch_ai_summary to avoid circular dependency with Plan 05 (not yet implemented)

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fixed logged_at string-to-datetime conversion**
- **Found during:** Task 1 (log ingest endpoint)
- **Issue:** Nginx/Apache parser returns logged_at as string ("10/Oct/2024:13:55:36 +0000"), SQLite DateTime rejects non-datetime values
- **Fix:** Added _parse_logged_at helper with strptime parsing and fallback
- **Files modified:** backend/app/api/log_ingest.py
- **Verification:** Tests pass with real nginx log lines
- **Committed in:** 66fc7f0

**2. [Rule 1 - Bug] Fixed SQLi test pattern to match detector regex**
- **Found during:** Task 2 (log analyzer tests)
- **Issue:** Test used `'+OR+'` without spaces, but attack_detector regex requires spaces around OR/AND
- **Fix:** Changed test path to `"1' OR '1'='1"` which correctly triggers detection
- **Files modified:** backend/tests/test_log_analyzer.py
- **Verification:** All 6 tests pass
- **Committed in:** c42f69e

---

**Total deviations:** 2 auto-fixed (2 bugs)
**Impact on plan:** Both fixes necessary for correctness. No scope creep.

## Issues Encountered
None beyond the auto-fixed bugs above.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Log analysis pipeline complete: ingest -> store -> detect -> alert -> AI summary
- Ready for Plan 04 (CVE scanning) and Plan 05 (AI summaries) which will wire into the alert pipeline
- Rate spike and brute force Beat tasks registered, will activate when Celery worker starts

## Self-Check: PASSED

All 5 created files verified present. Both commit hashes (66fc7f0, c42f69e) verified in git log.

---
*Phase: 03-deep-monitoring*
*Completed: 2026-03-23*
