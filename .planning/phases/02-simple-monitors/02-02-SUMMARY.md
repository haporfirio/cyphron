---
phase: 02-simple-monitors
plan: 02
subsystem: monitoring
tags: [celery, uptime, ssl, whois, dnsbl, httpx, pydnsbl, python-whois]

# Dependency graph
requires:
  - phase: 02-01
    provides: "Celery Beat schedule, monitor_service (should_check_client, create_or_escalate_alert, auto_resolve_alerts), base.py (store_result, get_all_clients_with_relations), database_sync"
provides:
  - "Uptime Celery task: app.monitors.uptime.check_all_endpoints"
  - "SSL Celery task: app.monitors.ssl_monitor.check_all_certificates"
  - "Domain Celery task: app.monitors.domain_monitor.check_all_domains"
  - "Blacklist Celery task: app.monitors.blacklist.check_all_ips"
  - "13 monitor unit tests covering all 4 task modules"
affects: [02-03, 02-04, 02-05]

# Tech tracking
tech-stack:
  added: [python-whois, pydnsbl, aiodns, pycares]
  patterns: [celery-task-per-monitor, per-client-interval-guard, threshold-based-alerting, async-sync-boundary-fallback]

key-files:
  created:
    - backend/app/monitors/uptime.py
    - backend/app/monitors/ssl_monitor.py
    - backend/app/monitors/domain_monitor.py
    - backend/app/monitors/blacklist.py
    - backend/tests/test_monitors.py
  modified: []

key-decisions:
  - "Test assertions use helper function _get_store_result_status() to handle mixed positional/keyword arg patterns across monitor modules"
  - "DNSBLIpChecker must be mocked in integration tests that call check_all_ips() to avoid event loop errors in non-async test context"

patterns-established:
  - "Monitor task pattern: @celery_app.task decorator, get_sync_db context, iterate clients, check per-client guard, iterate targets, check/store/alert per target"
  - "Threshold alerting pattern: sorted array of (days, severity, title, description, action) tuples, break on first match"
  - "Async/sync boundary: try checker.check() synchronously, fallback to asyncio.new_event_loop() on RuntimeError"

requirements-completed: [UPTM-01, UPTM-02, UPTM-03, CERT-01, CERT-02, DOMN-01, DOMN-02, BLST-01, BLST-02]

# Metrics
duration: 5min
completed: 2026-03-21
---

# Phase 02 Plan 02: Monitor Tasks Summary

**4 Celery monitor tasks (uptime HTTP check, SSL cert expiry, domain WHOIS expiry, DNSBL blacklist) with per-client interval guards, threshold-based alerting, and 13 unit tests**

## Performance

- **Duration:** 5 min
- **Started:** 2026-03-21T21:17:06Z
- **Completed:** 2026-03-21T21:22:12Z
- **Tasks:** 2
- **Files modified:** 5

## Accomplishments
- Uptime monitor: HTTP health check with D-15 per-client interval guard, records response_time_ms/status_code, alerts on down/slow, auto-resolves on recovery
- SSL monitor: TLS handshake cert expiry check via stdlib ssl/socket, alerts at 30/14/7 day thresholds with escalation
- Domain monitor: WHOIS lookup with Registro.br (.com.br) fallback regex parsing, alerts at 60/30/14 day thresholds
- Blacklist monitor: 15 curated DNSBL providers via pydnsbl, async/sync boundary handling, per-client D-15 guard, immediate HIGH alert on listing
- All monitors dispatch Telegram notifications automatically via create_or_escalate_alert (ALRT-01)
- 13 unit tests with mocked external dependencies (httpx, ssl, whois, pydnsbl) all passing

## Task Commits

Each task was committed atomically:

1. **Task 1: Uptime and SSL monitor tasks** - `b69a252` (feat)
2. **Task 2: Domain WHOIS and Blacklist DNSBL monitor tasks with tests** - `392cf0f` (feat)

## Files Created/Modified
- `backend/app/monitors/uptime.py` - Uptime HTTP health check Celery task (UPTM-01/02/03)
- `backend/app/monitors/ssl_monitor.py` - SSL certificate expiry check via TLS handshake (CERT-01/02)
- `backend/app/monitors/domain_monitor.py` - Domain WHOIS expiry check with .com.br handling (DOMN-01/02)
- `backend/app/monitors/blacklist.py` - DNSBL blacklist check against 15 providers (BLST-01/02)
- `backend/tests/test_monitors.py` - 13 unit tests for all 4 monitor modules

## Decisions Made
- Test assertions use a helper function `_get_store_result_status()` to handle mixed positional/keyword arg patterns across monitor modules (ssl_monitor/domain_monitor use positional args for store_result, while uptime uses keyword args)
- DNSBLIpChecker class must be mocked in integration tests that call `check_all_ips()` directly, because its constructor calls `asyncio.get_event_loop()` which fails in non-async test context

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Installed missing python-whois and pydnsbl packages**
- **Found during:** Task 2 (domain_monitor.py creation)
- **Issue:** `import whois` failed with ModuleNotFoundError -- packages listed in requirements.txt but not installed
- **Fix:** `pip install python-whois pydnsbl` (also pulled aiodns, pycares transitive deps)
- **Files modified:** None (runtime only)
- **Verification:** All 4 monitors import successfully
- **Committed in:** N/A (pip install, no file changes)

**2. [Rule 1 - Bug] Fixed test assertion pattern for positional args**
- **Found during:** Task 2 (test_monitors.py)
- **Issue:** Tests used `mock_store.call_args[1]["status"]` which assumes keyword args, but ssl_monitor/domain_monitor/blacklist pass status as positional arg
- **Fix:** Created `_get_store_result_status()` helper that checks both positional args[4] and kwargs["status"]
- **Files modified:** backend/tests/test_monitors.py
- **Verification:** All 13 tests pass
- **Committed in:** 392cf0f (Task 2 commit)

**3. [Rule 1 - Bug] Fixed blacklist skip test missing DNSBLIpChecker mock**
- **Found during:** Task 2 (test_monitors.py)
- **Issue:** `test_blacklist_skips_recently_checked_client` failed with RuntimeError because `DNSBLIpChecker()` constructor calls `asyncio.get_event_loop()` before the `should_check_client` guard
- **Fix:** Added `@patch("app.monitors.blacklist.DNSBLIpChecker")` decorator to the test
- **Files modified:** backend/tests/test_monitors.py
- **Verification:** All 13 tests pass including skip test
- **Committed in:** 392cf0f (Task 2 commit)

---

**Total deviations:** 3 auto-fixed (2 bugs, 1 blocking)
**Impact on plan:** All auto-fixes necessary for correctness and test execution. No scope creep.

## Issues Encountered
None beyond the auto-fixed deviations above.

## Known Stubs
None - all 4 monitors are fully implemented with complete alert logic, store_result calls, and auto-resolve behavior.

## User Setup Required
None - no external service configuration required. Monitor tasks run automatically via Celery Beat schedule configured in 02-01.

## Next Phase Readiness
- All 4 monitor Celery tasks are registered and ready for Beat invocation
- Task names match celery_app.py beat_schedule exactly
- Monitors integrate with monitor_service for alerting and Telegram dispatch (ALRT-01)
- Ready for Plan 03 (Telegram notifications) which wires the lazy-imported telegram_service

## Self-Check: PASSED

All 6 files verified present. Both task commits (b69a252, 392cf0f) verified in git log.

---
*Phase: 02-simple-monitors*
*Completed: 2026-03-21*
