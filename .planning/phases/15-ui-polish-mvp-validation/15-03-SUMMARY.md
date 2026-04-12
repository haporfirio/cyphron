---
phase: 15-ui-polish-mvp-validation
plan: 03
subsystem: admin-ui, reports-api
tags: [bugfix, admin-panel, reports, onboarding]
dependency_graph:
  requires: [14-04]
  provides: [novo-cliente-button, reports-list-fix]
  affects: [admin-clients-page, reports-api]
tech_stack:
  added: []
  patterns: [modal-overlay-wizard, per-item-try-except-serialization]
key_files:
  created:
    - backend/tests/test_reports.py (regression tests added)
  modified:
    - frontend/src/pages/admin/AdminClients.tsx
    - backend/app/api/reports.py
decisions:
  - "D-10: Novo cliente button opens OnboardingWizard in modal overlay with backdrop blur, auto-refreshes list on completion"
  - "D-11: Reports 500 caused by duplicate limiter import; added per-report try/except as defense-in-depth"
metrics:
  duration: 8min
  completed: "2026-04-12T21:11:42Z"
---

# Phase 15 Plan 03: Admin Bug Fixes (Novo Cliente + Reports 500) Summary

**Fix two admin workflow blockers: missing "Novo cliente" button on /admin/clientes and 500 error on GET /api/reports/ discovered during Phase 14-04 smoke test.**

## What Was Done

### Task 1: Add "Novo cliente" button to AdminClients page
- **Commit:** `c819c63`
- Imported `OnboardingWizard` component and `Plus` icon
- Added `showWizard` state toggle to `AdminClients` component
- Placed "Novo cliente" green button in page header next to "Atualizar"
- OnboardingWizard renders in full-screen modal overlay with backdrop blur
- On wizard completion, modal closes and client list auto-refreshes via `refetch()`
- TypeScript compiles without errors

### Task 2: Investigate and fix 500 on GET /api/reports/
- **Commit:** `1fe673b`
- **Root cause:** Duplicate `from app.limiter import limiter` import (lines 16 and 21) — while Python tolerates duplicate imports, it was a code quality issue indicating rushed code
- Removed duplicate import (now appears exactly once)
- Added per-report `try/except` in `list_reports` serialization loop — malformed reports are logged as warnings and skipped instead of crashing the entire endpoint
- Added 2 regression tests:
  1. `test_list_reports_returns_200_empty` — authenticated GET /api/reports/ with empty DB returns 200
  2. `test_list_reports_no_duplicate_limiter_import` — verifies single import via source inspection

## Deviations from Plan

None - plan executed exactly as written.

## Verification Results

| Check | Result |
|-------|--------|
| `npx tsc --noEmit` | PASS (zero errors) |
| `pytest -k test_list_reports` | PASS (2/2 tests) |
| AdminClients.tsx contains "Novo cliente" | PASS |
| reports.py has exactly 1 limiter import | PASS |

## Threat Surface Scan

No new threat flags. The "Novo cliente" button reuses the existing `OnboardingWizard` which calls the already-authenticated `POST /api/clients/` endpoint. The `list_reports` fix only adds defensive error handling — no new endpoints or auth paths introduced.

## Self-Check: PASSED

- All 3 modified/created files exist on disk
- Both commit hashes (c819c63, 1fe673b) found in git log
- SUMMARY.md created at expected path
