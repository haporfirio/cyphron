---
phase: 03-deep-monitoring
plan: 06
subsystem: api-layer
tags: [dashboard-api, cve, logs, cloudflare, ai-summary, frontend-types, api-client]
dependency_graph:
  requires: [03-03, 03-04, 03-05]
  provides: [dashboard-phase3-data, frontend-types-phase3, api-client-phase3]
  affects: [dashboard-ui, expanded-client-view, monitor-grid]
tech_stack:
  added: []
  patterns: [conditional-indicator, lazy-celery-import, paginated-api]
key_files:
  created:
    - frontend/src/components/ui/textarea.tsx
    - frontend/src/components/ui/scroll-area.tsx
    - frontend/src/components/ui/accordion.tsx
    - frontend/src/components/ui/alert.tsx
    - frontend/src/components/ui/progress.tsx
  modified:
    - backend/app/api/dashboard.py
    - backend/app/api/monitors.py
    - backend/app/api/clients.py
    - backend/app/repositories/log_repo.py
    - frontend/src/types/index.ts
    - frontend/src/api/monitors.ts
    - frontend/src/api/clients.ts
decisions:
  - "Logs indicator returns None when client has no api_key (per UI-SPEC conditional display)"
  - "API functions placed in existing frontend/src/api/ modules following project convention (not frontend/src/lib/api.ts)"
  - "Lazy imports for Celery tasks in API endpoints to avoid circular import issues"
metrics:
  duration: 5min
  completed: "2026-03-23"
---

# Phase 03 Plan 06: API Layer + Frontend Types Summary

Extended dashboard API with live CVE/log/Cloudflare/AI data, added Phase 3 API endpoints, and updated frontend TypeScript contracts.

## What Was Done

### Task 1: Extend Dashboard API + add CVE/Log/CF/AI API endpoints (4628081)

**Dashboard API changes:**
- Replaced hardcoded CVE `"Aguardando"` with live `_cve_indicator()` function using CveRepository severity counts
- Added `_logs_indicator()` function with conditional display (only for clients with api_key)
- Dashboard response now includes `cve_data`, `log_data`, `cloudflare_data`, `ai_summary` per client
- `Logs` key added conditionally to `health_status` when client has api_key

**New monitor API endpoints:**
- `POST /api/monitors/cve/scan/{client_id}` - trigger manual CVE scan via Celery
- `GET /api/monitors/cve/{client_id}` - get CVE findings, technologies, summary
- `POST /api/monitors/ai/summary/{client_id}` - trigger daily summary generation
- `POST /api/monitors/ai/summary/alert/{alert_id}` - trigger alert-specific AI summary
- `GET /api/monitors/logs/{client_id}/detections` - paginated log detections (hours/offset/limit params)

**New client API endpoints:**
- `POST /api/clients/{client_id}/api-key` - generate new API key (secrets.token_hex(32))
- `POST /api/clients/{client_id}/api-key/regenerate` - regenerate existing API key
- `POST /api/clients/{client_id}/cloudflare/validate` - validate CF token via cloudflare_service
- `DELETE /api/clients/{client_id}/cloudflare` - remove CF token
- `PUT /api/clients/{client_id}/countries` - update expected_countries list

**Log repository additions:**
- `get_volume_sparkline()` - 24h log volume in 5-min buckets for sparkline
- `get_detection_summary()` - detection counts by type
- `get_detections_paginated()` - paginated detections with total count
- `get_detection_count_by_severity()` - severity-based counts for indicator

### Task 2: Frontend types, API client, and shadcn components (eba2b0f)

**New TypeScript interfaces:**
- `CveFinding`, `DetectedTechnology` for CVE data
- `LogDetection`, `LogVolumePoint` for log data
- `CloudflareData` (waf/ddos/bots/bandwidth) for Cloudflare data
- `AiSummaryData` for AI summary data
- Extended `DashboardClient` with `cve_data`, `log_data`, `cloudflare_data`, `ai_summary`, `Logs` indicator

**New API client functions (in existing api/ modules):**
- monitors.ts: `triggerCveScan`, `getCveFindings`, `triggerAiSummary`, `triggerAlertAiSummary`, `getLogDetections`
- clients.ts: `generateApiKey`, `regenerateApiKey`, `validateCfToken`, `removeCfToken`, `updateExpectedCountries`

**shadcn components installed:** textarea, scroll-area, accordion, alert, progress

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Added missing log_repo methods**
- **Found during:** Task 1
- **Issue:** LogRepository lacked volume_sparkline, detection_summary, paginated detections, and severity count methods needed for dashboard data
- **Fix:** Added `get_volume_sparkline`, `get_detection_summary`, `get_detections_paginated`, `get_detection_count_by_severity` methods
- **Files modified:** backend/app/repositories/log_repo.py
- **Commit:** 4628081

**2. [Rule 2 - Convention] API functions placed in existing api/ modules**
- **Found during:** Task 2
- **Issue:** Plan specified `frontend/src/lib/api.ts` but project uses `frontend/src/api/` directory with per-domain modules
- **Fix:** Added functions to `frontend/src/api/monitors.ts` and `frontend/src/api/clients.ts` following existing convention
- **Files modified:** frontend/src/api/monitors.ts, frontend/src/api/clients.ts
- **Commit:** eba2b0f

## Known Stubs

None - all data flows are wired to live repositories. UI rendering will be built in Plan 03-09.

## Verification

- Backend imports verified: all three routers import successfully
- TypeScript compiles clean (`npx tsc --noEmit` = zero errors)
- CVE hardcoded "Aguardando" confirmed removed from dashboard.py

## Self-Check: PASSED
