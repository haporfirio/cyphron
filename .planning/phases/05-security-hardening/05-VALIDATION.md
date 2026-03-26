---
phase: 5
slug: security-hardening
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-26
---

# Phase 5 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.0.2 + pytest-asyncio 0.26.0 |
| **Config file** | `backend/pyproject.toml` ([tool.pytest.ini_options]) |
| **Quick run command** | `cd backend && python -m pytest tests/ -x --timeout=30` |
| **Full suite command** | `cd backend && python -m pytest tests/ --timeout=30` |
| **Estimated runtime** | ~15 seconds |

---

## Sampling Rate

- **After every task commit:** Run `cd backend && python -m pytest tests/ -x --timeout=30`
- **After every plan wave:** Run `cd backend && python -m pytest tests/ --timeout=30`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 05-01-01 | 01 | 1 | HARD-01 | integration | `pytest tests/test_security_headers.py -x` | ❌ W0 | ⬜ pending |
| 05-01-02 | 01 | 1 | HARD-02 | integration | `pytest tests/test_auth.py::test_login_rate_limit -x` | ✅ | ⬜ pending |
| 05-01-03 | 01 | 1 | HARD-03 | integration | `pytest tests/test_rate_limiting.py -x` | ❌ W0 | ⬜ pending |
| 05-01-04 | 01 | 1 | HARD-04 | unit | `pytest tests/test_input_validation.py -x` | ❌ W0 | ⬜ pending |
| 05-02-01 | 02 | 1 | HARD-05 | integration | `pytest tests/test_audit_log.py -x` | ❌ W0 | ⬜ pending |
| 05-02-02 | 02 | 1 | HARD-06 | unit | `pytest tests/test_config_validation.py -x` | ❌ W0 | ⬜ pending |
| 05-02-03 | 02 | 1 | HARD-07 | unit + integration | `pytest tests/test_encryption.py -x` | ❌ W0 | ⬜ pending |
| 05-02-04 | 02 | 1 | HARD-08 | integration | `pytest tests/test_auth.py::test_password_reset_invalidates_sessions -x` | ❌ W0 | ⬜ pending |
| 05-02-05 | 02 | 1 | HARD-09 | unit | `pytest tests/test_auth.py::test_jwt_pyjwt -x` | ❌ W0 | ⬜ pending |
| 05-02-06 | 02 | 1 | HARD-10 | integration | `pytest tests/test_error_handling.py -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_security_headers.py` — stubs for HARD-01
- [ ] `tests/test_rate_limiting.py` — stubs for HARD-03
- [ ] `tests/test_input_validation.py` — stubs for HARD-04
- [ ] `tests/test_audit_log.py` — stubs for HARD-05
- [ ] `tests/test_config_validation.py` — stubs for HARD-06
- [ ] `tests/test_encryption.py` — stubs for HARD-07
- [ ] `tests/test_error_handling.py` — stubs for HARD-10
- [ ] Additional test functions in existing `tests/test_auth.py` — stubs for HARD-08, HARD-09

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| CSP doesn't break shadcn/ui rendering | HARD-01 | Visual rendering check | Load dashboard in browser, verify no CSP console errors, confirm UI components render correctly |
| Audit log queryable via Supabase UI | HARD-05 | External tool interaction | Open Supabase dashboard, query `audit_logs` table, verify records present with correct fields |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
