---
phase: 02-simple-monitors
plan: 01
subsystem: infra
tags: [celery, redis, sqlalchemy, alembic, telegram, monitoring, alerts]

# Dependency graph
requires:
  - phase: 01-foundation
    provides: "Alert model, Client/Domain/Endpoint models, async DB engine, Redis config, Celery dependency"
provides:
  - "Celery app with 4-task beat schedule (uptime/blacklist/ssl/domain)"
  - "Sync database engine for Celery workers (psycopg driver)"
  - "MonitorResult ORM model for storing check results"
  - "MonitorConfig ORM model for per-client interval settings"
  - "OperatorSettings ORM model for Telegram chat_id per operator"
  - "Monitor service: alert dedup, escalation, auto-resolve, anti-flapping, Telegram dispatch"
  - "Per-client interval guard (should_check_client) for D-15"
  - "Base monitor utilities (store_result, get_all_clients_with_relations)"
  - "Alembic migration 003 creating 3 new tables"
affects: [02-02, 02-03, 02-04, 02-05]

# Tech tracking
tech-stack:
  added: [psycopg, pydnsbl, python-whois]
  patterns: [sync-db-session-for-celery, per-client-interval-guard, lazy-telegram-import, alert-lifecycle-service]

key-files:
  created:
    - backend/app/celery_app.py
    - backend/app/database_sync.py
    - backend/app/models/monitor_result.py
    - backend/app/models/monitor_config.py
    - backend/app/models/operator_settings.py
    - backend/app/services/monitor_service.py
    - backend/app/monitors/__init__.py
    - backend/app/monitors/base.py
    - backend/alembic/versions/003_monitor_models.py
    - backend/tests/test_monitor_service.py
  modified:
    - backend/app/models/__init__.py
    - backend/app/config.py
    - backend/requirements.txt

key-decisions:
  - "Sync psycopg driver for Celery workers (convert asyncpg URL to psycopg at runtime)"
  - "Beat fires at fastest interval, should_check_client() skips clients checked too recently (D-15)"
  - "Lazy import of telegram_service in _dispatch_telegram to avoid circular imports (Plan 03 dependency)"
  - "ESCALATION_MINUTES=10 for HIGH->CRITICAL promotion (D-01 Claude discretion)"
  - "FLAPPING_THRESHOLD=3 failures in 10-minute window for anti-flapping (D-03)"

patterns-established:
  - "sync-db-session: Celery tasks use SyncSessionLocal from database_sync.py (not async)"
  - "per-client-interval-guard: Monitor tasks call should_check_client() before checking each client"
  - "alert-lifecycle: create_or_escalate_alert() handles dedup/escalation/flapping, auto_resolve_alerts() handles recovery"
  - "lazy-telegram-import: _dispatch_telegram uses try/except ImportError for telegram_service (not yet built)"
  - "store_result: All monitors use base.store_result() to persist MonitorResult records"

requirements-completed: [UPTM-01, UPTM-02, UPTM-03]

# Metrics
duration: 4min
completed: 2026-03-21
---

# Phase 02 Plan 01: Monitor Infrastructure Summary

**Celery app with 4-task beat schedule, sync DB engine, 3 new ORM models, alert lifecycle service with dedup/escalation/auto-resolve/anti-flapping/Telegram dispatch, and 18 passing unit tests**

## Performance

- **Duration:** 4 min
- **Started:** 2026-03-21T21:09:57Z
- **Completed:** 2026-03-21T21:14:28Z
- **Tasks:** 2
- **Files modified:** 13

## Accomplishments
- Celery app configured with 4-task beat schedule: uptime every 3min, blacklist every 1h, SSL daily at 03:00 UTC, domain daily at 03:30 UTC
- Sync database engine (psycopg driver) for Celery workers, with context manager for session lifecycle
- 3 new ORM models: MonitorResult (check results), MonitorConfig (per-client intervals + muting), OperatorSettings (Telegram chat_id)
- Monitor service implementing all alert lifecycle behaviors: deduplication, escalation D-01, auto-resolve D-02, anti-flapping D-03, per-client interval guard D-15, Telegram dispatch ALRT-01
- 18 unit tests all passing covering every alert lifecycle function

## Task Commits

Each task was committed atomically:

1. **Task 1: New ORM models, Alembic migration, Celery app, and sync DB engine** - `e17c8f4` (feat)
2. **Task 2: Monitor service with alert lifecycle, per-client interval guards, and Telegram dispatch** - `28ddff6` (feat)

## Files Created/Modified
- `backend/app/celery_app.py` - Celery app instance with beat_schedule for 4 monitor tasks
- `backend/app/database_sync.py` - Sync SQLAlchemy engine/session for Celery workers
- `backend/app/models/monitor_result.py` - MonitorResult ORM model (check results storage)
- `backend/app/models/monitor_config.py` - MonitorConfig ORM model (per-client intervals, D-14/D-15)
- `backend/app/models/operator_settings.py` - OperatorSettings ORM model (Telegram chat_id, D-10)
- `backend/app/models/__init__.py` - Added new model imports and __all__ exports
- `backend/app/config.py` - Added TELEGRAM_BOT_TOKEN setting
- `backend/app/services/monitor_service.py` - Alert lifecycle service (dedup, escalation, auto-resolve, anti-flapping, Telegram)
- `backend/app/monitors/__init__.py` - Monitor tasks package
- `backend/app/monitors/base.py` - Base monitor utilities (store_result, get_all_clients_with_relations)
- `backend/alembic/versions/003_monitor_models.py` - Migration for 3 new tables with indexes
- `backend/requirements.txt` - Added psycopg[binary], pydnsbl, python-whois
- `backend/tests/test_monitor_service.py` - 18 unit tests for monitor service

## Decisions Made
- **Sync psycopg driver for Celery workers:** Convert asyncpg URL to psycopg at runtime via string replace. Celery tasks cannot use async sessions.
- **Beat fires at fastest interval, guard skips per-client:** Rather than dynamic Beat schedules, should_check_client() compares last check time against MonitorConfig interval. Simple and avoids Celery Beat complexity.
- **Lazy import of telegram_service:** _dispatch_telegram uses try/except ImportError since telegram_service is built in Plan 03. Gracefully degrades.
- **ESCALATION_MINUTES=10:** Claude discretion per D-01. 10 minutes balances urgency with avoiding premature escalation.
- **FLAPPING_THRESHOLD=3 in 10min window:** Per D-03. Groups rapid failures into single "instavel" alert with counter.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Installed psycopg dependency for verification**
- **Found during:** Task 1 (verification step)
- **Issue:** psycopg module not installed locally, import verification failed with ModuleNotFoundError
- **Fix:** Ran `pip install "psycopg[binary]>=3.3.3"`
- **Files modified:** None (runtime dependency already declared in requirements.txt)
- **Verification:** All imports succeeded after install
- **Committed in:** N/A (runtime install only)

---

**Total deviations:** 1 auto-fixed (1 blocking)
**Impact on plan:** Trivial -- dependency was already declared in requirements.txt, just needed local install for verification.

## Issues Encountered
None

## Known Stubs
None -- all functions are fully implemented with real logic, no placeholder data.

## User Setup Required
None - no external service configuration required for this infrastructure plan.

## Next Phase Readiness
- Celery app ready for monitor task implementations in Plans 02-05
- sync DB sessions ready for Celery workers
- Monitor service (create_or_escalate_alert, auto_resolve_alerts, should_check_client) ready for all 4 monitor types
- Telegram dispatch will gracefully skip until telegram_service is built in Plan 03
- Alembic migration ready to run (3 new tables: monitor_results, monitor_configs, operator_settings)

## Self-Check: PASSED

- All 10 created files verified present on disk
- Commits e17c8f4 (Task 1) and 28ddff6 (Task 2) verified in git log
- 18/18 unit tests passing
- All plan verification imports successful

---
*Phase: 02-simple-monitors*
*Completed: 2026-03-21*
