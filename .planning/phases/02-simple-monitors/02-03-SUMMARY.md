---
phase: 02-simple-monitors
plan: 03
subsystem: backend-apis-frontend-types
tags: [dashboard, telegram, monitor-config, settings, types, api]
dependency_graph:
  requires: [02-01]
  provides: [dashboard-live-data, telegram-service, monitor-config-api, settings-api, frontend-types]
  affects: [02-04, 02-05]
tech_stack:
  added: [httpx]
  patterns: [threshold-indicators, sparkline-subsampling, upsert-pattern]
key_files:
  created:
    - backend/app/services/telegram_service.py
    - backend/app/repositories/monitor_repo.py
    - backend/app/schemas/monitor.py
    - backend/app/schemas/settings.py
    - backend/app/api/monitors.py
    - backend/app/api/settings.py
    - frontend/src/api/monitors.ts
    - frontend/src/api/settings.ts
  modified:
    - backend/app/main.py
    - backend/app/api/dashboard.py
    - backend/tests/test_dashboard.py
    - frontend/src/types/index.ts
decisions:
  - "HealthIndicator aliased to MonitorHealthIndicator for Phase 1 backward compat"
  - "CVE indicator hardcoded pending until Phase 3 adds vulnerability scanning"
  - "Domain indicator uses same pattern as SSL but with 60/14 day thresholds"
  - "MonitorConfigResponse uses from_attributes for ORM model validation"
metrics:
  duration: 3min
  completed: "2026-03-21T21:20:10Z"
  tasks_completed: 2
  tasks_total: 2
  files_created: 8
  files_modified: 4
---

# Phase 02 Plan 03: Dashboard APIs, Telegram Service & Frontend Types Summary

Backend APIs for live dashboard data, Telegram notification service, monitor config/settings endpoints, and TypeScript types bridging backend schemas to frontend components.

## One-liner

Live dashboard with threshold-colored health indicators, Telegram DM alerts via httpx, and full monitor config/settings API with mirrored TypeScript types.

## What Was Built

### Telegram Service (backend/app/services/telegram_service.py)
- `format_telegram_message()`: Formats alerts with severity emoji, title, description, action, and dashboard link
- `send_telegram_message()`: Sends via Telegram Bot API using httpx with 10s timeout
- `send_alert_to_operators()`: Iterates eligible operators, only fires for HIGH/CRITICAL severity
- Graceful degradation when TELEGRAM_BOT_TOKEN not configured

### Monitor Repository (backend/app/repositories/monitor_repo.py)
- `get_latest_result()`: Most recent non-error result per client/monitor_type
- `get_uptime_percentage()`: 24h uptime calculation from monitor_results
- `get_sparkline_data()`: Response time series with subsampling to 48 points max
- `get_avg_response_time()`: 24h average for uptime checks
- `get_monitor_config()` / `upsert_monitor_config()`: Per-client interval and mute settings
- `get_operator_settings()` / `upsert_operator_settings()`: Telegram configuration per operator

### Dashboard API (backend/app/api/dashboard.py)
- Replaced Phase 1 HEALTH_INDICATORS placeholder with live computed values
- Threshold rules: Uptime (99/95%), SSL (30/14 days), Domain (60/14 days), Blacklist (binary)
- Each indicator returns status, label, value (human-readable), and details (expanded view)
- Sparkline data array included per client in response
- CVE remains pending (Phase 3)

### Monitor Config API (backend/app/api/monitors.py)
- GET/PUT `/api/monitors/config/{client_id}`: Read and update per-client intervals and telegram_muted
- GET `/api/monitors/sparkline/{client_id}`: 24h response time data points

### Operator Settings API (backend/app/api/settings.py)
- GET/PUT `/api/settings/`: Read and update Telegram chat_id and enabled status
- POST `/api/settings/telegram-test`: Send test message to verify configuration

### Frontend Types (frontend/src/types/index.ts)
- MonitorHealthIndicator with value/details fields (extends Phase 1 HealthIndicator)
- SparklinePoint, MonitorConfig, MonitorConfigUpdate, OperatorSettings, OperatorSettingsUpdate
- DashboardClient updated with sparkline field

### Frontend API Clients
- frontend/src/api/monitors.ts: getMonitorConfig, updateMonitorConfig, getSparklineData
- frontend/src/api/settings.ts: getOperatorSettings, updateOperatorSettings, testTelegram

## Deviations from Plan

None - plan executed exactly as written.

## Decisions Made

1. **HealthIndicator backward compat**: Aliased `HealthIndicator = MonitorHealthIndicator` so Phase 1 components referencing HealthIndicator continue to work without changes.
2. **CVE hardcoded pending**: CVE health indicator returns pending status until Phase 3 adds vulnerability scanning.
3. **from_attributes on schemas**: MonitorConfigResponse and OperatorSettingsResponse use `model_config = {"from_attributes": True}` for direct ORM model validation, matching existing project patterns.

## Verification Results

- All new APIs and services import successfully
- Dashboard test passes (1 passed, 0 failed)
- TypeScript type check passes (no errors)
- Dashboard API no longer contains HEALTH_INDICATORS placeholder

## Commits

| Task | Commit | Description |
|------|--------|-------------|
| 1 | 29fce4c | Telegram service, monitor repo, schemas, and config/settings APIs |
| 2 | a1e778a | Live dashboard data, frontend types, and API client functions |

## Self-Check: PASSED

- All 8 created files exist on disk
- Both commits (29fce4c, a1e778a) found in git log
