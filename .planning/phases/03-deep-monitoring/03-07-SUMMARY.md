---
phase: 03-deep-monitoring
plan: 07
subsystem: frontend-ui
tags: [client-config, alerts, ai-summary, ui-components]
dependency_graph:
  requires: [03-03, 03-04, 03-05, 03-06]
  provides: [client-config-ui, alert-type-filter, ai-summary-inline]
  affects: [ClientForm, AlertsPage, AlertDetailPage]
tech_stack:
  added: []
  patterns: [apiClient-inline-functions, client-side-filtering, on-demand-mutation]
key_files:
  created:
    - frontend/src/components/features/clients/ApiKeySection.tsx
    - frontend/src/components/features/clients/CountrySelect.tsx
    - frontend/src/components/features/clients/CloudflareTokenSection.tsx
    - frontend/src/components/features/clients/CveScanConfigSection.tsx
    - frontend/src/components/features/alerts/AlertTypeFilter.tsx
    - frontend/src/components/features/alerts/AiSummaryInline.tsx
  modified:
    - frontend/src/components/features/clients/ClientForm.tsx
    - frontend/src/pages/AlertsPage.tsx
    - frontend/src/pages/AlertDetailPage.tsx
    - frontend/src/types/index.ts
decisions:
  - API functions defined inline in component files rather than separate api module (endpoints not yet in Plan 06 api module)
  - Type filter uses client-side filtering with ALERT_TYPE_CATEGORY_MAP for category-to-alert_type mapping
  - CountrySelect uses key reset trick to clear Select after adding a country
  - Client config sections use Record<string, unknown> casts for Phase 3 fields not yet in Client type
metrics:
  duration: 4min
  completed: 2026-03-23T11:20:00Z
---

# Phase 3 Plan 7: Client Config UI + Alert Enhancements Summary

Client config UI for API key/countries/CF token/CVE scan, plus alert type filter and AI summary inline component.

## What Was Built

### Task 1: Client Edit Page Configuration Sections (5befdf2)

Four new configuration sections added below MonitorConfigSection in the client edit form:

1. **ApiKeySection** - Generate/reveal/copy/regenerate API key with setup instructions showing rsyslog/filebeat POST endpoint and X-Api-Key header. Regeneration guarded by Dialog confirmation.

2. **CountrySelect** - Multi-select dropdown with 20 common countries (Portuguese names). Selected countries displayed as Badge pills with X removal button. Empty state explains geo detection is disabled.

3. **CloudflareTokenSection** - Token input with validation spinner, permission hints, connected status badge, and removal confirmation dialog.

4. **CveScanConfigSection** - Read-only scan frequency/last scan/next Monday display with "Forcar Scan Agora" button triggering backend scan.

All sections render only in edit mode (when client.id exists).

### Task 2: Alert Type Filter + AI Summary Inline (24ce673)

1. **AlertTypeFilter** - Dropdown matching severity filter styling. Maps 6 categories (Uptime, SSL, Dominio, Blacklist, CVE, Log Analysis) to specific alert_type values via exported ALERT_TYPE_CATEGORY_MAP.

2. **AiSummaryInline** - On-demand AI summary for log-type and CVE alerts. Shows skeleton loading (3 lines: 100%/80%/60% width), model badge, and timestamp. Only renders for eligible alert types.

3. **AlertsPage** - Type filter integrated alongside severity filter with client-side AND filtering.

4. **AlertDetailPage** - AI summary section inserted between Descricao and Dados Tecnicos. CVE alerts get NVD link, technology badge, and CVSS score badge.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] API functions defined inline instead of imported from api module**
- **Found during:** Task 1
- **Issue:** Plan references generateApiKey, regenerateApiKey etc from api.ts but Plan 06 api module doesn't exist yet in this worktree
- **Fix:** Defined API call functions inline in each component using apiClient directly
- **Files modified:** ApiKeySection.tsx, CloudflareTokenSection.tsx, CveScanConfigSection.tsx, AiSummaryInline.tsx

**2. [Rule 3 - Blocking] AiSummaryData type missing from types/index.ts**
- **Found during:** Task 2
- **Issue:** Plan references AiSummaryData from types but it didn't exist
- **Fix:** Added AiSummaryData interface to types/index.ts
- **Files modified:** frontend/src/types/index.ts

## Known Stubs

- Client type does not yet include `api_key`, `expected_countries`, `cloudflare_token`, or `cve_data` fields -- components use `Record<string, unknown>` casts. Backend schema extension in Plan 03-01/03-02 will provide these fields.
- AlertsPage type filter is client-side only -- backend listAlerts API does not yet accept `alert_type` filter param. Works correctly when alerts arrive from backend with matching alert_type values.

## Self-Check: PASSED

All 6 created files exist. Both task commits (5befdf2, 24ce673) verified in git log.
