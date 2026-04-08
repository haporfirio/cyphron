---
phase: 11
slug: signup-onboarding
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-04-08
---

# Phase 11 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.0.2 (asyncio_mode=auto) |
| **Config file** | `backend/pyproject.toml` [tool.pytest.ini_options] |
| **Quick run command** | `cd backend && python -m pytest tests/test_invitations.py -x` |
| **Full suite command** | `cd backend && python -m pytest tests/ -x --timeout=30` |
| **Estimated runtime** | ~15 seconds |

---

## Sampling Rate

- **After every task commit:** Run `cd backend && python -m pytest tests/test_invitations.py -x --timeout=30`
- **After every plan wave:** Run `cd backend && python -m pytest tests/ -x --timeout=30`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 11-01-01 | 01 | 1 | ONBRD-01 | — | N/A | manual (visual) | Manual browser check | N/A | ⬜ pending |
| 11-01-02 | 01 | 1 | D-01 | T-11-01 | 256-bit token, 48h expiry, hash stored | unit | `python -m pytest tests/test_invitations.py::test_create_invitation -x` | ❌ W0 | ⬜ pending |
| 11-01-03 | 01 | 1 | D-01 | T-11-02 | Token marked used_at, reject reuse | unit | `python -m pytest tests/test_invitations.py::test_activate_account -x` | ❌ W0 | ⬜ pending |
| 11-01-04 | 01 | 1 | D-01 | T-11-03 | Server-side expiry check | unit | `python -m pytest tests/test_invitations.py::test_expired_token -x` | ❌ W0 | ⬜ pending |
| 11-02-01 | 02 | 1 | ONBRD-04 | T-11-04 | SSRF protection via _is_url_safe() | unit | `python -m pytest tests/test_domain_validation.py -x` | ❌ W0 | ⬜ pending |
| 11-02-02 | 02 | 1 | D-09 | T-11-04 | Rejects private/loopback IPs | unit | `python -m pytest tests/test_domain_validation.py::test_ssrf_protection -x` | ❌ W0 | ⬜ pending |
| 11-03-01 | 03 | 2 | ONBRD-03 | — | N/A | manual (visual) | Manual browser check | N/A | ⬜ pending |
| 11-04-01 | 04 | 2 | ONBRD-06 | — | N/A | integration | `python -m pytest tests/test_invitations.py::test_monitors_running -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_invitations.py` — stubs for invitation CRUD, token validation, activation flow, expiry
- [ ] `tests/test_domain_validation.py` — stubs for domain reachability checks (HTTP + DNS), SSRF protection

*Existing infrastructure (pytest, conftest.py) covers framework setup.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Landing page renders institutional content at / | ONBRD-01 | Visual/layout verification | Navigate to /, verify hero, features, FAQ, CTA "Solicitar demonstracao" sections present. No signup/pricing elements. |
| Tour starts on first login after activation | ONBRD-03 | Visual/interaction verification | Activate account via invite link, verify guided tour (3-4 screens) appears, covers score/alertas/resumos/config. |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
