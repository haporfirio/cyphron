---
phase: 14
slug: product-completeness
status: planned
nyquist_compliant: true
wave_0_complete: false
created: 2026-04-10
updated: 2026-04-10
---

# Phase 14 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.
> Derived from `14-RESEARCH.md` §Validation Architecture and populated by planner.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework (backend)** | pytest 8.3.5 + pytest-asyncio 0.26.0 + httpx 0.28.1 (ASGITransport) |
| **Framework (frontend)** | vitest (build typecheck via `npm run build`) |
| **Config file (backend)** | `backend/pyproject.toml` + `backend/tests/conftest.py` |
| **Quick run command (backend)** | `cd backend && pytest tests/ -x -q` |
| **Full suite command (backend)** | `cd backend && pytest tests/` |
| **Quick run command (frontend)** | `cd frontend && npm run build` (typecheck + bundle) |
| **Estimated runtime** | ~60-120s backend quick, ~2-5 min full |

---

## Sampling Rate

- **After every task commit:** Run touched-file test subset (e.g., `pytest tests/test_client_cves_api.py -x`)
- **After every plan wave:** Run full suite for touched stack (backend + frontend build)
- **Before `/gsd-verify-work`:** Full backend suite + frontend build green + manual smoke tests for checkpoints (D-19 Stripe E2E)
- **Max feedback latency:** < 120 seconds for quick run

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement / D-XX | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|---------------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 14-01-T1 | 14-01 | 1 | D-02, D-03, D-04, D-05, VULN-01 | T-14-01-A/B/C | RLS + client_id from JWT + 30/min limit + severity ordering | unit + integration | `cd backend && pytest tests/test_indicator_service_cve.py tests/test_client_cves_api.py -x -q` | new | pending |
| 14-01-T2 | 14-01 | 1 | D-01, D-02 | T-14-01-D | Overview grid-cols-4 preserved; page renders groups + filters | build + manual | `cd frontend && npm run build` + manual UX | new | pending |
| 14-02-T1 | 14-02 | 1 | D-06, D-10, (amendment 2, amendment 3) | — | google-genai fixed + MonthlyAdvisorContent Pydantic schema + double test assertion update | grep + pytest | `cd backend && pytest tests/test_celery_beat_tasks.py -x -q` | partial (update) | pending |
| 14-02-T2 | 14-02 | 1 | D-06, D-07, D-09, D-10, REMED-03 | T-14-02-C/D | generate_monthly_advisor schema validation + Celery tasks + beat schedule = 16 | unit + integration | `cd backend && pytest tests/test_monthly_advisor_service.py tests/test_celery_beat_tasks.py -x -q` | new | pending |
| 14-02-T3 | 14-02 | 1 | D-07, D-08 | T-14-02-A/B | LGPD: admin endpoint returns dispatch-only, 10/min limit, empty state copy | integration + build | `cd backend && pytest tests/test_admin_trigger_advisor.py -x -q && cd ../frontend && npm run build` | new | pending |
| 14-03-T1 | 14-03 | 1 | D-11, D-12, D-13, ADMIN-03 | T-14-03-A/B/C | Non-blocking activate + warnings shape (no stack traces), operator auth | integration + build | `cd backend && pytest tests/test_activate_client_tolerance.py -x -q && cd ../frontend && npm run build` | new | pending |
| 14-03-T2 | 14-03 | 1 | D-14, D-15, ADMIN-05 | T-14-03-D | AdminReports page mounts 4 orphan components, route + nav item added | build + manual | `cd frontend && npm run build` + manual UX | new | pending |
| 14-04-T1 | 14-04 | 2 | D-17, D-18 | T-14-04-A/B/C | `.env.example` documented, Alembic 018 uses bindparams + no-op safe | unit | `cd backend && pytest tests/test_stripe_price_id_seed.py -x -q` | new | pending |
| 14-04-T2 | 14-04 | 2 | D-18 | T-14-04-A | Stripe Dashboard + `.env` populated by operator (no secrets committed) | manual | `git check-ignore backend/.env` | — | pending |
| 14-04-T3 | 14-04 | 2 | amendment 4 | — | Alembic migration applied to live DB | shell | `cd backend && alembic current \| grep -q "018"` | — | pending |
| 14-04-T4 | 14-04 | 2 | D-19 | — | README documents `stripe listen` flow (correct webhook path) | grep | `grep -q "stripe listen --forward-to localhost:8080/api/webhooks/stripe" README.md` | partial | pending |
| 14-04-T5 | 14-04 | 2 | D-19, BILL-04, BILL-05 | — | Admin send link → email → checkout → webhook → subscription active → client dashboard access | **manual** (Stripe CLI + browser) | — | — | pending |
| 14-05-T1 | 14-05 | 2 | D-20, DATA-01 | T-14-05-A | Grep audit + fresh session regression test for profile/notifications/password updates | integration | `cd backend && pytest tests/test_session_flush_regression.py -x -q` | new | pending |
| 14-05-T2 | 14-05 | 2 | D-21, DATA-02 | T-14-05-B | Demo Corp fixture removed + source grep regression + DB cleanup | unit + manual | `cd backend && pytest tests/test_seeds_no_demo_corp.py -x -q` | new | pending |
| 14-05-T3 | 14-05 | 2 | D-22, ADMIN-01 | T-14-05-C | 30-day filter + setup_status field exposed + frontend badge consistency | integration + build | `cd backend && pytest tests/test_admin_metrics_recent_signups.py -x -q && cd ../frontend && npm run build` | new | pending |
| 14-05-T4 | 14-05 | 2 | D-23 | — | Celery monitor freshness diagnostic SQL executed and documented | **manual (SQL + doc)** | — | — | pending |

---

## Wave 0 Requirements

Prior to executor starting each plan, the following test files must be present (or will be created by the first task of that plan):

- [ ] `backend/tests/test_indicator_service_cve.py` — 14-01 (D-03 thresholds)
- [ ] `backend/tests/test_client_cves_api.py` — 14-01 (D-02/D-04/D-05 endpoint + RLS + ordering)
- [ ] `backend/tests/test_monthly_advisor_service.py` — 14-02 (D-06/D-09 schema + mocked Gemini)
- [ ] `backend/tests/test_admin_trigger_advisor.py` — 14-02 (D-07 LGPD dispatch-only)
- [ ] Update `backend/tests/test_celery_beat_tasks.py` — 14-02 (DOUBLE edit: len 15→16 AND EXPECTED_TASKS parametrize — amendment 2)
- [ ] `backend/tests/test_activate_client_tolerance.py` — 14-03 (D-11/D-13 non-blocking activation)
- [ ] `backend/tests/test_stripe_price_id_seed.py` — 14-04 (D-17 Alembic migration unit tests)
- [ ] `backend/tests/test_session_flush_regression.py` — 14-05 (D-20 persistence regression)
- [ ] `backend/tests/test_seeds_no_demo_corp.py` — 14-05 (D-21 source + symbol absence)
- [ ] `backend/tests/test_admin_metrics_recent_signups.py` — 14-05 (D-22 30-day + status field)
- [ ] README section: "Testing Stripe Webhooks Locally" — 14-04 (D-19)

---

## Manual-Only Verifications

| Behavior | Requirement / D-XX | Why Manual | Test Instructions |
|----------|---------------------|------------|-------------------|
| CVE page visual: collapse per tech + severity ordering | D-02 | UI review | Login as client, open /dashboard/vulnerabilidades (with seeded CVEs). Expand/collapse. Verify critical→high→medium→low inside each tech group. Filters dropdown filters server-side. |
| Monthly Advisor empty state copy | D-08 | Copy review | New client (no advisors): /dashboard/resumos-ai Monthly Advisor tab must render "Seu primeiro Monthly Advisor sera gerado em {dd de MMMM de yyyy}" with next 1st of month formatted pt-BR |
| Stripe Checkout → webhook → active subscription E2E | D-19, BILL-04/05 | Real Stripe test mode | See 14-04 Task 5 checkpoint instructions |
| Stripe CLI `stripe listen` local webhook | D-19 | Developer tooling | `stripe listen --forward-to localhost:8080/api/webhooks/stripe` running during test |
| Ativar cliente toast + badge transition | D-12, D-13 | UX review | /admin/clientes pending row → click Ativar → loading → toast (sucesso OR "ativado com avisos") → refetch → badge flips pending→active |
| AdminReports page mounts orphan components | D-14, D-15 | Visual verify | /admin/relatorios renders CreateReportDialog + ReportList + ReportEditor + DeleteReportDialog without console errors; Create dialog opens |
| Monitor freshness audit | D-23 | Read-only SQL report | Run diagnostic script in 14-05 Task 4, paste output to SUMMARY, flag any monitor stale > 2 days |
| `.env` git-ignored | T-14-04-A | Secret hygiene | `git check-ignore backend/.env` returns the path (file is ignored) |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify OR Wave 0 dependency OR explicitly manual (D-19, D-23, 14-04-T2, 14-04-T5)
- [x] Sampling continuity: no 3 consecutive tasks without automated verify (manual tasks are isolated checkpoints in 14-04)
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags (CI-style runs only)
- [x] Feedback latency < 120s for quick run
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** planner-approved, awaiting checker review
