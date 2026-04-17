---
phase: 18-observability-hardening
plan: 03
subsystem: observability
tags: [sentry, fastapi, celery, starlette, pii-scrubbing, lgpd, release-tracking]

requires:
  - phase: 18-02
    provides: "test_sentry_init.py RED skeletons (4 tests) to flip GREEN"
  - phase: 18-01
    provides: "schema cleanup unblocking GET /api/admin/clients/ so first Sentry event is not a 500-loop"
  - phase: 17
    provides: "deploy-backend.yml workflow that we extend with --stage SENTRY_RELEASE step"
provides:
  - "backend/app/core/sentry.py: init_sentry() + before_send() + _scrub() LGPD-safe pipeline"
  - "Sentry SDK initialized as the FIRST module-level call in app/main.py"
  - "PII scrubber: CPF/CNPJ/card/email regex + password/token/secret/cpf/cnpj key allowlist + authorization/cookie/cf-access-jwt header allowlist"
  - "Drops environment=local events (no dev laptop noise to SaaS)"
  - "SENTRY_RELEASE auto-staged to github.sha on every backend deploy (workflow patch)"
  - "4 GREEN Sentry init smoke tests"
affects: [18-04 frontend Sentry (mirrors PII approach), 18-07 auth consolidation (relies on capture path), 19 runbook (Sentry triage), Stripe webhook observability]

tech-stack:
  added: ["sentry-sdk[fastapi,celery,starlette]>=2.56.0 (Task 1 commit 3652d06)"]
  patterns:
    - "Module-level idempotent init gated on empty DSN (mirrors cf_access.py env-gated no-op)"
    - "Recursive _scrub(obj) returning sanitized copies (dict/list/str traversal)"
    - "before_send pipeline hook that DROPS local events instead of scrubbing"
    - "--stage secret injection in deploy workflow (atomic release tagging)"

key-files:
  created:
    - backend/app/core/__init__.py
    - backend/app/core/sentry.py
  modified:
    - backend/app/main.py
    - backend/app/config.py (Task 1 — SENTRY_DSN/ENV/RELEASE added)
    - backend/requirements.txt (Task 1 — sentry-sdk pinned)
    - .github/workflows/deploy-backend.yml (Task 4 — release staging step)

key-decisions:
  - "LGPD (D-20): scrub at ORIGIN (before_send) — not relying on send_default_pii=False alone because FastAPI Pydantic ValidationError serializes body into request.data bypassing the SDK filter"
  - "Drop (return None) events when environment=local — laptop crashes never reach SaaS"
  - "Headers redacted wholesale (authorization/cookie/cf-access-jwt-assertion/x-api-key) — no value-level regex needed"
  - "release=settings.SENTRY_RELEASE or None — SDK handles None by auto-detecting from git if available, otherwise untagged (not crash)"
  - "flyctl secrets set --stage in CI: SENTRY_RELEASE applied atomically with the next deploy, no extra redeploy"

patterns-established:
  - "init_sentry() first-line import in main.py: captures import-time exceptions (before any project module loads)"
  - "_PII_PATTERNS registry: central list of regex for Brazilian PII (CPF/CNPJ/card/email) reusable by other scrubbing pipelines"
  - "_SENSITIVE_KEYS + _SENSITIVE_HEADERS: denylists that scale by adding one entry (not rewriting scrub logic)"

requirements-completed: [OBS-01]

duration: ~12min
completed: 2026-04-17
---

# Phase 18 Plan 03: Sentry Backend Init + LGPD PII Scrubber Summary

**Sentry Python SDK wired into FastAPI + Celery + Starlette with before_send pipeline scrubbing Brazilian PII (CPF/CNPJ/card/email) + sensitive keys (password/token/secret) + Authorization/Cookie headers, and release tagging auto-injected from github.sha on every Fly deploy.**

## Performance

- **Duration:** ~12 min (Tasks 1+2+4 automated; Task 3 is a blocking checkpoint for manual Sentry SaaS verification)
- **Started:** 2026-04-17T14:00:00Z (approx)
- **Completed (code):** 2026-04-17T14:12:00Z (approx)
- **Tasks:** 3/4 automated (Task 3 requires user verification in Sentry UI)
- **Files modified:** 5 (2 created, 3 modified)

## Accomplishments

- `backend/app/core/sentry.py` (164 lines) exposes `init_sentry()`, `before_send(event, hint)`, and recursive `_scrub(obj)` with regex + key + header denylists.
- `backend/app/main.py` now starts by calling `init_sentry()` as the very first statement so import-time exceptions in downstream routers are captured by Sentry (no-op when `SENTRY_DSN` is empty — local dev stays silent).
- Three integrations attached explicitly: `FastApiIntegration(transaction_style="endpoint")`, `StarletteIntegration(transaction_style="endpoint")`, `CeleryIntegration()`.
- `send_default_pii=False`, `traces_sample_rate=0.1`, `profiles_sample_rate=0.0`, `ignore_errors=["KeyboardInterrupt"]` — free-tier-friendly config that complies with D-20.
- `.github/workflows/deploy-backend.yml` adds a pre-deploy step running `flyctl secrets set SENTRY_RELEASE="${{ github.sha }}" -a cyphron-backend --stage` so the release tag lands with the same deployment image (no double-deploy).
- All 4 tests in `backend/tests/test_sentry_init.py` flip from SKIP (RED) to PASS (GREEN).

## Task Commits

1. **Task 1: Install sentry-sdk + add SENTRY_* settings** — `3652d06` (chore) — landed before this executor run (config.py + requirements.txt)
2. **Task 2: Create app/core/sentry.py + wire init_sentry() in main.py** — `7e9f8d5` (feat)
3. **Task 3: Provision Sentry account + DSN + verify capture in prod** — BLOCKING CHECKPOINT — user action pending (see below)
4. **Task 4: Inject SENTRY_RELEASE=github.sha in deploy workflow** — `bb15866` (ci)

**Plan metadata:** pending (after checkpoint resolution)

## Files Created/Modified

- `backend/app/core/__init__.py` — new package marker
- `backend/app/core/sentry.py` — Sentry bootstrap + PII scrubber (164 lines, 3 functions, LGPD-compliant)
- `backend/app/main.py` — `init_sentry()` now the first module-level statement (above `import logging`)
- `backend/app/config.py` — Task 1 (prior commit): `SENTRY_DSN: str = ""`, `SENTRY_ENVIRONMENT: str = "production"`, `SENTRY_RELEASE: str = ""`
- `backend/requirements.txt` — Task 1 (prior commit): `sentry-sdk[fastapi,celery,starlette]>=2.56.0`
- `.github/workflows/deploy-backend.yml` — pre-deploy `flyctl secrets set SENTRY_RELEASE ... --stage`

## Decisions Made

- Followed RESEARCH.md §Pattern 1 verbatim for regex patterns, headers, and keys — only swapped `os.environ.get(...)` for `from app.config import settings` so pydantic-settings validates the DSN centrally.
- Used `logger.info` for both "Sentry disabled" and "Sentry initialized" so ops can grep Fly logs at boot to confirm the SDK path actually ran. This was not explicit in the plan but fits the project's existing `cf_access.py` convention.
- Task 3 (provisioning) is delegated as a checkpoint because the user confirmed in the objective that the Sentry account was already created and `SENTRY_DSN` is already set as a Fly secret. The remaining manual work is limited to:
  1. Push master so the deploy workflow runs and the new `app/core/sentry.py` ships.
  2. Trigger a test error against production.
  3. Inspect the Sentry UI to confirm the event is captured with `environment=production`, release SHA, and `password=[Filtered]`.

## Deviations from Plan

None - plan executed exactly as written. All acceptance criteria for Tasks 1, 2, and 4 met on first pass.

Minor stylistic additions (not deviations):

- Added module docstring explaining WHY `send_default_pii=False` alone is insufficient (Pydantic ValidationError bypass) — aids runbook / Phase 19 documentation.
- `isinstance(req.get("headers"), dict)` and `isinstance(event.get("user"), dict)` guards in `before_send` prevent AttributeError if a future integration sends a non-dict shape.

## Issues Encountered

None. Tests went 4/4 GREEN on first run. `from app.main import app` succeeds without side effects (init_sentry is a silent no-op locally because `SENTRY_DSN` is unset in dev).

## User Setup Required

**CHECKPOINT: Task 3 — Verify Sentry capture in production.**

The code is ready to ship. The user already created the Sentry project, copied the DSN, and set it as a Fly secret (per the executor prompt). The remaining manual actions are pure verification:

1. `git push` master (this commits + the 18-04 frontend Sentry plan) → GitHub Actions runs `deploy-backend.yml` → new image ships with `app/core/sentry.py` + `SENTRY_RELEASE=<sha>` staged.
2. Once deploy completes, trigger a test exception:
   ```bash
   curl -X POST https://api.cyphronsec.com/api/auth/login \
     -H 'Content-Type: application/json' \
     -d 'not-json'
   ```
   (Pydantic raises `ValidationError` → SDK captures in ≤30 s.)
3. Open Sentry → Issues (project `cyphron-backend`) → confirm:
   - Issue appears with stack trace and `environment=production`.
   - Release is tagged with the commit SHA.
   - If the payload surface includes a `password` field, its value reads `[Filtered]` (not plaintext).
   - Authorization header (if present) reads `[Filtered]`.
4. Verify secrets:
   ```bash
   flyctl secrets list -a cyphron-backend | grep -E "SENTRY_(DSN|ENVIRONMENT|RELEASE)"
   ```
   → expect 3 entries.

If any of the above fails, reopen this plan's checkpoint with the failure mode and we will diagnose `before_send` behavior against the live payload.

## Next Phase Readiness

Ready for **18-04 (Frontend Sentry + ErrorBoundary)**. Same PII approach (scrubber via `beforeSend` hook) can now be mirrored on the React SDK. Phase 18-04 will also benefit from the CI pattern established here (release staging via `github.sha` / `VITE_VERCEL_GIT_COMMIT_SHA`).

Phase 19 runbook will reference `app/core/sentry.py` as the canonical "where PII scrubbing happens" and `deploy-backend.yml` as the canonical "how release tags reach Sentry."

## Self-Check

- backend/app/core/sentry.py — FOUND (164 lines, 3 functions)
- backend/app/core/__init__.py — FOUND
- backend/app/main.py (init_sentry first line) — VERIFIED (`from app.core.sentry import init_sentry` on line 1, `init_sentry()` on line 3)
- .github/workflows/deploy-backend.yml (SENTRY_RELEASE step) — VERIFIED (yaml.safe_load OK; step named "Stage SENTRY_RELEASE=commit SHA")
- Commit 3652d06 — FOUND (Task 1 — chore sentry-sdk + settings)
- Commit 7e9f8d5 — FOUND (Task 2 — feat wire init_sentry)
- Commit bb15866 — FOUND (Task 4 — ci SENTRY_RELEASE stage)
- pytest backend/tests/test_sentry_init.py — 4 passed, 0 skipped, 0 failed

## Self-Check: PASSED

---
*Phase: 18-observability-hardening*
*Completed (code): 2026-04-17*
*Checkpoint pending: Task 3 (user verifies Sentry UI after next deploy)*
