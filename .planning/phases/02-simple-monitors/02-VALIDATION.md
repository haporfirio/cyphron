---
phase: 02
slug: simple-monitors
status: draft
nyquist_compliant: true
wave_0_complete: false
created: 2026-03-21
---

# Phase 02 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 8.3.5 + pytest-asyncio 0.26.0 (backend), vitest (frontend build check) |
| **Config file** | `backend/pyproject.toml` ([tool.pytest.ini_options]) |
| **Quick run command** | `cd backend && python -m pytest tests/ -x --timeout=30` |
| **Full suite command** | `cd backend && python -m pytest tests/ --timeout=30 -v && cd ../frontend && npm run build` |
| **Estimated runtime** | ~15 seconds (pytest) + ~20 seconds (frontend build) |

---

## Sampling Rate

- **After every task commit:** Run `cd backend && python -m pytest tests/ -x --timeout=30`
- **After every plan wave:** Run `cd backend && python -m pytest tests/ --timeout=30 -v`
- **Before `/gsd:verify-work`:** Full suite must be green (backend tests + frontend build)
- **Max feedback latency:** 35 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 02-01-01 | 01 | 1 | UPTM-01, UPTM-02, UPTM-03 | import | `cd backend && python -c "from app.models import MonitorResult, MonitorConfig, OperatorSettings; from app.celery_app import celery_app; from app.database_sync import SyncSessionLocal; print('OK')"` | N/A | pending |
| 02-01-02 | 01 | 1 | UPTM-01, UPTM-02, UPTM-03 | unit | `cd backend && python -m pytest tests/test_monitor_service.py -x -v` | W0 | pending |
| 02-02-01 | 02 | 2 | UPTM-01, UPTM-02, UPTM-03, CERT-01, CERT-02 | import | `cd backend && python -c "from app.monitors.uptime import check_all_endpoints; from app.monitors.ssl_monitor import check_all_certificates; print('OK')"` | N/A | pending |
| 02-02-02 | 02 | 2 | DOMN-01, DOMN-02, BLST-01, BLST-02 | unit | `cd backend && python -m pytest tests/test_monitors.py -x -v` | W0 | pending |
| 02-03-01 | 03 | 2 | ALRT-01, UPTM-02 | import | `cd backend && python -c "from app.api.monitors import router; from app.api.settings import router; from app.services.telegram_service import send_alert_to_operators; from app.repositories.monitor_repo import MonitorRepository; print('OK')"` | N/A | pending |
| 02-03-02 | 03 | 2 | UPTM-02, ALRT-01 | unit | `cd backend && python -m pytest tests/test_dashboard.py -x -v` | exists | pending |
| 02-04-01 | 04 | 3 | UPTM-02, UPTM-03, CERT-01, CERT-02, DOMN-01, DOMN-02, BLST-01, BLST-02, ALRT-01 | build | `cd frontend && npm run build` | N/A | pending |
| 02-05-01 | 05 | 3 | ALL | integration | `cd backend && python -m pytest -x -v` | exists | pending |
| 02-05-02 | 05 | 3 | ALL | visual | **checkpoint:human-verify** (see Plan 05 Task 2) | N/A | pending |

*Status: pending -- awaiting execution*

---

## Wave 0 Requirements

- [x] `backend/tests/test_monitor_service.py` -- stubs for alert dedup, escalation, auto-resolve, anti-flapping, should_check_client, Telegram dispatch (created by Plan 01 Task 2)
- [x] `backend/tests/test_monitors.py` -- stubs for uptime, SSL, domain, blacklist monitor tests (created by Plan 02 Task 2)
- [x] `backend/tests/test_dashboard.py` -- already exists from Phase 1, updated in Plan 03 Task 2
- [x] `backend/tests/conftest.py` -- exists from Phase 1; may need new fixtures for MonitorResult, MonitorConfig
- [ ] Mock fixtures for external services: httpx responses, ssl.getpeercert, whois.whois, pydnsbl.check, Telegram API (created in test files)

*Existing pytest infrastructure covers framework needs. No additional framework install required.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Dashboard shows live metric values with threshold colors | UPTM-02, CERT-01, DOMN-01, BLST-01 | Visual UI verification of color-coded indicators | Plan 05 Task 2 steps 1-9 |
| Monitoring config section in client edit page | D-15 | UI component layout and interaction | Plan 05 Task 2 steps 10-15 |
| Telegram settings page with validation | ALRT-01 | UI form validation and interaction | Plan 05 Task 2 steps 16-20 |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 35s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
