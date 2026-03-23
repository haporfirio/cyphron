---
phase: 03-deep-monitoring
plan: 04
subsystem: monitoring
tags: [fingerprinting, cve, nvd, vulnerability-scanning, celery, httpx, nvdlib]

requires:
  - phase: 03-01
    provides: Technology and CveFinding database models
  - phase: 02-01
    provides: Celery infrastructure, monitor base utilities, alert pipeline

provides:
  - Technology fingerprinting service (HTTP headers, HTML meta, JS detection, path probing)
  - NVD CVE lookup service via nvdlib
  - CveRepository for async DB operations on technologies and CVE findings
  - CVE scanner Celery task with weekly Beat schedule and manual trigger
  - Alert generation for HIGH/CRITICAL CVEs

affects: [03-05, 03-06, 03-07, 04-reports]

tech-stack:
  added: [nvdlib, httpx-sync]
  patterns: [sync-db-upsert-in-celery, fingerprint-then-scan-pipeline]

key-files:
  created:
    - backend/app/services/fingerprint_service.py
    - backend/app/services/cve_service.py
    - backend/app/repositories/cve_repo.py
    - backend/app/monitors/cve_scanner.py
    - backend/tests/test_fingerprint_service.py
    - backend/tests/test_cve_scanner.py
  modified:
    - backend/app/celery_app.py

key-decisions:
  - "Sync httpx in fingerprint_service for Celery worker compatibility (not async)"
  - "Sync DB upsert helpers in cve_scanner.py (duplicate of async repo pattern) for Celery context"
  - "Source priority for dedup: header > html_meta > js_detection > path_probe"
  - "NVD rate limiting: 0.6s with API key, 6s without"

patterns-established:
  - "Fingerprint-then-scan pipeline: detect techs first, then lookup CVEs per tech"
  - "Sync upsert pattern for Celery tasks: check existence, update or insert"

requirements-completed: [TECH-01, TECH-02, VULN-01, VULN-02, VULN-03]

duration: 5min
completed: 2026-03-23
---

# Phase 3 Plan 4: Technology Fingerprinting & CVE Scanning Summary

**Active technology fingerprinting via HTTP probing + NVD CVE lookup pipeline with weekly Celery schedule and HIGH/CRITICAL alert generation**

## Performance

- **Duration:** 5 min
- **Started:** 2026-03-23T10:23:54Z
- **Completed:** 2026-03-23T10:29:19Z
- **Tasks:** 2
- **Files modified:** 7

## Accomplishments
- Fingerprint service detects technologies from HTTP headers, HTML meta tags, JS library references, and known CMS paths
- CVE service queries NVD API via nvdlib with proper rate limiting and CVSS severity classification
- CveRepository provides async DB operations for technologies and CVE findings (upsert, query, summary)
- CVE scanner Celery task orchestrates full pipeline: fingerprint all domains -> NVD lookup -> store results -> alert on HIGH/CRITICAL
- Weekly Beat schedule (Monday 4am UTC) + manual single-client trigger task
- 22 passing tests covering fingerprint detection, scanner flow, alert logic, and edge cases

## Task Commits

Each task was committed atomically:

1. **Task 1: Fingerprint service + CVE service + repository** - `8921e08` (feat)
2. **Task 2: CVE scanner Celery task + Beat schedule** - `977708a` (feat)

## Files Created/Modified
- `backend/app/services/fingerprint_service.py` - Active technology fingerprinting via HTTP probing (headers, meta, JS, paths)
- `backend/app/services/cve_service.py` - NVD API wrapper for CVE lookups with CVSS severity classification
- `backend/app/repositories/cve_repo.py` - Async repository for Technology and CveFinding DB operations
- `backend/app/monitors/cve_scanner.py` - Celery task: fingerprint + CVE scan + alert pipeline
- `backend/app/celery_app.py` - Added weekly CVE scan Beat schedule entry
- `backend/tests/test_fingerprint_service.py` - 16 tests for fingerprint detection
- `backend/tests/test_cve_scanner.py` - 6 tests for scanner flow and alert logic

## Decisions Made
- Used sync httpx (not async) in fingerprint_service.py for Celery worker compatibility
- Created sync upsert helpers in cve_scanner.py rather than using async CveRepository (Celery uses sync DB sessions)
- Source priority for deduplication: header > html_meta > js_detection > path_probe (higher confidence sources win)
- NVD rate limiting: 0.6s delay with API key, 6.0s without (per NVD guidelines)
- MagicMock `.name` attribute requires post-creation assignment (special kwarg in unittest.mock)

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] MagicMock `.name` attribute in tests**
- **Found during:** Task 2 (CVE scanner tests)
- **Issue:** `MagicMock(name="WordPress")` sets the mock's display name, not a `.name` attribute. This caused technology iteration to silently skip all techs.
- **Fix:** Set `.name` attribute after MagicMock creation: `mock_tech_wp.name = "WordPress"`
- **Files modified:** backend/tests/test_cve_scanner.py
- **Verification:** All 6 tests pass including alert count assertion
- **Committed in:** 977708a (Task 2 commit)

---

**Total deviations:** 1 auto-fixed (1 bug)
**Impact on plan:** Test-only fix. No scope creep.

## Issues Encountered
None beyond the MagicMock name issue documented above.

## User Setup Required
None - NVD_API_KEY is optional (works without key at slower rate). Already defined in backend/app/config.py.

## Next Phase Readiness
- Fingerprint + CVE pipeline complete, ready for frontend CVE display (Plan 05+)
- CveRepository.get_cve_summary() ready for dashboard health indicator integration
- scan_single_client task available for API endpoint integration

## Self-Check: PASSED

All 6 created files verified present. Both commit hashes (8921e08, 977708a) found in git log.

---
*Phase: 03-deep-monitoring*
*Completed: 2026-03-23*
