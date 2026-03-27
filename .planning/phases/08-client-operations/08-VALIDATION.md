---
phase: 8
slug: client-operations
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-27
---

# Phase 8 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.0.2 + pytest-asyncio 0.26.0 |
| **Config file** | `backend/pyproject.toml` [tool.pytest.ini_options] |
| **Quick run command** | `cd backend && python -m pytest tests/e2e/ -x -v --timeout=60` |
| **Full suite command** | `cd backend && python -m pytest tests/ -v --timeout=60` |
| **Estimated runtime** | ~30 seconds |

---

## Sampling Rate

- **After every task commit:** Run `cd backend && python -m pytest tests/e2e/ -x -v --timeout=60`
- **After every plan wave:** Run `cd backend && python -m pytest tests/ -v --timeout=60`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 08-01-01 | 01 | 1 | OPS-01 | integration | `pytest tests/e2e/test_e2e_onboarding.py::test_wizard_creates_active_client -x` | ❌ W0 | ⬜ pending |
| 08-01-02 | 01 | 1 | OPS-02 | integration | `pytest tests/e2e/test_e2e_onboarding.py::test_wizard_validates_endpoint -x` | ❌ W0 | ⬜ pending |
| 08-02-01 | 02 | 2 | OPS-03 | integration | `pytest tests/e2e/test_e2e_alert_email.py::test_critical_alert_triggers_email -x` | ❌ W0 | ⬜ pending |
| 08-02-02 | 02 | 2 | OPS-04 | integration | `pytest tests/e2e/test_e2e_alert_email.py::test_email_includes_ai_recommendation -x` | ❌ W0 | ⬜ pending |
| 08-03-01 | 03 | 3 | OPS-05 | integration | `pytest tests/e2e/test_e2e_report.py::test_full_lifecycle -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/e2e/__init__.py` — empty init for test discovery
- [ ] `tests/e2e/conftest.py` — E2E-specific fixtures (alert factory, authenticated client helper, email mock)
- [ ] `tests/e2e/test_e2e_onboarding.py` — stubs for OPS-01, OPS-02
- [ ] `tests/e2e/test_e2e_alert_email.py` — stubs for OPS-03, OPS-04
- [ ] `tests/e2e/test_e2e_report.py` — stubs for OPS-05

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Wizard multi-step UX flow | OPS-01 | Visual UI interaction | Navigate to /clients, click "Add Client", complete all 3 wizard steps, verify client appears in list |
| Email renders correctly in email client | OPS-03 | Email rendering varies by client | Send test alert email, open in Gmail/Outlook, verify formatting and AI recommendation text |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
