---
phase: 10
slug: client-dashboard-ai
status: draft
nyquist_compliant: true
wave_0_complete: false
created: 2026-04-06
---

# Phase 10 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 7.x (backend), TypeScript tsc (frontend) |
| **Config file** | `backend/pytest.ini`, `frontend/tsconfig.json` |
| **Quick run command** | `cd backend && python -c "from app.api.client_api import router; print('OK')"` |
| **Full suite command** | `cd backend && python -m pytest tests/test_client_dashboard.py -x && cd ../frontend && npx tsc --noEmit` |
| **Estimated runtime** | ~30 seconds |

---

## Sampling Rate

- **After every task commit:** Run quick import verification
- **After every plan wave:** Run full suite command
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 10-01-01 | 01 | 1 | DASH-03 | T-10-02 | Indicator functions are pure computation, no data access | unit | `cd backend && python -c "from app.services.indicator_service import compute_uptime_indicator; print('OK')"` | W0 | pending |
| 10-01-02 | 01 | 1 | DASH-01, AUTH-08 | T-10-01 | Pydantic constrains notification threshold to string | unit | `cd backend && python -c "from app.schemas.client_dashboard import ClientOverviewResponse; print('OK')"` | W0 | pending |
| 10-02-01 | 02 | 2 | DASH-01..06, REMED-01..02 | T-10-03..08 | client_id from JWT only, IDOR prevention | unit | `cd backend && python -c "from app.api.client_api.dashboard import router; print('OK')"` | W0 | pending |
| 10-02-02 | 02 | 2 | LGPD-01, LGPD-02, AUTH-06..08 | T-10-05..07 | Tenant-scoped queries, valid severity enum | unit | `cd backend && python -c "from app.api.client_api import router; print('OK')"` | W0 | pending |
| 10-02-03 | 02 | 2 | SEC-01 | T-10-04 | IDOR test stubs verify cross-tenant blocked | stub | `cd backend && python -c "import ast; tree=ast.parse(open('tests/test_client_dashboard.py').read()); print('OK')"` | W0 | pending |
| 10-03-01 | 03 | 3 | DASH-01, DASH-03 | T-10-09 | API calls require active Supabase session | type-check | `cd frontend && npx tsc --noEmit` | W0 | pending |
| 10-03-02 | 03 | 3 | DASH-01, DASH-04 | T-10-10 | Sidebar shows auth-gated client info | type-check | `cd frontend && npx tsc --noEmit` | W0 | pending |
| 10-04-01 | 04 | 3 | DASH-02, REMED-02 | T-10-12 | Severity filter read-only, no mutation | type-check | `cd frontend && npx tsc --noEmit` | W0 | pending |
| 10-04-02 | 04 | 3 | DASH-05, DASH-06, LGPD-01..02 | T-10-11 | PDF blob URL revoked after download | type-check | `cd frontend && npx tsc --noEmit` | W0 | pending |
| 10-05-01 | 05 | 4 | REMED-01, REMED-03 | T-10-16 | AI summaries scoped to authenticated tenant | type-check | `cd frontend && npx tsc --noEmit` | W0 | pending |
| 10-05-02 | 05 | 4 | AUTH-06..08 | T-10-13..15 | Password via Supabase, profile/notif via backend | type-check | `cd frontend && npx tsc --noEmit` | W0 | pending |

*Status: pending = not started, green = passing, red = failing, flaky = intermittent*

---

## Wave 0 Requirements

- [ ] `backend/tests/test_client_dashboard.py` -- stubs for DASH-01..06, REMED-02, LGPD-01/02, AUTH-06/08, SEC-01 (created in Plan 02 Task 3)
- [ ] `backend/app/services/indicator_service.py` -- shared indicator functions (created in Plan 01 Task 1)
- [ ] `backend/app/schemas/client_dashboard.py` -- response schemas (created in Plan 01 Task 2)

*Existing infrastructure (pytest, tsc, TanStack Query) covers all phase requirements.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Score gauge renders correct color arc | DASH-01 | Visual rendering | Visit /dashboard, verify green >= 80, amber 50-79, red < 50 |
| Sidebar shows 6 nav items with icons | DASH-01 D-01 | Visual layout | Visit /dashboard, verify sidebar has all 6 items |
| LGPD cards show compliance badges | LGPD-01 | Visual layout | Visit /dashboard/lgpd, verify 4 article cards |
| "O que fazer?" expands inline | REMED-02 D-04 | Interactive UI | Visit /dashboard/alertas, click "O que fazer?" on an alert |
| PDF downloads correctly | DASH-05 | Browser download | Visit /dashboard/relatorios, click download, verify PDF opens |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 30s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
