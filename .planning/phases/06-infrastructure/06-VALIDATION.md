---
phase: 6
slug: infrastructure
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-26
---

# Phase 6 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 7.x (backend) |
| **Config file** | backend/pytest.ini |
| **Quick run command** | `cd backend && python -m pytest tests/ -x -q --timeout=30` |
| **Full suite command** | `cd backend && python -m pytest tests/ -v --timeout=60` |
| **Estimated runtime** | ~45 seconds |

---

## Sampling Rate

- **After every task commit:** Run `cd backend && python -m pytest tests/ -x -q --timeout=30`
- **After every plan wave:** Run `cd backend && python -m pytest tests/ -v --timeout=60`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 45 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 06-01-01 | 01 | 1 | INFRA-01 | integration | `pytest tests/test_supabase_connection.py` | ❌ W0 | ⬜ pending |
| 06-01-02 | 01 | 1 | INFRA-02 | integration | `pytest tests/test_database_pool.py` | ❌ W0 | ⬜ pending |
| 06-02-01 | 02 | 1 | INFRA-03 | unit | `pytest tests/test_cf_access_middleware.py` | ❌ W0 | ⬜ pending |
| 06-02-02 | 02 | 1 | INFRA-04 | unit | `pytest tests/test_rate_limiting.py` | ❌ W0 | ⬜ pending |
| 06-03-01 | 03 | 2 | INFRA-05 | integration | `pytest tests/test_docker_compose_prod.py` | ❌ W0 | ⬜ pending |
| 06-03-02 | 03 | 2 | INFRA-06 | unit | `pytest tests/test_health_endpoint.py` | ❌ W0 | ⬜ pending |
| 06-04-01 | 04 | 2 | INFRA-07 | integration | `pytest tests/test_client_model_fields.py` | ❌ W0 | ⬜ pending |
| 06-04-02 | 04 | 2 | INFRA-08 | integration | `pytest tests/test_celery_wan.py` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_supabase_connection.py` — stubs for INFRA-01
- [ ] `tests/test_database_pool.py` — stubs for INFRA-02
- [ ] `tests/test_cf_access_middleware.py` — stubs for INFRA-03
- [ ] `tests/test_rate_limiting.py` — stubs for INFRA-04
- [ ] `tests/test_docker_compose_prod.py` — stubs for INFRA-05
- [ ] `tests/test_health_endpoint.py` — stubs for INFRA-06
- [ ] `tests/test_client_model_fields.py` — stubs for INFRA-07
- [ ] `tests/test_celery_wan.py` — stubs for INFRA-08

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Cloudflare Access OTP login flow | INFRA-01 | Requires live Cloudflare Access policy + real email | 1. Navigate to dashboard URL 2. Verify CF Access login page appears 3. Enter email, receive OTP, authenticate |
| No inbound ports exposed on VPS | INFRA-05 | Requires live server with `nmap` scan | 1. Run `nmap -p- <vps-ip>` from external host 2. Verify only 443 (Cloudflare) or no ports open |
| Supabase automatic backups | INFRA-02 | Requires Supabase dashboard verification | 1. Check Supabase project settings 2. Verify PITR or daily backups enabled |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 45s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
