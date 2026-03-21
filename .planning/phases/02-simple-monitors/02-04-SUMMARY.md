---
phase: 02-simple-monitors
plan: 04
subsystem: ui
tags: [react, recharts, shadcn, sparkline, dashboard, telegram, settings]

# Dependency graph
requires:
  - phase: 02-03
    provides: "Frontend types (MonitorHealthIndicator, SparklinePoint, MonitorConfig, OperatorSettings), API functions (monitors.ts, settings.ts, dashboard.ts)"
  - phase: 01-04
    provides: "Dashboard layout, ClientRow, ExpandedClientView, StatusIndicator, SeverityBadge, Navbar, App routing"
provides:
  - "MonitorGrid with 2x2 metric blocks and threshold-colored status"
  - "UptimeSparkline with Recharts 24h response time chart"
  - "MonitorConfigSection for per-client interval and Telegram mute settings"
  - "TelegramSettings page for operator Telegram chat ID configuration and test"
  - "Settings page accessible from Navbar dropdown at /configuracoes"
  - "Dashboard auto-refresh every 60 seconds"
affects: [02-05, 03-deep-monitoring]

# Tech tracking
tech-stack:
  added: [recharts, "@radix-ui/react-select", "@radix-ui/react-switch"]
  patterns: [threshold-colored-metric-display, sparkline-chart-integration, collapsible-config-section, navbar-dropdown-menu]

key-files:
  created:
    - frontend/src/components/features/dashboard/UptimeSparkline.tsx
    - frontend/src/components/features/dashboard/MonitorMetric.tsx
    - frontend/src/components/features/dashboard/MonitorGrid.tsx
    - frontend/src/components/features/clients/MonitorConfigSection.tsx
    - frontend/src/components/features/settings/TelegramSettings.tsx
    - frontend/src/pages/SettingsPage.tsx
    - frontend/src/components/ui/select.tsx
    - frontend/src/components/ui/switch.tsx
  modified:
    - frontend/src/components/features/dashboard/ExpandedClientView.tsx
    - frontend/src/components/features/clients/ClientForm.tsx
    - frontend/src/components/layout/Navbar.tsx
    - frontend/src/App.tsx
    - frontend/src/pages/DashboardPage.tsx
    - frontend/src/types/index.ts
    - backend/app/api/dashboard.py

key-decisions:
  - "Added Domain key to backend health_status -- _domain_indicator function existed but was not wired"
  - "Domain type added to DashboardClient.health_status alongside existing CVE (pending)"
  - "MonitorConfigSection placed outside form submit to avoid nesting forms"

patterns-established:
  - "MonitorMetric: reusable metric card with icon, status color, primary value, secondary text, and optional children slot"
  - "Threshold color map: ok=#22c55e, warn=#f59e0b, crit=#ef4444, pending=#64748b across all monitor UI"
  - "Collapsible config sections use Radix Collapsible with ChevronDown rotation animation"
  - "Navbar dropdown pattern with DropdownMenu for operator actions"

requirements-completed: [UPTM-02, UPTM-03, CERT-01, CERT-02, DOMN-01, DOMN-02, BLST-01, BLST-02, ALRT-01]

# Metrics
duration: 4min
completed: 2026-03-21
---

# Phase 02 Plan 04: Frontend Dashboard Monitor Grid, Config Sections, and Telegram Settings Summary

**Live dashboard with Recharts sparkline, threshold-colored 2x2 monitor grid, per-client monitoring config, and Telegram settings page with navbar dropdown**

## Performance

- **Duration:** 4 min
- **Started:** 2026-03-21T21:25:04Z
- **Completed:** 2026-03-21T21:29:32Z
- **Tasks:** 2
- **Files modified:** 17

## Accomplishments
- Dashboard expanded view now shows 2x2 MonitorGrid with Uptime (sparkline), SSL, Domain, and Blacklist metric blocks with threshold-colored status
- Client edit page includes collapsible Monitoring Config section with uptime/blacklist interval dropdowns and Telegram mute toggle
- Settings page at /configuracoes with Telegram Chat ID input, enable/disable toggle, and test message button
- Navbar updated with operator dropdown menu containing Configuracoes and Sair items
- Dashboard auto-refreshes every 60 seconds via react-query refetchInterval

## Task Commits

Each task was committed atomically:

1. **Task 1: Dashboard components -- UptimeSparkline, MonitorMetric, MonitorGrid, updated ExpandedClientView and DashboardPage** - `12e194f` (feat)
2. **Task 2: MonitorConfigSection, TelegramSettings page, Navbar dropdown, and routing** - `faeb29b` (feat)

## Files Created/Modified
- `frontend/src/components/features/dashboard/UptimeSparkline.tsx` - Recharts sparkline for 24h response time with empty state
- `frontend/src/components/features/dashboard/MonitorMetric.tsx` - Reusable metric block with icon, threshold color, value, secondary text, children slot
- `frontend/src/components/features/dashboard/MonitorGrid.tsx` - 2x2 grid rendering Uptime, SSL, Domain, Blacklist with secondary detail text
- `frontend/src/components/features/dashboard/ExpandedClientView.tsx` - Replaced old StatusIndicator grid with MonitorGrid
- `frontend/src/components/features/clients/MonitorConfigSection.tsx` - Collapsible config with uptime/blacklist intervals and Telegram mute
- `frontend/src/components/features/settings/TelegramSettings.tsx` - Telegram chat ID input, enable toggle, save and test buttons
- `frontend/src/pages/SettingsPage.tsx` - Settings page container at /configuracoes
- `frontend/src/pages/DashboardPage.tsx` - Added refetchInterval: 60_000 for auto-refresh
- `frontend/src/components/layout/Navbar.tsx` - Replaced user name + Sair button with DropdownMenu
- `frontend/src/App.tsx` - Added /configuracoes route
- `frontend/src/components/features/clients/ClientForm.tsx` - Added MonitorConfigSection in edit mode
- `frontend/src/types/index.ts` - Added Domain key to DashboardClient.health_status
- `frontend/src/components/ui/select.tsx` - shadcn Select component (new)
- `frontend/src/components/ui/switch.tsx` - shadcn Switch component (new)
- `frontend/package.json` - Added recharts dependency
- `backend/app/api/dashboard.py` - Wired Domain indicator into health_status response

## Decisions Made
- Added Domain key to backend health_status response: `_domain_indicator` function and `domain_result` fetch already existed in dashboard.py but were not wired into the response dict. This was a bug (Rule 1) -- the function was written in Plan 02 but the health_status dict only had CVE placeholder. Now both Domain and CVE exist as separate keys.
- MonitorConfigSection placed after the form actions (submit/cancel) but still inside the `<form>` element since it manages its own mutations independently and does not interfere with form submission.
- Used `useEffect` to sync local state with fetched config data in both MonitorConfigSection and TelegramSettings to avoid stale initial values.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Wired Domain indicator into backend health_status**
- **Found during:** Task 1 (MonitorGrid implementation)
- **Issue:** Backend dashboard.py fetched `domain_result` and had `_domain_indicator()` function but never included Domain key in health_status response. Only CVE (always pending) was in the slot where Domain should be.
- **Fix:** Added `"Domain": _domain_indicator(domain_result)` to health_status dict, added Domain to DashboardClient TypeScript type.
- **Files modified:** backend/app/api/dashboard.py, frontend/src/types/index.ts
- **Verification:** TypeScript compilation passes, build succeeds
- **Committed in:** 12e194f (Task 1 commit)

---

**Total deviations:** 1 auto-fixed (1 bug fix)
**Impact on plan:** Essential fix -- without Domain key in backend response, the MonitorGrid Domain block would always show "pending". No scope creep.

## Issues Encountered
None

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- All Phase 2 frontend UI is complete (dashboard, config, settings, routing)
- Plan 05 (integration testing) can proceed with full frontend + backend integration
- Telegram settings are wired to API endpoints from Plan 03 -- full end-to-end Telegram flow ready for testing

## Self-Check: PASSED

- All 7 key files: FOUND
- Commit 12e194f (Task 1): FOUND
- Commit faeb29b (Task 2): FOUND
- TypeScript compilation: PASSED (zero errors)
- Frontend build: PASSED

---
*Phase: 02-simple-monitors*
*Completed: 2026-03-21*
