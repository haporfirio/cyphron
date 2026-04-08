---
phase: 9
slug: multi-tenant-foundation
status: draft
nyquist_compliant: true
wave_0_complete: false
created: 2026-04-06
updated: 2026-04-06
---

# Phase 9 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 8.x |
| **Config file** | `backend/pytest.ini` or `backend/pyproject.toml` |
| **Quick run command** | `cd backend && python -m pytest tests/ -x -q --timeout=30` |
| **Full suite command** | `cd backend && python -m pytest tests/ -v --timeout=60` |
| **Estimated runtime** | ~30 seconds |

---

## Sampling Rate

- **After every task commit:** Run `cd backend && python -m pytest tests/ -x -q --timeout=30`
- **After every plan wave:** Run `cd backend && python -m pytest tests/ -v --timeout=60`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | Coverage | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|----------|--------|
| 09-01-01 | 01 | 1 | TENANT-01 | T-09-01 | RLS policies restrict data to authenticated tenant | structural | Plan 01 Task 2 verify (migration file checks) | plan-verify | ⬜ pending |
| 09-01-02 | 01 | 1 | TENANT-02 | T-09-02 | client_users table maps auth.uid() to client_id | structural | Plan 01 Task 1 verify (model import check) | plan-verify | ⬜ pending |
| 09-02-01 | 02 | 2 | AUTH-01 | T-09-03 | Signup creates Supabase Auth + Client atomically | structural | Plan 02 Task 2 verify (route + dependency check) | plan-verify | ⬜ pending |
| 09-02-02 | 02 | 2 | AUTH-02 | T-09-04 | Email verification required before dashboard access | structural | Plan 02 Task 2 verify (deps.py contains email_confirmed_at check) | plan-verify | ⬜ pending |
| 09-02-03 | 02 | 2 | AUTH-03 | — | Password reset via email link works | manual | Manual verification (requires real Supabase email) | manual-only | ⬜ pending |
| 09-03-01 | 03 | 3 | AUTH-04 | T-09-05 | JWT validation + routes wired in React Router per D-05 | structural | Plan 03 Task 2 verify (App.tsx route check) | plan-verify | ⬜ pending |
| 09-03-02 | 03 | 3 | AUTH-05 | T-09-06 | Admin and client use separate auth flows with distinct roles | integration | `python -m pytest tests/test_dual_auth.py -v` | test-file | ⬜ pending |
| 09-04-01 | 04 | 3 | TENANT-03 | T-09-07 | Celery tasks filter by client_id with assert validation | unit | `python -m pytest tests/test_celery_isolation.py -v` | test-file | ⬜ pending |
| 09-04-02 | 04 | 3 | TENANT-04 | T-09-08 | Cross-tenant data leakage impossible in task processing | unit | `python -m pytest tests/test_celery_isolation.py -v` | test-file | ⬜ pending |
| 09-04-03 | 04 | 3 | D-04 | T-09-09 | Operator cannot access client security data | integration | `python -m pytest tests/test_dual_auth.py::test_operator_with_cookies_cannot_access_client_endpoints -v` | test-file | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

Test files created by plans:
- [x] `backend/tests/test_celery_isolation.py` — created by Plan 04 Task 2 (TENANT-03, TENANT-04)
- [x] `backend/tests/test_dual_auth.py` — created by Plan 04 Task 2 (AUTH-05, D-04)
- [x] `backend/tests/conftest.py` — updated by Plan 01 Task 3 (sample_client_user fixture)

Verification covered by plan `<verify>` blocks (no separate test file needed):
- TENANT-01 (RLS policies): Plan 01 Task 2 verify checks all 16 policy migrations exist with correct content. Full RLS integration testing requires live PostgreSQL with `authenticated` role, which is manual-only (see below).
- TENANT-02 (client_users mapping): Plan 01 Task 1 verify checks model imports correctly.
- AUTH-01 (signup): Plan 02 Task 2 verify checks route registration. Live Supabase integration is manual-only.
- AUTH-02 (email verification): Plan 02 Task 2 verify checks `email_confirmed_at` claim check in deps.py. Real email delivery is manual-only.
- AUTH-03 (password reset): Manual-only (requires real email delivery).
- AUTH-04 (JWT validation + routes): Plan 03 Task 2 verify checks routes wired in App.tsx.

Not created (rationale):
- `test_rls_isolation.py` — RLS policy testing requires a real PostgreSQL instance with `authenticated` role configured and `set_config` context. This is a Supabase-specific integration test that cannot run in the standard pytest suite with SQLite test DB. Covered by structural verification (migration file content checks) and manual-only verification below.
- `test_client_signup.py` — Signup calls Supabase Admin API which cannot be mocked meaningfully without the real service. Covered by structural route/schema verification in Plan 02.
- `test_email_verification.py` — Requires real email delivery. Manual-only.
- `test_password_reset.py` — Requires real email delivery. Manual-only.
- `test_jwt_middleware.py` — JWT validation is tested indirectly by test_dual_auth.py (tests invalid tokens, missing tokens, cookie vs Bearer separation). A dedicated file adds no value.
- `test_cross_tenant.py` — Cross-tenant isolation in Celery is tested by test_celery_isolation.py (assert guard). Full cross-tenant integration requires real multi-tenant DB state which is manual-only.

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| RLS policies enforce tenant isolation | TENANT-01 | Requires real PostgreSQL with `authenticated` role and `set_config` | 1. Connect as `authenticated` role 2. SET app.current_tenant = 1 3. Verify only tenant 1 data visible 4. Attempt cross-tenant access |
| Supabase custom access token hook | TENANT-01 | Requires Supabase Dashboard config | 1. Go to Supabase Dashboard > Auth > Hooks 2. Verify custom_access_token hook is active 3. Test with signup and check JWT claims |
| Email delivery | AUTH-02 | Requires real SMTP/Supabase email | 1. Create test account via signup 2. Check inbox for verification email 3. Click link and verify redirect |
| Password reset email | AUTH-03 | Requires real email delivery | 1. Request password reset 2. Check inbox for reset link 3. Use link to set new password |
| CF Access middleware exemption | AUTH-04 | Requires production Cloudflare tunnel | 1. Access /api/client/* without CF Access JWT 2. Verify Supabase Auth JWT is accepted 3. Verify /api/* (admin) still requires CF Access |
| Cross-tenant data isolation (full) | TENANT-04 | Requires multi-tenant DB with real data | 1. Create 2 test tenants 2. Login as tenant A 3. Verify cannot see tenant B data 4. Check RLS + application-level isolation |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or structural plan-verify coverage
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references (2 test files + conftest update)
- [x] No watch-mode flags
- [x] Feedback latency < 30s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
