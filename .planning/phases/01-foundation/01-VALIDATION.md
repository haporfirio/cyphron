---
phase: 1
slug: foundation
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-19
---

# Phase 1 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.0.2 + pytest-asyncio 1.3.0 |
| **Config file** | backend/pyproject.toml (pytest section) — Wave 0 |
| **Quick run command** | `cd backend && python -m pytest tests/ -x --timeout=30` |
| **Full suite command** | `cd backend && python -m pytest tests/ -v --timeout=60` |
| **Estimated runtime** | ~15 seconds |

---

## Sampling Rate

- **After every task commit:** Run `cd backend && python -m pytest tests/ -x --timeout=30`
- **After every plan wave:** Run `cd backend && python -m pytest tests/ -v --timeout=60`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 01-01-01 | 01 | 1 | AUTH-01 | integration | `pytest tests/test_auth.py::test_login_success -x` | ❌ W0 | ⬜ pending |
| 01-01-02 | 01 | 1 | AUTH-01 | integration | `pytest tests/test_auth.py::test_login_wrong_password -x` | ❌ W0 | ⬜ pending |
| 01-01-03 | 01 | 1 | AUTH-01 | integration | `pytest tests/test_auth.py::test_login_rate_limit -x` | ❌ W0 | ⬜ pending |
| 01-01-04 | 01 | 1 | AUTH-02 | integration | `pytest tests/test_auth.py::test_session_persistence -x` | ❌ W0 | ⬜ pending |
| 01-01-05 | 01 | 1 | AUTH-03 | integration | `pytest tests/test_auth.py::test_logout -x` | ❌ W0 | ⬜ pending |
| 01-02-01 | 02 | 1 | CLNT-01 | integration | `pytest tests/test_clients.py::test_create_client -x` | ❌ W0 | ⬜ pending |
| 01-02-02 | 02 | 1 | CLNT-02 | integration | `pytest tests/test_clients.py::test_update_client -x` | ❌ W0 | ⬜ pending |
| 01-02-03 | 02 | 1 | CLNT-03 | integration | `pytest tests/test_clients.py::test_delete_client_cascade -x` | ❌ W0 | ⬜ pending |
| 01-02-04 | 02 | 1 | CLNT-04 | integration | `pytest tests/test_clients.py::test_list_clients -x` | ❌ W0 | ⬜ pending |
| 01-03-01 | 03 | 2 | DASH-01 | integration | `pytest tests/test_dashboard.py::test_dashboard_clients -x` | ❌ W0 | ⬜ pending |
| 01-03-02 | 03 | 2 | DASH-03 | integration | `pytest tests/test_alerts.py::test_list_alerts -x` | ❌ W0 | ⬜ pending |
| 01-03-03 | 03 | 2 | DASH-03 | integration | `pytest tests/test_alerts.py::test_mark_alert_read -x` | ❌ W0 | ⬜ pending |
| 01-03-04 | 03 | 2 | DASH-04 | integration | `pytest tests/test_alerts.py::test_filter_alerts -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `backend/tests/conftest.py` — async test DB session fixture, test client fixture, auth helper
- [ ] `backend/tests/test_auth.py` — covers AUTH-01, AUTH-02, AUTH-03
- [ ] `backend/tests/test_clients.py` — covers CLNT-01, CLNT-02, CLNT-03, CLNT-04
- [ ] `backend/tests/test_alerts.py` — covers DASH-03, DASH-04
- [ ] `backend/tests/test_dashboard.py` — covers DASH-01
- [ ] `backend/pyproject.toml` — pytest configuration (asyncio_mode = "auto")
- [ ] Framework install: `pip install pytest pytest-asyncio httpx` — test dependencies

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Dashboard shows placeholder gray health indicators (uptime, SSL, CVEs, blacklist) | DASH-02 | Visual layout — no backend assertion possible | Open dashboard, verify each client card shows 4 gray placeholder areas labeled uptime, SSL, CVEs, blacklist |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
