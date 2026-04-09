---
phase: 13
slug: stabilization-audit
status: draft
nyquist_compliant: true
wave_0_complete: true
created: 2026-04-09
updated: 2026-04-09
---

# Phase 13 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.0.2 (backend) + Vite build check (frontend) |
| **Config file** | `backend/pyproject.toml` (asyncio_mode = "auto", timeout = 30) |
| **Quick run command** | `cd backend && python -m pytest tests/ -x -q --timeout=30` |
| **Full suite command** | `cd backend && python -m pytest tests/ -v --timeout=30 && cd ../frontend && npm run build` |
| **Estimated runtime** | ~60 seconds |

---

## Sampling Rate

- **After every task commit:** Run `cd backend && python -m pytest tests/ -x -q --timeout=30`
- **After every plan wave:** Run full suite command
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 60 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|--------|
| 13-01-T1 | 01 | 1 | SEC-02, SEC-04 | T-13-01, T-13-03 | Rate limiting returns 429 on all client endpoints | integration | `pytest tests/test_rate_limiting.py -x` | ⬜ pending |
| 13-01-T2 | 01 | 1 | SEC-02 | T-13-02 | RLS migration for subscriptions table | unit | `python -c "import alembic.versions.017..."` | ⬜ pending |
| 13-02-T1 | 02 | 1 | SEC-01 | T-13-05 | No debug logs, no dead code, no broken imports | grep | `grep -rn console frontend/src/ && grep -r AppShell frontend/src/` | ⬜ pending |
| 13-02-T2 | 02 | 1 | SEC-01 | T-13-06 | Landing page builds without errors | build | `cd frontend && npm run build` | ⬜ pending |
| 13-03-T1 | 03 | 2 | SEC-01, SEC-03 | T-13-07 to T-13-10 | OWASP audit passes all invariant checks | unit | `pytest tests/test_security_audit.py -x -v` | ⬜ pending |
| 13-03-T2 | 03 | 2 | SEC-01, SEC-02 | T-13-11 | Cross-tenant pentest: user A cannot access user B data | integration | `pytest tests/test_rls_isolation.py -x -v` | ⬜ pending |
| 13-04-T1 | 04 | 3 | SEC-01 to SEC-04 | T-13-11 | Smoke tests for all critical routes | integration | `pytest tests/test_qa_functional.py -x -v` | ⬜ pending |
| 13-04-T2 | 04 | 3 | — | — | Human verification of all E2E flows | manual | Visual inspection | ⬜ pending |
| 13-05-T1 | 05 | 2 | SEC-01 | T-13-13 | All 15 Celery beat tasks importable and registered | unit | `pytest tests/test_celery_beat_tasks.py -x -v` | ⬜ pending |
| 13-05-T2 | 05 | 2 | SEC-01 | T-13-12 | README.md with setup, credentials, onboarding, endpoints | file | `test -f README.md && wc -l README.md` | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

All Wave 0 test gaps are now covered by plan tasks:

- [x] `tests/test_rls_isolation.py` — created by Plan 03 Task 2 (cross-tenant pentest for SEC-01 SC1)
- [x] `tests/test_security_audit.py` — created by Plan 03 Task 1 (OWASP invariant checks)
- [x] `tests/test_celery_beat_tasks.py` — created by Plan 05 Task 1 (Celery beat verification)
- [x] `tests/test_qa_functional.py` — created by Plan 04 Task 1 (smoke tests)

*Existing test infrastructure covers rate limiting (`test_rate_limiting.py`), security headers (`test_security_headers.py`), and Celery isolation (`test_celery_isolation.py`).*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Cloudflare WAF/Access policies | SEC-03 | Requires production Cloudflare config | Verify CF Access middleware rejects direct backend requests |
| Full operator flow QA | SEC-01 | UI interaction flow | Walk through all admin tabs, CRUD, invite, checkout |
| Full client flow QA | SEC-01 | UI interaction flow | Walk through dashboard, alerts, reports, LGPD, settings |
| Landing page visual QA | — | Visual rendering check | Verify 12 components render, responsive, no console errors |

---

## Workstream Coverage Map

| CONTEXT.md Workstream | Plan(s) | Tasks | Coverage |
|----------------------|---------|-------|----------|
| 13-01: QA Operador | 04 | T1 (smoke tests) + T2 (human verify) | Full |
| 13-02: QA Cliente | 04 | T1 (smoke tests) + T2 (human verify) | Full |
| 13-03: QA Celery/Monitores | 05 | T1 (15 beat tasks verification) | Full |
| 13-04: Auditoria OWASP/DAST | 01 + 03 | Rate limits, RLS, OWASP audit tests | Full |
| 13-05: Consistencia de Dados | 03 | T2 (migration chain + RLS coverage) | Full |
| 13-06: Landing Page | 02 | T2 (stabilize + build) | Full |
| 13-07: Limpeza de Codigo | 02 | T1 (dead code + console.log) | Full |
| 13-08: Documentacao Minima | 05 | T2 (README.md) | Full |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 60s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** ready
