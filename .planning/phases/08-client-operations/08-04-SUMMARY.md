---
phase: 08-client-operations
plan: 04
subsystem: testing
tags: [pytest, e2e, asyncio, mock, httpx, celery, openrouter]

# Dependency graph
requires:
  - phase: 08-01
    provides: "Wizard API endpoints (validate-endpoint, activate, extended ClientCreate)"
  - phase: 08-02
    provides: "Alert email service (send_grouped_alert_email, _reformulate_recommendations, _dispatch_alert_email)"
provides:
  - "E2E test suite covering full client lifecycle: onboarding, alert email, report"
  - "Test fixtures: auth_cookies, active_client, alert_factory, mock_openrouter, mock_celery_task"
affects: [verification, regression-testing]

# Tech tracking
tech-stack:
  added: []
  patterns: [patch.object-for-httpx-async-mocking, dispatch-initial-scans-mock-pattern, factory-fixture-pattern]

key-files:
  created:
    - backend/tests/e2e/__init__.py
    - backend/tests/e2e/conftest.py
    - backend/tests/e2e/test_e2e_onboarding.py
    - backend/tests/e2e/test_e2e_alert_email.py
    - backend/tests/e2e/test_e2e_report.py
  modified:
    - backend/app/services/client_service.py

key-decisions:
  - "patch.object on httpx.AsyncClient.get for endpoint validation tests (local import prevents module-level patching)"
  - "_dispatch_initial_scans must be mocked for ALL POST /api/clients/ calls, not just activate"
  - "AlertListResponse wraps alerts in .alerts field -- tests use alerts_data['alerts'] for filtering"

patterns-established:
  - "E2E fixture inheritance: tests/e2e/conftest.py inherits base fixtures from tests/conftest.py"
  - "Factory fixture: alert_factory returns async callable for parameterized alert creation"
  - "Active client fixture: creates+activates client through actual API endpoints with mocked scans"

requirements-completed: [OPS-05]

# Metrics
duration: 5min
completed: 2026-03-27
---

# Phase 08 Plan 04: E2E Test Suite Summary

**14 pytest E2E tests covering full client lifecycle: wizard onboarding, endpoint validation, CRITICAL alert email dispatch with AI reformulation, and report generation**

## Performance

- **Duration:** 5 min
- **Started:** 2026-03-27T19:13:10Z
- **Completed:** 2026-03-27T19:18:20Z
- **Tasks:** 2
- **Files modified:** 6

## Accomplishments
- Created E2E test suite with 14 tests across 3 files covering OPS-01 through OPS-05
- Built reusable fixtures (auth_cookies, active_client, alert_factory, mock_openrouter, mock_celery_task)
- Fixed MissingGreenlet bug in client_service.create_client when wizard fields are set
- All external dependencies (SMTP, OpenRouter AI, Celery broker, httpx) properly mocked

## Task Commits

Each task was committed atomically:

1. **Task 1: Create E2E test fixtures and conftest** - `13e7f2c` (test)
2. **Task 2: Create E2E test files for onboarding, alert email, and report lifecycle** - `d1390da` (test)
3. **Fix: E2E test mocks and MissingGreenlet in client_service** - `ea85cb6` (fix)

## Files Created/Modified
- `backend/tests/e2e/__init__.py` - Test package init
- `backend/tests/e2e/conftest.py` - E2E fixtures: auth_cookies, active_client, alert_factory, mock_email_send, mock_openrouter, mock_celery_task
- `backend/tests/e2e/test_e2e_onboarding.py` - 5 tests: wizard create+activate, endpoint validation (reachable/unreachable), already-active rejection, email toggle persistence
- `backend/tests/e2e/test_e2e_alert_email.py` - 6 tests: CRITICAL dispatch, HIGH non-dispatch, type labels, AI reformulation (fallback + AI), email content
- `backend/tests/e2e/test_e2e_report.py` - 3 tests: full lifecycle (onboard->alert->email->report), report endpoint for active client, pending client status
- `backend/app/services/client_service.py` - Added session.refresh(client) after second commit to prevent MissingGreenlet

## Decisions Made
- patch.object on httpx.AsyncClient.get for endpoint validation (local import prevents module-level patching)
- _dispatch_initial_scans mocked for ALL POST /api/clients/ calls (create and activate), not just activate
- Alerts API returns dict with "alerts" key -- tests unwrap accordingly

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fixed MissingGreenlet in client_service.create_client**
- **Found during:** Task 2 (test_critical_alert_triggers_email)
- **Issue:** When email_alerts_enabled=True, create_client does a second commit but doesn't refresh the client object, causing MissingGreenlet on updated_at serialization
- **Fix:** Added `await self.repo.session.refresh(client)` after second commit
- **Files modified:** backend/app/services/client_service.py
- **Committed in:** ea85cb6

**2. [Rule 1 - Bug] Fixed httpx mock path for endpoint validation tests**
- **Found during:** Task 2 (test_wizard_validates_endpoint)
- **Issue:** Plan used module-level mock path but httpx is imported locally inside the endpoint function
- **Fix:** Used `patch.object(httpx.AsyncClient, "get", fake_get)` for direct method patching
- **Files modified:** backend/tests/e2e/test_e2e_onboarding.py
- **Committed in:** ea85cb6

**3. [Rule 1 - Bug] Fixed _dispatch_initial_scans mock coverage**
- **Found during:** Task 2 (multiple tests failing on Celery import)
- **Issue:** Plan only mocked _dispatch_initial_scans for activate, but create_client also calls it
- **Fix:** Wrapped all POST /api/clients/ calls with the mock
- **Files modified:** backend/tests/e2e/conftest.py, test_e2e_onboarding.py, test_e2e_report.py
- **Committed in:** ea85cb6

**4. [Rule 1 - Bug] Fixed alerts API response format in test_full_lifecycle**
- **Found during:** Task 2 (test_full_lifecycle)
- **Issue:** Test treated alerts API response as flat list, but it returns {alerts: [...], total: N}
- **Fix:** Added dict unwrapping for alerts response
- **Files modified:** backend/tests/e2e/test_e2e_report.py
- **Committed in:** ea85cb6

---

**Total deviations:** 4 auto-fixed (4 bugs)
**Impact on plan:** All auto-fixes necessary for test correctness. The client_service fix also fixes a production bug. No scope creep.

## Issues Encountered
None beyond the auto-fixed deviations.

## User Setup Required
None - no external service configuration required.

## Known Stubs
None - all tests fully implemented with proper assertions.

## Next Phase Readiness
- E2E test suite ready: `pytest tests/e2e/ -v` runs all 14 tests
- Reusable fixtures available for future test expansion
- Full phase 08 testing coverage: OPS-01 through OPS-05

## Self-Check: PASSED

- All 6 files verified present (5 created + 1 modified)
- All 3 commit hashes verified (13e7f2c, d1390da, ea85cb6)
- 14/14 E2E tests pass

---
*Phase: 08-client-operations*
*Completed: 2026-03-27*
