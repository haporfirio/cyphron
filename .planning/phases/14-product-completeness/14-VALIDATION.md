---
phase: 14
slug: product-completeness
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-04-10
---

# Phase 14 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution. Derived from `14-RESEARCH.md` §Validation Architecture. Filled by planner (gsd-planner) as plans emerge.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework (backend)** | pytest 7.x (existing: `backend/tests/`) |
| **Framework (frontend)** | vitest / playwright (verify in Wave 0) |
| **Config file (backend)** | `backend/pytest.ini` or `backend/pyproject.toml` |
| **Quick run command (backend)** | `cd backend && pytest -x -q tests/` |
| **Full suite command (backend)** | `cd backend && pytest tests/ --cov=app` |
| **Quick run command (frontend)** | `cd frontend && npm test -- --run` |
| **Full suite command (frontend)** | `cd frontend && npm test` |
| **Estimated runtime** | ~30-90 seconds backend quick, ~2-5 min full |

---

## Sampling Rate

- **After every task commit:** Run framework-appropriate quick command
- **After every plan wave:** Run full suite for touched stack (backend/frontend)
- **Before `/gsd-verify-work`:** Full backend + frontend suites green
- **Max feedback latency:** < 120 seconds for quick run

---

## Per-Task Verification Map

*To be populated by gsd-planner during plan generation. Each D-XX decision from CONTEXT.md must map to at least one test entry below.*

| Task ID | Plan | Wave | Requirement / D-XX | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|---------------------|------------|-----------------|-----------|-------------------|-------------|--------|
| TBD     | TBD  | TBD  | D-XX                | T-14-XX    | TBD             | unit/int/e2e | TBD           | ❌ W0       | ⬜ pending |

---

## Wave 0 Requirements

*Populated by gsd-planner. Known pre-requisites from research:*

- [ ] `backend/tests/test_client_cves_api.py` — coverage for D-04/D-05 (RLS-aware `/api/client/cves` endpoint)
- [ ] `backend/tests/test_monthly_advisor_service.py` — coverage for D-06/D-09 (`generate_monthly_advisor` JSON output + Pydantic validation)
- [ ] `backend/tests/test_celery_beat_tasks.py` — **update existing** assertions (len 15→16 AND EXPECTED_TASKS parametrize)
- [ ] `backend/tests/test_activate_client.py` — coverage for D-11/D-13 (activation non-blocking on partial scan failure)
- [ ] `backend/tests/test_stripe_price_id_seed.py` — coverage for D-17 (Alembic migration idempotent + env var driven)
- [ ] `backend/tests/test_admin_metrics_recent_signups.py` — coverage for D-22 (30-day filter + pending/active status badge distinction)
- [ ] `backend/tests/test_session_flush_regression.py` — coverage for D-20 (reload pattern confirms persistence across requests)

---

## Manual-Only Verifications

| Behavior | Requirement / D-XX | Why Manual | Test Instructions |
|----------|---------------------|------------|-------------------|
| CVE page visual collapse per tech + severity ordering | D-02 | UI review | Open `/dashboard/vulnerabilidades` logged as client with seeded CVEs; expand/collapse; verify critical→low ordering |
| Monthly Advisor empty state card copy | D-08 | Copy review | New client, no advisors yet: verify "Seu primeiro Monthly Advisor..." card renders with next date formatted |
| Stripe Checkout → webhook → active subscription E2E | D-19 | Real Stripe test mode | Admin sends link → email received → checkout with 4242 → webhook processed → dashboard accessible |
| Stripe CLI `stripe listen` local webhook | D-19 | Developer tooling | `stripe listen --forward-to localhost:8080/api/stripe/webhook` running during test |
| Ativar cliente toast + badge transition | D-12/D-13 | UX review | Click "Ativar" in AdminClients row → loading spinner → toast → pending badge turns active |
| AdminReports page mounts orphan components | D-14 | Visual verify | `/admin/relatorios` renders CreateReportDialog + ReportList + ReportEditor + DeleteReportDialog |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags (CI-style runs only)
- [ ] Feedback latency < 120s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
