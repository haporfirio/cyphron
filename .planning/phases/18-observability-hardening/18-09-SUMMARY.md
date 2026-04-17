---
phase: 18-observability-hardening
plan: 09
subsystem: backend-rate-limiting
tags: [rate-limit, slowapi, upstash, redis, hardening, HARD-01, D-27, T-18-17, T-18-18]
requires: [18-02]
provides:
  - "SlowAPI Limiter com storage_uri Upstash Redis compartilhado"
  - "Literal 5/15minutes em /api/auth/forgot-password (D-27 admin-hardening guardrail)"
  - "Literal 7/15minutes em /api/auth/login + /api/client/auth/signup (D-27)"
  - "Memory-storage swap em conftest para suite nao depender de Redis local"
affects:
  - backend/app/limiter.py
  - backend/app/api/auth.py
  - backend/app/api/client_api/auth.py
  - backend/tests/conftest.py
tech_stack:
  added: []
  patterns:
    - "SlowAPI storage_uri redis-backed (RESEARCH Pattern 7)"
    - "SlowAPI swallow_errors=True graceful fallback (RESEARCH Pitfall 9)"
    - "REDIS_URL prefix validation guard"
    - "conftest fixture storage swap for test isolation"
key_files:
  created: []
  modified:
    - backend/app/limiter.py
    - backend/app/api/auth.py
    - backend/app/api/client_api/auth.py
    - backend/tests/conftest.py
decisions:
  - "Dependency re-ordering: execute 18-09 BEFORE 18-07 while /api/auth/login bcrypt endpoint is still alive; apply 7/15min there too for now (will be removed entirely by 18-07)"
  - "Preserve /api/client/auth/validate-token at 20/15min (read-only invite-token lookup, legitimately higher than login cap)"
  - "Preserve /api/client/auth/activate at 5/15min (T-11-01 token brute-force protection; NOT a login endpoint)"
  - "Test env swaps Limiter storage to MemoryStorage via conftest fixture so suite never requires a running Redis (mirrors production swallow_errors behavior)"
metrics:
  duration_min: 9
  tasks_completed: 2
  tasks_total: 3
  files_modified: 4
  completed_at: "2026-04-17T18:06:46Z"
  status: partial_checkpoint
status: awaiting_checkpoint_task_3
---

# Phase 18 Plan 09: Rate Limit Hardening (D-27 + HARD-01) Summary

**One-liner:** SlowAPI Limiter now uses Upstash Redis shared storage with graceful in-memory fallback, and D-27 rate caps (5/15min on forgot-password, 7/15min on login/signup) are live in owned code; Supabase Auth native rate limit configuration pending user action on dashboard.

## Status

- Task 1 (Limiter storage_uri + swallow_errors + prefix validation): COMPLETE — commit `34d6142`
- Task 2 (Rate limit decorators on auth/login/forgot/signup routes + conftest memory-storage swap): COMPLETE — commit `1192c91`
- Task 3 (Supabase Auth dashboard: Sign-ins per hour per IP = 12): **AWAITING USER ACTION**

## Inventory: Auth Rate Limits (Final State)

| File | Route | Decorator | D-27 Mapping |
|------|-------|-----------|-------------|
| `backend/app/api/auth.py:28` | POST `/api/auth/login` (admin bcrypt) | `@limiter.limit("7/15minutes")` | D-27 admin login cap (transitional — deleted by 18-07) |
| `backend/app/api/auth.py:107` | POST `/api/auth/forgot-password` | `@limiter.limit("5/15minutes")` | **D-27 admin-hardening literal** (owned-code guardrail per ROADMAP Success Criterion #4) |
| `backend/app/api/auth.py:123` | POST `/api/auth/reset-password` | `@limiter.limit("5/15minutes")` | D-27 adjacency (anti brute-force of reset tokens) |
| `backend/app/api/auth.py:143` | PUT `/api/auth/change-password` | `@limiter.limit("5/15minutes")` | Authenticated route — preserved |
| `backend/app/api/client_api/auth.py:29` | POST `/api/client/auth/signup` | `@limiter.limit("7/15minutes")` | D-27 client login/signup cap |
| `backend/app/api/client_api/auth.py:73` | GET `/api/client/auth/validate-token` | `@limiter.limit("20/15minutes")` | Read-only invite lookup — legitimately higher |
| `backend/app/api/client_api/auth.py:96` | POST `/api/client/auth/activate` | `@limiter.limit("5/15minutes")` | T-11-01 invite-token brute-force protection |

## Artifacts

### `backend/app/limiter.py`
- Now receives `storage_uri=settings.REDIS_URL` (Upstash, `rediss://` TLS per RESEARCH Pitfall 9) — counters shared across Fly replicas/workers.
- `swallow_errors=True` keeps requests flowing when Redis blips.
- Prefix validation (`redis://` or `rediss://`) falls back to in-memory if URL is malformed (prevents silent `ConnectionError` loops).
- Preserves `_get_real_ip` CF-Connecting-IP trust logic (only when `Cf-Access-Jwt-Assertion` header is present).

### `backend/app/api/auth.py`
- `/api/auth/login` decorator now `7/15minutes` (was `10/15minutes`).
- `/api/auth/forgot-password` decorator now `5/15minutes` (was `3/15minutes`) — concretizes the literal `5/15minutes` value required by ROADMAP §Phase 18 Success Criterion #4 in greppable owned code.
- Reset-password / change-password preserved at `5/15minutes`.

### `backend/app/api/client_api/auth.py`
- `/api/client/auth/signup` decorator now `7/15minutes` (was `5/15minutes`) — matches D-27 client login/signup cap.
- Activate / validate-token decorators preserved.

### `backend/tests/conftest.py`
- `_reset_rate_limiter` fixture now swaps the Limiter's `_storage` + `_limiter` to `MemoryStorage` + `FixedWindowRateLimiter(memory)` for each test, restoring the Upstash-backed originals on teardown. Tolerates `ConnectionError` on reset (mirrors swallow_errors). This keeps the test suite runnable on machines without a local Redis — including CI.

## Verification

### Automated Tests

```bash
$ cd backend && python -m pytest tests/test_rate_limit.py -v --timeout=60
tests/test_rate_limit.py::test_client_login_limit_7_per_15min PASSED     [ 50%]
tests/test_rate_limit.py::test_forgot_password_limit_5_per_15min PASSED  [100%]
================= 2 passed, 61 warnings in 2.32s =================
```

Both Wave 0 rate-limit tests (from Plan 18-02) now GREEN:
- `test_client_login_limit_7_per_15min` — 7 POSTs to `/api/auth/login`, 8th returns 429.
- `test_forgot_password_limit_5_per_15min` — 5 POSTs to `/api/auth/forgot-password`, 6th returns 429.

### Literal Presence (ROADMAP Success Criterion #4)

```bash
$ cd backend && grep -rq '"5/15minutes"' app/api/ && echo FOUND_5
FOUND_5
$ cd backend && grep -rq '"7/15minutes"' app/api/ && echo FOUND_7
FOUND_7
```

Both values present in owned code.

### Runtime (Production — deferred to next deploy)

Not executed during this plan because backend deploy is separate from the commit that introduces the changes. After the next deploy, the following should return `200 200 200 200 200 429`:

```bash
for i in 1 2 3 4 5 6; do
  curl -o /dev/null -s -w "%{http_code}\n" \
    -X POST https://api.cyphronsec.com/api/auth/forgot-password \
    -H "Content-Type: application/json" \
    -d '{"email":"test@example.com"}'
done
```

Operator should run this post-deploy and append output to Bitwarden entry "Cyphron — Phase 18 rate limit probe".

## Deviations from Plan

### Adaptação de execução (Plan depends_on reordering)

O plan declara `depends_on: [18-02, 18-07]` mas 18-07 ainda não rodou. Ajuste aplicado conforme briefing do executor:

- 18-02 (test scaffolding) **está** pronto — `test_forgot_password_limit_5_per_15min` e `test_client_login_limit_7_per_15min` estão no arquivo, os dois testes agora passam GREEN.
- 18-07 (auth migration para Supabase + remoção de `/api/auth/login` bcrypt) **não** rodou. Endpoint `/api/auth/login` ainda está vivo.
- Ajuste: aplicado `@limiter.limit("7/15minutes")` em `/api/auth/login` agora. Quando 18-07 for executado e remover o endpoint, o decorator vai junto — não há conflito.

### Auto-fixed Issues

**1. [Rule 3 — Blocking] Test fixture connects to localhost:6379 in CI/dev without Redis**
- **Found during:** Task 1 verify step (`pytest tests/test_rate_limit.py`).
- **Issue:** After moving Limiter to `storage_uri=settings.REDIS_URL` (default `redis://localhost:6379/0`), the autouse fixture `_reset_rate_limiter` called `limiter.reset()` which hit Redis and raised `ConnectionError: 10061`. `swallow_errors=True` only protects runtime `Limiter.limit()` decorator path, not administrative storage ops like `.reset()`.
- **Fix:** Modified `backend/tests/conftest.py::_reset_rate_limiter` to swap `limiter._storage` + `limiter._limiter` to `MemoryStorage` + `FixedWindowRateLimiter(memory)` for each test, and restore originals after the test. Tolerates `ConnectionError` on reset calls.
- **Files modified:** `backend/tests/conftest.py` (committed in Task 2 commit `1192c91`).

### Out-of-Scope Discoveries (logged, not fixed)

- `backend/tests/test_activate_client_tolerance.py` + other unrelated suites timeout when Redis is unavailable — but the Redis path they hit is the **Celery backend** for task dispatch (`celery/backends/redis.py`), NOT the SlowAPI limiter. This is pre-existing infrastructure behavior not caused by this plan. Logged as deferred.
- Log to `.planning/phases/18-observability-hardening/deferred-items.md` if re-surface.

## Known Stubs

None — all changes are concrete and verifiable.

## Threat Flags

None introduced. Plan threat model (T-18-17 brute force, T-18-18 unshared counter) is **mitigated** by this plan exactly as designed.

## Self-Check (Tasks 1 + 2): PASSED

| Item | Status |
|------|--------|
| `backend/app/limiter.py` exists + import ok | FOUND |
| `backend/app/api/auth.py` contains `"5/15minutes"` | FOUND |
| `backend/app/api/auth.py` contains `"7/15minutes"` | FOUND |
| `backend/app/api/client_api/auth.py` contains `"7/15minutes"` | FOUND |
| `backend/tests/conftest.py` swap fixture active | FOUND |
| Commit `34d6142` in git log | FOUND |
| Commit `1192c91` in git log | FOUND |
| `test_rate_limit.py` pytest run — 2 passed | PASSED |

Task 3 remains awaiting user action in Supabase dashboard (checkpoint:human-action). Full plan self-check closes when user confirms.

## Task 3 — Awaiting User Action

### What to do

1. **Supabase Dashboard → Project Cyphron Prod → Settings → Authentication → Rate Limits**
2. Change **Sign-ins per hour per IP** from default `30` to **`12`** (≈3/15min, tighter than our 5/15min guardrail to compensate for the lack of owned-code proxy for `signInWithPassword`).
3. Keep defaults on:
   - Token refreshes per 5 minutes per user (150).
   - Email signups per hour per email.
   - Email sent per hour (free tier limit).
4. Click **Save**.
5. Document the final settings in Bitwarden entry **"Cyphron — Supabase Auth Rate Limits"** with timestamp.
6. (Optional) Manual test from an incognito browser:
   - Try 13 wrong-password logins at `https://cyphronsec.com/admin/login` within an hour.
   - Expect the 13th to return the "Muitas tentativas" UI error (mapped from HTTP 429 by `LoginForm.tsx`, per Plan 18-07 groundwork).
   - If Supabase caches internally and the 13th doesn't clearly 429, record "configured per docs, not E2E tested" — acceptable because rate-limit algorithm is dashboard-side.
7. Reference: https://supabase.com/docs/guides/auth/auth-rate-limits

### How to resume

Reply **`ok`** (or the auto-resume equivalent) to the orchestrator with:
- Confirmation that Sign-ins per hour per IP is `12`.
- Screenshot of the Rate Limits settings page (OK to redact project URL).
- Bitwarden entry created.

The continuation agent will:
- Append Task 3 completion + screenshot link to this SUMMARY.
- Append `Self-Check: PASSED`.
- Mark plan 18-09 complete in STATE.md + ROADMAP.md.
- Remove the `[deploy-ready] Rate limiting: change from 100/15min (dev) to 5/15min (prod)` pending todo from STATE.md.

## Commits

- `34d6142` — feat(18-09): use Upstash Redis storage + swallow_errors in SlowAPI Limiter
- `1192c91` — feat(18-09): enforce D-27 rate limits on auth/login/signup/forgot routes

## References

- Plan: `.planning/phases/18-observability-hardening/18-09-PLAN.md`
- Research: `.planning/phases/18-observability-hardening/18-RESEARCH.md` §Pattern 7 + §Pitfall 9
- Patterns: `.planning/phases/18-observability-hardening/18-PATTERNS.md` §backend/app/limiter.py
- Context: `.planning/phases/18-observability-hardening/18-CONTEXT.md` §D-27
- Supabase docs: https://supabase.com/docs/guides/auth/auth-rate-limits
