---
phase: 14-product-completeness
plan: 03
subsystem: api, ui, admin

tags: [admin, activate, reports, fastapi, react, celery, d13]

# Dependency graph
requires:
  - phase: 12-admin-panel-billing
    provides: AdminLayout, AdminClients table, SubscriptionBadge, SendCheckoutButton
  - phase: 14-product-completeness/01-client-cve-dashboard
    provides: pre-cleaned frontend build baseline (types/index.ts fixes),
      triple-tenant defense pattern
provides:
  - Inline ActivateClientButton in /admin/clientes pending rows
  - D-13 scan dispatch tolerance in /api/clients/{id}/activate
  - ActivateResponse.scans_dispatched + warnings contract
  - ActivateWarning schema (generic "dispatch failed" only)
  - SetupStatusBadge column in admin clients table (Pendente / Ativo)
  - AdminReports page at /admin/relatorios orchestrating 4 orphan report
    components + PreviewDialog
  - /admin/relatorios route + nav item with FileText icon
affects:
  - 14-04-stripe-config (Stripe checkout link buttons sit next to activate)
  - 14-05-consistency-audit (activate endpoint is an audit target)

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Fire-and-forget Celery dispatch wrapped in per-scan try/except that
       never leaks raw exception strings (T-14-03-B mitigation)"
    - "Orchestrator admin page that owns all dialog state + react-query
       mutations for the 4 orphan report components (controlled props)"
    - "SetupStatusBadge + subscription badge dual-column so operator can tell
       Cyphron activation state from Stripe subscription state"

key-files:
  created:
    - backend/tests/test_activate_client_tolerance.py
    - frontend/src/pages/admin/AdminReports.tsx
    - .planning/phases/14-product-completeness/14-03-SUMMARY.md
  modified:
    - backend/app/api/clients.py
    - backend/app/schemas/client.py
    - frontend/src/api/admin.ts
    - frontend/src/pages/admin/AdminClients.tsx
    - frontend/src/layouts/AdminLayout.tsx
    - frontend/src/App.tsx

key-decisions:
  - "Scenario C: the pre-Phase-14 activate endpoint dispatched scans via raw
     .delay() with no try/except, so any broker failure would 500 the
     operator UI. Patched _dispatch_initial_scans to return
     (scans_dispatched, warnings) and catch each Exception individually."
  - "ActivateResponse is extended additively (scans_dispatched + warnings
     default to empty lists) so existing consumers of the endpoint (the
     onboarding wizard) keep working without change."
  - "ActivateWarning.reason is a Pydantic field with default 'dispatch failed'
     and the generic string is the ONLY value ever assigned — raw exception
     strings go to logger.error with exc_info=True and never touch the API
     response (T-14-03-B mitigation)."
  - "Frontend admin.ts (not lib/api/admin.ts) was the real location to extend —
     the plan path was wrong, confirmed by repo layout scan."
  - "AdminReports page is an orchestrator: all dialog state, queries, and
     mutations live in the page; the 4 orphan components stay untouched
     because their controlled prop surface is still correct and they may be
     reused in the future client-facing reports page."
  - "When editing a report, the editor takes over the full admin content
     area instead of stacking below the list — this matches the v1/v2 UX
     and avoids unnecessary scroll depth."
  - "Added a new Setup column to the admin clients table so the operator
     can visually tell pending from active clients without relying on the
     subscription badge (which only reflects Stripe state)."

patterns-established:
  - "Pattern: tolerant fire-and-forget dispatcher. Instead of raising
     on any .delay() failure, group the scans into (name, dispatch_fn)
     tuples and iterate with per-item try/except. Return a (dispatched,
     warnings) tuple so the HTTP handler can shape the response."
  - "Pattern: admin page orchestrator for controlled dialog components.
     The page owns: (a) list useQuery, (b) create/delete useMutation,
     (c) editor single-report useQuery driven by state, (d) all open/close
     state for Create/Edit/Delete/Preview dialogs."

requirements-completed:
  - ADMIN-03
  - ADMIN-05
  - DASH-05
  - SEC-01
  - D-11
  - D-12
  - D-13
  - D-14
  - D-15

threats-mitigated:
  - T-14-03-A  # get_current_user cookie auth already on endpoint, confirmed
  - T-14-03-B  # ActivateWarning.reason is always generic, raw exception logged only
  - T-14-03-C  # frontend button disabled during in-flight + backend 60/minute limit

# Metrics
duration: ~40min
completed: 2026-04-10
---

# Phase 14 Plan 03: Admin Activate Button + AdminReports Summary

**Inline activate button in /admin/clientes with D-13 broker-tolerant dispatch + new /admin/relatorios page that orchestrates the 4 orphan report components and their internal preview dialog.**

## Performance

- **Duration:** ~40 minutes
- **Tasks:** 2/2 complete
- **Files touched:** 9 (3 created, 6 modified)

## Accomplishments

- Operator can now activate a pending client directly from /admin/clientes
  with a single click: spinner -> success/warning toast -> automatic refetch
  -> badge flips from Pendente to Ativo. No API calls or terminal required.
- `/api/clients/{id}/activate` now honors D-13: individual scan dispatch
  failures NEVER block activation. The endpoint catches each failure,
  logs the full exception server-side, and returns a warnings array the
  operator can see in the toast. The client is always flipped to active.
- New /admin/relatorios page closes the Phase 13-04 regression that
  deleted the v1/v2 ReportsPage. The page mounts CreateReportDialog,
  ReportList, ReportEditor, DeleteReportDialog, and PreviewDialog —
  orchestrating list/single-report queries, create/delete mutations, and
  blob-fetch PDF download in one place so the orphan components stay
  unchanged.
- 4 new backend regression tests guard the D-13 behavior (happy path,
  single broker failure, multi-scan failure, information-disclosure
  check) so the tolerance contract cannot silently regress.
- Added a dedicated Setup column to the admin clients table with a
  Pendente/Ativo badge. Previously the operator only saw Stripe
  subscription status which does not reflect Cyphron activation state.

## Task Commits

Each task was committed atomically on master:

1. **Task 1:** feat(14-03): activate button inline with D-13 dispatch tolerance — `0fd2beb`
2. **Task 2:** feat(14-03): mount AdminReports page with orphan report components — `5638746`

## Files Created/Modified

### Created

- `backend/tests/test_activate_client_tolerance.py` — 4 regression tests:
  happy path (all 6 scans dispatched), broker-down (uptime.delay raises
  but endpoint still returns 200 with status=active), information
  disclosure guard (verifies raw exception string does not leak into
  warnings), and multi-scan failure (ssl + blacklist both fail, rest
  still dispatch).
- `frontend/src/pages/admin/AdminReports.tsx` — ~240 LOC orchestrator
  page. Owns isCreateOpen / editingReportId / reportToDelete /
  previewReportId state, runs listReports + getReport(editingReportId)
  queries, runs createReport + deleteReport mutations, handles blob PDF
  download. When editing, returns full-width `<ReportEditor />` instead
  of stacking.

### Modified (backend)

- `backend/app/api/clients.py` — refactored `_dispatch_initial_scans` to
  return `(dispatched, warnings)` via a per-scan try/except loop over
  a `[(name, dispatch_fn), ...]` plan. Patched `activate_client` to
  propagate the return into the response; patched `create_client` to
  ignore the new return (its response shape is locked to
  ClientResponse). Added module-level logger.
- `backend/app/schemas/client.py` — added `ActivateWarning` schema
  (scan + reason, reason defaults to "dispatch failed") and extended
  `ActivateResponse` with `scans_dispatched: list[str] = []` and
  `warnings: list[ActivateWarning] = []`.

### Modified (frontend)

- `frontend/src/api/admin.ts` — added `ActivateClientWarning`,
  `ActivateClientResponse`, and `activateClient(clientId)` helper that
  POSTs to `/api/clients/{id}/activate` through the shared apiClient.
- `frontend/src/pages/admin/AdminClients.tsx` — added
  `SetupStatusBadge`, `ActivateClientButton`, and a new Setup column
  in the admin clients table. The activate button only renders for
  rows with `setup_status === "pending"`, and refetches the list via
  `onActivated={() => refetch()}`.
- `frontend/src/layouts/AdminLayout.tsx` — imported `FileText` from
  lucide-react and added `{ to: "/admin/relatorios", label: "Relatorios",
  icon: FileText }` between Planos and Sistema.
- `frontend/src/App.tsx` — imported `AdminReports` and registered
  `<Route path="relatorios" element={<AdminReports />} />` inside the
  `/admin` block.

## Decisions Made

- **Activate endpoint was Scenario C.** The plan asked the executor to
  determine which of three scenarios applied to the existing endpoint.
  Reading `backend/app/api/clients.py` confirmed Scenario C: each
  scan was dispatched via raw `.delay()` with no try/except, so any
  broker exception would propagate and return 500. The fix was to wrap
  each dispatch in a try/except loop and return a `(dispatched, warnings)`
  tuple from `_dispatch_initial_scans`.
- **Additive contract extension.** Rather than create a new endpoint
  or change the response shape, `ActivateResponse` was extended with
  two fields defaulting to empty lists. Existing consumers (the
  onboarding wizard) continue to work because they only read
  `setup_status`.
- **Orphan component props were MAJOR mismatch from the plan skeleton.**
  The plan assumed simple props (onCreated, reportId/onClose,
  onDelete). Actual shape:
  - `CreateReportDialog` — `isOpen, onClose, onSubmit(clientId, aiPrefill), isCreating`
  - `ReportList` — `reports, isLoading, onEdit, onDelete, onPreview, onDownloadPdf`
  - `ReportEditor` — `report: Report, onBack: () => void` (takes full Report, not just id)
  - `DeleteReportDialog` — `report, isOpen, onClose, onConfirm, isDeleting`
  - `PreviewDialog` — `isOpen, onClose, previewUrl, onDownloadPdf`
  Because of this, the page is a full orchestrator (useQuery list + single,
  useMutation create + delete, blob fetch PDF, iframe preview URL) rather
  than a simple composition. None of the components were modified — they
  are reusable as-is for a future client-facing reports view.
- **ReportEditor takes full-width when active.** When `editingReportId`
  is set, the page returns only `<ReportEditor />` instead of stacking
  it under the list. This matches the v1/v2 UX where the editor was a
  separate mode.
- **Used `refetch()` not `queryClient.invalidateQueries`.** The activate
  button's refetch closure is passed via `onActivated={() => refetch()}`
  and pulls from the same useQuery hook at the top of AdminClients.tsx.
  This is simpler than wiring a shared QueryClient provider decision
  through the page. For AdminReports where there are multiple queries,
  the page does use `queryClient.invalidateQueries` after mutations.
- **Toast copy matches D-13 contract.** The warning toast says
  "Ativado com avisos: {scans} sera(ao) reagendado(s)." — matching the
  plan's acceptance criteria grep exactly.
- **Frontend API lives at `frontend/src/api/admin.ts`.** The plan said
  to add `activateClient` to `frontend/src/lib/api/admin.ts` but that
  file does not exist — the real location, consistent with 14-01's
  deviation 3, is `frontend/src/api/admin.ts` (using the
  `apiClient` helper from `@/lib/api-client`).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Plan's backend endpoint was Scenario C (not Scenario A/B)**

- **Found during:** Task 1, after reading `backend/app/api/clients.py` lines 72-87 and 221-244
- **Issue:** The plan's "interfaces" block claimed the endpoint returns
  `{"status": "active", "scans_dispatched": [...]}` and speculated the
  endpoint might already tolerate broker failures. Reality: the endpoint
  returned `ActivateResponse(setup_status="active")` and called
  `_dispatch_initial_scans(client_id)` which dispatched 6 scans via raw
  `.delay()` calls with no try/except wrapping any of them.
- **Fix:** Patched `_dispatch_initial_scans` to iterate over a
  `[(name, dispatch_fn), ...]` plan inside a try/except loop, returning
  `(dispatched: list[str], warnings: list[ActivateWarning])`. Extended
  `ActivateResponse` with `scans_dispatched` and `warnings` fields
  (default empty so `create_client`'s call of `_dispatch_initial_scans`
  does not need to change its response shape). Added the logger import.
- **Files modified:** `backend/app/api/clients.py`, `backend/app/schemas/client.py`
- **Verification:** 4 new regression tests pass; pre-existing
  `test_clients.py` (4 tests) and `test_client_cves_api.py` +
  `test_indicator_service_cve.py` + `test_rls_isolation.py` all pass
  unchanged (20+ tests).
- **Committed in:** `0fd2beb`

**2. [Rule 3 - Blocking] Plan's frontend API path did not exist**

- **Found during:** Task 1 planning
- **Issue:** The plan said to add `activateClient` + types in
  `frontend/src/lib/api/admin.ts`, but `frontend/src/lib/` only contains
  `api-client.ts`, `supabase.ts`, and `utils.ts`. The real API layer is
  `frontend/src/api/admin.ts`, and the existing file uses `apiClient`
  from `@/lib/api-client` (the shared fetch wrapper). This is the same
  mismatch that 14-01 hit with client-dashboard.ts.
- **Fix:** Added `activateClient`, `ActivateClientResponse`,
  `ActivateClientWarning` to `frontend/src/api/admin.ts` using the
  existing `apiClient<T>(path, { method: "POST" })` pattern from the
  file (e.g. `sendCheckoutLink`).
- **Files modified:** `frontend/src/api/admin.ts`
- **Verification:** `cd frontend && npm run build` exits 0, no type errors.
- **Committed in:** `0fd2beb`

**3. [Rule 3 - Blocking] Plan's orphan component props did not match reality**

- **Found during:** Task 2, after reading the 4 components
- **Issue:** The plan's skeleton assumed a very different prop surface:
  `CreateReportDialog` with `onCreated`, `ReportList` with
  `onSelect/onDelete`, `ReportEditor` with `reportId/onClose`,
  `DeleteReportDialog` with `reportId/onDeleted/onCancel`. In reality
  the components are all fully controlled (isOpen/onClose/onSubmit/
  isCreating/isDeleting pattern) and `ReportEditor` takes a full
  `Report` object, not just an id. `PreviewDialog` also exists and is
  imported internally by `ReportEditor`, meaning the page needs to
  handle preview from the list view too.
- **Fix:** Rewrote the AdminReports page as a full orchestrator with
  react-query list + single-report fetches, create + delete mutations,
  blob-fetch PDF download, and all 5 dialogs (Create/Delete/Preview +
  the full-width editor) wired up. The 4 orphan components stayed
  completely untouched.
- **Files modified:** `frontend/src/pages/admin/AdminReports.tsx` (new file)
- **Verification:** `cd frontend && npm run build` exits 0. Manual
  verification is deferred to a human checkpoint per the plan's verify
  block.
- **Committed in:** `5638746`

### User Permission Required

None. All three deviations are Rule 3 (blocking) — fixed inline to
complete the plan on the real codebase. No new scope was added.

## Authentication Gates

None. The operator cookie auth on both endpoints was already in place
(via `Depends(get_current_user)`) and the regression tests confirm the
activate endpoint still requires it (the test logs in via
`/api/auth/login` before POSTing).

## Issues Encountered

- The plan's `seed_pending_client` fixture proposal used an inline
  `test_session` dependency and returned a callable. The real
  conftest pattern for this repo is to create a session_factory from
  `test_engine` and commit a Client row directly; the fixture used
  here follows that pattern and returns the client id scalar.
- The plan's grep acceptance criterion required the literal string
  "Ativado com avisos". First draft of the toast wrote
  "Cliente ativado com avisos" (capital C in the leading word); fixed
  to exact match after the grep check.

## Deferred Items

- **ReportEditor XSS observation (T-14-03-D):** ReportEditor stores
  `sections[].content` as free text and renders it via SectionEditor.
  No XSS was observed in the direct pass (React default text rendering
  escapes HTML) but the server does use the same content to build the
  PDF preview, which uses an HTML template. This is pre-existing v1/v2
  behavior and is flagged here for a future security audit pass. No
  changes were made in this plan because T-14-03-D is `accept` in the
  plan's threat model.
- **Onboarding wizard** also calls `/api/clients/{id}/activate` on
  completion. It currently ignores the new `warnings` field in the
  response. If a future plan surfaces warnings in the wizard UX, that
  is a separate concern — the endpoint's additive response shape
  supports it without breaking the wizard.
- **Full backend test run** was scoped to `test_activate_client_tolerance
  tests/test_clients.py tests/test_reports.py tests/test_rls_isolation.py`
  (43 passed). The 6 pre-existing failures in test_ai_summary_service.py
  and test_e2e_alert_email.py noted in 14-01 are still present (Phase
  10/11 maintenance, out of scope for 14-03).
- **Stripe checkout link UX** continues to live next to the activate
  button. 14-04 will configure Stripe end-to-end.

## User Setup Required

None. No new env vars, no new dependencies, no Supabase / Stripe /
Gemini configuration changes. The activate and reports endpoints were
already wired — this plan only exposed them via UI and added a
regression test for the broker tolerance contract.

## Self-Check

- [x] `backend/app/schemas/client.py` contains `class ActivateWarning`
- [x] `backend/app/schemas/client.py` ActivateResponse has `scans_dispatched` + `warnings`
- [x] `backend/app/api/clients.py` `_dispatch_initial_scans` returns tuple
- [x] `backend/tests/test_activate_client_tolerance.py` exists with 4 tests
- [x] `cd backend && pytest tests/test_activate_client_tolerance.py -q` passes (4 passed)
- [x] `cd backend && pytest tests/test_clients.py tests/test_reports.py tests/test_rls_isolation.py -q` passes (39 passed, no regressions)
- [x] `frontend/src/api/admin.ts` exports `activateClient`
- [x] `frontend/src/pages/admin/AdminClients.tsx` contains `ActivateClientButton`
- [x] `frontend/src/pages/admin/AdminClients.tsx` contains `setup_status === "pending"`
- [x] `frontend/src/pages/admin/AdminClients.tsx` contains `Ativado com avisos`
- [x] `frontend/src/pages/admin/AdminReports.tsx` exists with `export function AdminReports`
- [x] `frontend/src/pages/admin/AdminReports.tsx` imports all 4 orphan components
- [x] `frontend/src/layouts/AdminLayout.tsx` contains `/admin/relatorios` and `FileText`
- [x] `frontend/src/App.tsx` contains `path="relatorios"` and `AdminReports`
- [x] `cd frontend && npm run build` exits 0 (3807 modules transformed, no type errors)
- [x] Commits exist: `0fd2beb` (Task 1), `5638746` (Task 2)

## Self-Check: PASSED

## Next Phase Readiness

- **14-04 (Stripe config):** the activate-then-checkout flow is now
  consistent — operator clicks Ativar, then clicks "Enviar link de
  pagamento" on the same row. Both buttons sit side-by-side in the
  new actions cell.
- **14-05 (consistency/audit):** `_dispatch_initial_scans` is a new
  audit target — it uses logger.error with exc_info=True for dispatch
  failures, which the 14-05 audit can verify against the log output
  format. The endpoint no longer has `session.flush` without commit
  (the original commit is still at line 236 before the dispatch).
- No blockers for downstream plans. The frontend build stays green
  (3807 modules transformed, up from 3281 in 14-01).

---

*Phase: 14-product-completeness*
*Plan: 03*
*Completed: 2026-04-10*
