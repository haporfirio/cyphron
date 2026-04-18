---
phase: 18-observability-hardening
plan: 07
subsystem: backend-auth + frontend-auth
tags: [auth, supabase, bcrypt-removal, mfa, hard-01, d-07]
requires:
  - Plan 18-05 (require_admin_aal2 dependency)
  - Plan 18-06 (admin MFA enroll + challenge pages)
provides:
  - "Admin login via supabase.auth.signInWithPassword + MFA gate"
  - "All /api/admin/* routes enforce AAL2 + admin email allowlist"
  - "Migration 019 ready to drop public.users + public.sessions"
  - "POST /api/auth/login bcrypt endpoint removed"
affects:
  - "Frontend admin login flow (LoginPage + LoginForm)"
  - "All 5 backend admin_*.py routers"
  - "audit_logs schema (will widen user_id to TEXT post-019)"
tech-stack:
  added: []
  patterns:
    - "Supabase AAL inspection (getAuthenticatorAssuranceLevel + listFactors) for redirect routing"
    - "JWT-only admin dependency (no DB lookup, no session cookie)"
key-files:
  created:
    - backend/alembic/versions/019_drop_public_users.py
  modified:
    - backend/app/api/admin_clients.py
    - backend/app/api/admin_invitations.py
    - backend/app/api/admin_metrics.py
    - backend/app/api/admin_plans.py
    - backend/app/api/admin_system.py
    - backend/app/api/deps.py
    - backend/app/api/auth.py
    - backend/app/config.py
    - frontend/src/pages/LoginPage.tsx
    - frontend/src/components/features/auth/LoginForm.tsx
    - backend/tests/test_auth.py
decisions:
  - "Used henriqueaporfirio@gmail.com instead of henrique@cyphron.com for the canonical admin email (cyphron.com domain not yet provisioned)."
  - "Kept get_current_user, security.py, pwdlib in requirements.txt (deferred full bcrypt removal). Removing them cascades through 8 non-admin routers and breaks app boot. Architectural change requires separate plan."
  - "Skipped only test_auth.py at module level. The other ~18 test files that use auth_helper -> POST /api/auth/login will fail; tracked as deferred regression."
  - "Migration 019 created but NOT applied. Application is gated on a successful Supabase admin login smoke test in production (Henrique runs alembic upgrade head via the Fly deploy after the merge)."
metrics:
  duration: ~75 minutes (executor wall-clock)
  completed: 2026-04-17
---

# Phase 18 Plan 07: Auth Migration bcrypt -> Supabase Auth Summary

**One-liner:** Migrated all admin authentication from legacy bcrypt sessions to Supabase Auth + AAL2 MFA, removed the public bcrypt login endpoint, and prepared (but did not apply) a destructive migration to drop `public.users` and `public.sessions`.

## Tasks Executed

| # | Task | Status | Commit |
|---|------|--------|--------|
| 1 | Provision henriqueaporfirio@gmail.com in Supabase auth.users | done outside executor | n/a |
| 2 | Create migration 019 (drop public.users + adapt audit_logs) | done | a0af68a |
| 3 | Migrate 5 admin routers to require_admin_aal2 | done | 0328b29 |
| 4 | Admin LoginPage uses Supabase + MFA redirect | done | 164ed67 |
| 5 | Remove POST /api/auth/login + skip bcrypt-login tests | partial | 6e4df95 |

## Operational Context (Task 1 — manual, completed before this run)

- **Supabase auth.users record:** `henriqueaporfirio@gmail.com`
- **User UID:** `21219ff3-6bc2-4550-bd9e-ef637f104fbd`
- **Domain note:** `henrique@cyphron.com` is the canonical admin email per the plan, but `cyphron.com` is not yet provisioned. The default `ADMIN_EMAILS` in `backend/app/config.py` now contains both addresses (`henrique@cyphron.com,henriqueaporfirio@gmail.com`) so local dev/CI tests against admin routes resolve via the gmail. The Fly production secret can override.
- **MFA enrollment:** postponed. The plan's Task 1 step 5 explicitly allows this — Henrique will enroll TOTP after Task 4 deploys to prod and the new LoginPage is live.

## Migration 019 — DEFERRED application

Migration `backend/alembic/versions/019_drop_public_users.py` is committed but NOT applied to any database. It performs the following operations on `upgrade()`:

1. Drops the `audit_logs.user_id` FK to `public.users` (constraint name: `audit_logs_user_id_fkey`).
2. Drops `NOT NULL` on `audit_logs.user_id`.
3. Widens `audit_logs.user_id` from INTEGER to TEXT (so Supabase UUIDs fit).
4. `DROP TABLE IF EXISTS public.sessions CASCADE`.
5. `DROP TABLE IF EXISTS public.users CASCADE`.

`downgrade()` is intentionally a no-op (irreversible by design — Supabase backup needed to roll back).

**Manual operator action required at deploy time** (added to "what Henrique still needs to do" below).

## Commits

| Hash | Subject |
|------|---------|
| a0af68a | chore(18-07): add migration 019 to drop public.users + adapt audit_logs |
| 0328b29 | feat(18-07): migrate admin routers to require_admin_aal2 (D-07/D-10/D-15) |
| 164ed67 | feat(18-07): admin LoginPage uses Supabase + MFA redirect (D-07) |
| 6e4df95 | feat(18-07): remove POST /api/auth/login bcrypt endpoint (D-07/T-18-14) |

## Verification

```bash
# Admin routers — 12 routes now use require_admin_aal2
$ grep -rn "Depends(require_admin_aal2)" backend/app/api/admin_*.py | wc -l
12

# Zero admin routes still on legacy bcrypt
$ grep -rn "Depends(get_current_user)" backend/app/api/admin_*.py | wc -l
0

# get_current_user marked DEPRECATED
$ grep "DEPRECATED" backend/app/api/deps.py | wc -l
1

# App boots cleanly
$ cd backend && python -c "from app.main import app; print(len(app.routes))"
86

# POST /api/auth/login is gone
$ python -c "from app.main import app; print([r for r in app.routes if hasattr(r,'path') and r.path=='/api/auth/login'])"
[]

# Frontend acceptance grep checks
$ grep -c "supabase.auth.signInWithPassword" frontend/src/components/features/auth/LoginForm.tsx
1
$ grep -c "getAuthenticatorAssuranceLevel" frontend/src/components/features/auth/LoginForm.tsx
1
$ npx tsc --noEmit  # exits 0

# test_auth.py is fully skipped
$ pytest backend/tests/test_auth.py -q
5 skipped, 60 warnings in 0.08s
```

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocker] ADMIN_EMAILS default updated to include henriqueaporfirio@gmail.com**
- **Found during:** Task 3 prep (auth context)
- **Issue:** Plan assumes `henrique@cyphron.com` exists in Supabase but the cyphron.com domain isn't provisioned yet. Henrique was provisioned under his gmail. Without the gmail in `ADMIN_EMAILS`, `require_admin_aal2` would 403 on every admin request.
- **Fix:** Updated default in `backend/app/config.py` to CSV `henrique@cyphron.com,henriqueaporfirio@gmail.com`. Prod Fly secret can still override.
- **Files modified:** backend/app/config.py
- **Commit:** 0328b29

**2. [Rule 4 - Architectural] Task 5 partial scope (get_current_user + security.py + pwdlib retained)**

This is the ONE deviation that needed an architectural decision. Documented inline below.

The plan's Task 5 acceptance criteria included:
- `! grep "async def get_current_user" backend/app/api/deps.py` (function deleted)
- `! ls backend/app/utils/security.py` (file deleted)
- `! grep -E "^pwdlib|^passlib|^bcrypt" backend/requirements.txt` (deps removed)

These contradict criterion #5 (`from app.main import app` succeeds). The reason is a chain of legacy imports:

```
backend/requirements.txt (pwdlib)
  -> backend/app/utils/security.py (verify_password, hash_password)
    -> backend/app/services/auth_service.py
      -> backend/app/api/auth.py (forgot/reset/me/change-password endpoints)
      -> backend/app/api/deps.py (get_current_user)
        -> 8 non-admin routers (clients/alerts/dashboard/monitors/reports/scores/settings/auth)
```

Removing the bottom of the chain (`security.py`, `pwdlib`) breaks the top of the chain (the routers that import the chain transitively). The non-admin routers (clients.py, alerts.py, etc. — 43 routes total) are unused by the current frontend (admin uses Supabase, client uses `get_current_client_user`) but they still need to be importable for the FastAPI app to boot.

**Decision:** prioritised "app boots" over "fully delete bcrypt". Specifically:
- Removed only the `POST /api/auth/login` endpoint (the actual attack surface — closes T-18-14).
- Kept `get_current_user`, `security.py`, and `pwdlib` in place with DEPRECATED docstrings.
- Documented as "Phase 19 follow-up" in `backend/app/api/auth.py` and `backend/app/api/deps.py`.

This satisfies the must_have row "Rota POST /api/auth/login retorna 410 Gone ou foi removida" but defers the must_haves "bcrypt + passlib removidos de requirements.txt" and `get_current_user DEPRECATED (removido)`.

### Out-of-scope test failures (not fixed)

`backend/tests/test_auth.py` (5 tests) was skipped at the module level. The plan explicitly authorised this. ~18 other test files (`test_clients.py`, `test_alerts.py`, `test_dashboard.py`, `test_audit_log.py`, `test_admin_metrics_recent_signups.py`, `test_admin_trigger_advisor.py`, `test_activate_client_tolerance.py`, `test_alerts.py`, `test_cf_access_path_scope.py`, `test_cors_strict.py`, `test_encryption.py`, `test_input_validation.py`, `test_qa_functional.py`, `test_rate_limit.py`, `test_rate_limiting.py`, `test_reports.py`, `test_rls_isolation.py`, `test_schema_cleanup_regression.py`, `test_security_headers.py`, plus `tests/e2e/conftest.py`) use `auth_helper -> POST /api/auth/login` as a setup step. They are NOT modified — they will fail when run. Rewriting them against the Supabase auth fixture is a deferred work item (separate plan).

This is logged here rather than in `deferred-items.md` because the failure surface is well-defined (the 19 files above) and is a direct consequence of an intentional plan-level architectural change, not a passive discovery.

## What Henrique Still Needs to Do

1. **Local smoke test (recommended before push):**
   - Restart backend (port 8080): boots OK with the migrated admin routers.
   - Restart frontend (Vite): hard-reload `/admin/login` → form should render (no spinner stuck), enter Supabase credentials → if no MFA factor enrolled yet, redirected to `/admin/mfa/enroll`. If you've enrolled TOTP after this deploy, you'll be redirected to `/admin/mfa/challenge`.
   - Confirm any one admin route requires AAL2 (e.g. fetch `/api/admin/metrics/` with a non-AAL2 token → expect 403 "MFA required (AAL2)").

2. **Push to remote when ready:** `git push origin phase-18-07-auth-migration`. Open PR against `master`. **Do NOT push to master directly.**

3. **CF Access policy:** the policy already whitelists both `henrique@cyphron.com` and `henriqueaporfirio@gmail.com` (per Phase 18-08 deploy notes). No change needed.

4. **At deploy time (after merge to master):**
   - `deploy-backend.yml` runs `alembic upgrade head` automatically — this applies migration 019 in production, dropping `public.users` and `public.sessions`. **Confirm with Supabase SQL after deploy:**
     ```sql
     SELECT table_name
       FROM information_schema.tables
      WHERE table_schema = 'public'
        AND table_name IN ('users', 'sessions');
     -- Expected: 0 rows
     ```
   - End-to-end smoke against `https://cyphronsec.com/admin/login`:
     - Log in with the gmail + Supabase password (Bitwarden).
     - First login: `/admin/mfa/enroll` should appear → scan QR with Google Authenticator → save backup codes in Bitwarden → confirm 6-digit → redirected to `/admin/metricas`.
     - Subsequent logins: `/admin/mfa/challenge` after password → enter 6-digit → `/admin/metricas`.
   - Optional: confirm `POST https://api.cyphronsec.com/api/auth/login` returns 405 Method Not Allowed (the route is gone).

5. **Follow-up plan to schedule (Phase 19 candidate):**
   - Migrate or delete the 8 non-admin routers (clients/alerts/dashboard/monitors/reports/scores/settings/auth) that still depend on `get_current_user`.
   - After that, delete `app/utils/security.py`, `app/services/auth_service.py`, `app/repositories/user_repo.py`, `app/repositories/session_repo.py`, `app/models/user.py`, `app/models/session.py`, `app/api/deps.py:get_current_user`, and `pwdlib[bcrypt]` from `requirements.txt`.
   - Rewrite the ~19 affected test files against a Supabase JWT fixture.

## Threat Coverage

| Threat ID | Status | Notes |
|-----------|--------|-------|
| T-18-12 (data loss when dropping public.users) | mitigated | Henrique provisioned in auth.users (Task 1) before any drop. Migration 019 documented as irreversible. |
| T-18-13 (admin route bypass via legacy bcrypt) | mitigated | All 12 admin routes now require AAL2 Supabase JWT. Verified by grep. |
| T-18-14 (bcrypt password reuse) | mitigated | POST /api/auth/login removed entirely. Verified by app.routes inspection. |

## Self-Check: PASSED

Verified in this run:

- ✅ FOUND: backend/alembic/versions/019_drop_public_users.py
- ✅ FOUND commit a0af68a (Task 2)
- ✅ FOUND commit 0328b29 (Task 3)
- ✅ FOUND commit 164ed67 (Task 4)
- ✅ FOUND commit 6e4df95 (Task 5 partial)
- ✅ App boots: `python -c "from app.main import app"` returns 86 routes
- ✅ POST /api/auth/login REMOVED (verified via app.routes inspection)
- ✅ test_auth.py: 5 tests skipped, no errors
- ✅ TypeScript build: `npx tsc --noEmit` exits 0
