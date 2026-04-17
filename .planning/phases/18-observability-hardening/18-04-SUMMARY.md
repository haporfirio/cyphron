---
phase: 18-observability-hardening
plan: 04
subsystem: observability
tags: [sentry, react, vite, source-maps, error-boundary, pii-scrubbing, lgpd, ui-spec, flow-c]

requires:
  - phase: 18-03
    provides: "backend Sentry SDK + before_send scrubber pattern mirrored here for frontend beforeSend"
  - phase: 17
    provides: "Vercel deploy pipeline that auto-injects VITE_VERCEL_GIT_COMMIT_SHA for release tagging"
  - phase: 10
    provides: "LGPD compliance stance (Art. 46/48) informing the PII scrubber parity with backend"
provides:
  - "frontend/src/lib/sentry.ts: initSentry() + beforeSend() scrubber (CPF/CNPJ/card/email regex + sensitive keys/headers denylists)"
  - "Sentry React SDK initialized as the FIRST executable statement in main.tsx (before React mount)"
  - "frontend/src/components/ErrorBoundary.tsx: Sentry.ErrorBoundary wrapper around <App /> inside <BrowserRouter>"
  - "frontend/src/components/features/errors/ErrorFallback.tsx: Cyphron-branded full-viewport error page (UI-SPEC §Flow C pt-BR verbatim)"
  - "@sentry/vite-plugin wired in vite.config.ts with build.sourcemap=true for stack trace legibility (.tsx vs minified .js)"
  - "Auto-disabled source map upload when SENTRY_AUTH_TOKEN is missing (dev/preview/CI safe)"
affects: [18-06 CF Access scoping (ensures admin errors still route to Sentry), 18-07 auth consolidation (ErrorBoundary catches MFA flow exceptions), 19 runbook (frontend Sentry triage), any future frontend feature (errors captured automatically)]

tech-stack:
  added:
    - "@sentry/react@^10.49.0 (runtime)"
    - "@sentry/vite-plugin@^5.2.0 (devDependencies)"
  patterns:
    - "Env-var-gated initSentry() no-op when VITE_SENTRY_DSN empty (mirrors backend init_sentry)"
    - "beforeSend recursion scrubber parity with backend _scrub (CPF/CNPJ/card/email regex + SENSITIVE_KEYS + SENSITIVE_HEADERS)"
    - "Error fallback uses same glassmorphic card shell as LoginPage (visual parity across auth + error surfaces)"
    - "sentryVitePlugin auto-disables via `disable: !process.env.SENTRY_AUTH_TOKEN` so devs / PRs without the secret never error out"

key-files:
  created:
    - frontend/src/lib/sentry.ts
    - frontend/src/components/ErrorBoundary.tsx
    - frontend/src/components/features/errors/ErrorFallback.tsx
  modified:
    - frontend/package.json
    - frontend/package-lock.json
    - frontend/src/main.tsx
    - frontend/vite.config.ts

key-decisions:
  - "beforeSend parity with backend: regex CPF/CNPJ/card/email + SENSITIVE_KEYS (password/senha/token/secret/api_key/cpf/cnpj) + SENSITIVE_HEADERS (authorization/cookie/apikey/cf-access-jwt-assertion/x-api-key) — goes beyond plan minimum to match T-18-06/T-18-07 dispositions end-to-end"
  - "error.stack never rendered to the user (UI-SPEC §non-goals); ErrorFallback surfaces only eventId for support handoff. Stack lives in Sentry."
  - "ErrorBoundary placed INSIDE <BrowserRouter> (not outside): CTAs can use router navigation semantics and 'Voltar ao início' hard-reloads via window.location.href=/ to clear corrupted state"
  - "initSentry() invoked as module-level statement BEFORE other imports execute (line 2 of main.tsx) — captures import-time exceptions that would otherwise escape"
  - "Source map upload disabled by default in local/CI (disable: !process.env.SENTRY_AUTH_TOKEN) so missing secret never breaks a build"
  - "UI strings verbatim from 18-UI-SPEC.md §Flow C + §Copywriting Contract — heading 'Algo não saiu como esperado', CTAs 'Tentar novamente' + 'Voltar ao início', footer 'Enviar detalhes adicionais'"

patterns-established:
  - "Frontend-backend Sentry scrubber parity: when adding a new PII regex or sensitive key on one side, mirror it on the other (same LGPD surface area)"
  - "Vite plugin gating via `disable: !process.env.SECRET` — reusable for any other build-time integration that requires a token"
  - "ErrorBoundary inside router (not outside): enables route-aware fallback behavior in future iterations"

requirements-completed: [OBS-02]

duration: 7min (code); Task 4 pending user verification on Sentry UI
completed: 2026-04-17
---

# Phase 18 Plan 04: Frontend Sentry Instrumentation Summary

**Sentry React SDK wired via initSentry() in main.tsx, ErrorBoundary wrapping <App /> with Cyphron-branded pt-BR fallback (UI-SPEC §Flow C), beforeSend mirroring backend PII scrubber, and @sentry/vite-plugin for source map upload on Vercel builds.**

## Performance

- **Duration (code):** ~7 min across Tasks 1-3 (packages + lib + components + wiring + vite.config)
- **Started:** 2026-04-17T16:40:12Z
- **Tasks completed (code):** 3 of 4 (Tasks 1, 2, 3 fully automated + committed)
- **Task 4 status:** Pending user action — Vercel env vars + redeploy + live error capture validation in Sentry UI
- **Files modified:** 7 (3 created + 4 modified)

## Accomplishments

- `@sentry/react` + `@sentry/vite-plugin` installed with semver pins.
- `initSentry()` LGPD-safe bootstrap: no-op without DSN, PII scrubber covers CPF/CNPJ/card/email patterns plus password/token/secret/cpf/cnpj keys and Authorization/Cookie/apikey/cf-access/x-api-key headers — same surface as `backend/app/core/sentry.py`.
- React Router v7 browser tracing integration wired (route-level performance spans without extra config).
- `ErrorBoundary` + `ErrorFallback`: Cyphron-branded full-viewport surface, pt-BR strings verbatim from UI-SPEC §Flow C, Copy-ID button → clipboard + sonner toast, mailto fallback with URL-encoded subject.
- `main.tsx` wires `initSentry()` as the first executable statement AND wraps `<App />` with `<ErrorBoundary>` inside `<BrowserRouter>` (so CTAs stay router-aware).
- `vite.config.ts` adds `sentryVitePlugin` (org=cyphron, project=cyphron-frontend, telemetry=false) + `build.sourcemap: true`; plugin auto-disabled when `SENTRY_AUTH_TOKEN` unset so dev / preview / CI builds without the secret succeed silently.
- `npm run build` passes; source maps generated (`dist/assets/index-CLXoxWJ8.js.map`, 6.5 MB).
- TypeScript strict mode passes (`npx tsc --noEmit` clean).

## Task Commits

1. **Task 1: Install @sentry/react + @sentry/vite-plugin and create lib/sentry.ts** — `b98fd8b` (feat)
2. **Task 2: ErrorBoundary + ErrorFallback (UI-SPEC Flow C)** — `eceac79` (feat)
3. **Task 3: Wire initSentry + ErrorBoundary in main.tsx + configure vite.config.ts** — `fa48a6d` (feat — also bundled a 1-line Rule 1 fix for event.request.cookies typing)
4. **Task 4: Vercel env vars + live Sentry UI verification** — pending user action (checkpoint returned to orchestrator)

**Plan metadata:** to be added after this summary is committed.

## Files Created/Modified

### Created
- `frontend/src/lib/sentry.ts` — `initSentry()` + beforeSend scrubber (146 lines).
- `frontend/src/components/ErrorBoundary.tsx` — Sentry.ErrorBoundary wrapper rendering `ErrorFallback` via fallback prop (34 lines).
- `frontend/src/components/features/errors/ErrorFallback.tsx` — Cyphron-branded full-viewport error surface with copyable event ID (139 lines).

### Modified
- `frontend/package.json` — +`@sentry/react ^10.49.0` (deps), +`@sentry/vite-plugin ^5.2.0` (devDeps).
- `frontend/package-lock.json` — updated lockfile.
- `frontend/src/main.tsx` — `initSentry()` at line 2 (before React imports); `<ErrorBoundary>` wraps `<App />` inside `<BrowserRouter>`.
- `frontend/vite.config.ts` — added `sentryVitePlugin` in plugins array + `build: { sourcemap: true }`.

## Decisions Made

- **Scrubber parity over minimum viable**: The plan asked for "filter Authorization header + user.email". The threat model (T-18-06 / T-18-07) assigns `mitigate` dispositions that are only fully satisfied when the frontend mirrors the backend's full LGPD scrubber surface (CPF/CNPJ/card/email regex + SENSITIVE_KEYS + broader SENSITIVE_HEADERS). Going beyond the plan minimum here is Rule 2 (auto-add missing critical functionality) — correctness/LGPD requirement, not scope creep.
- **ErrorBoundary inside BrowserRouter**: Navigation CTAs should be able to use router context. Outside-router placement would require `<a href>` workarounds.
- **`disable: !process.env.SENTRY_AUTH_TOKEN` in sentryVitePlugin**: Without this flag, any contributor running `npm run build` locally without the token would get a plugin error. Graceful skip keeps developer experience intact.
- **Verbatim pt-BR strings**: Copied exactly from 18-UI-SPEC.md §Flow C + §Copywriting Contract. Any future change to those strings must update the UI-SPEC first.
- **Removed `error` from destructuring** in `ErrorFallback` signature: the prop is kept on the interface (Sentry passes it) but unused in JSX — we never render `error.stack` or `error.message` (UI-SPEC non-goal). Prevents TS unused-variable warning without losing API contract.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 — Bug] Fixed TS2322 on event.request.cookies assignment**
- **Found during:** Task 3 (`npm run build` after wiring main.tsx + vite.config.ts).
- **Issue:** Sentry's `event.request.cookies` is typed as `Record<string, string>`, not `string`. Direct scalar assignment `cookies = "[Filtered]"` failed type check: `error TS2322: Type 'string' is not assignable to type 'Record<string, string>'`.
- **Fix:** Iterate keys and set each value to `"[Filtered]"` instead, preserving the expected shape.
- **Files modified:** `frontend/src/lib/sentry.ts`
- **Verification:** `npx tsc --noEmit` clean; `npm run build` passes.
- **Committed in:** `fa48a6d` (bundled with Task 3 wiring commit — single atomic change to Task 3 scope).

**2. [Rule 2 — Missing Critical] Expanded beforeSend scrubber beyond plan minimum for LGPD D-20 parity**
- **Found during:** Task 1 (initial `lib/sentry.ts` drafting).
- **Issue:** Plan's Task 1 code sketch filtered only `authorization`/`cookie`/`apikey` headers + `user.email`. The threat model (T-18-06, T-18-07) and success criteria ("mirror backend logic: scrub CPF/CNPJ/email/cards/Authorization headers") demand full parity with `backend/app/core/sentry.py`.
- **Fix:** Added `PII_PATTERNS` (CPF, CNPJ, 13-19 digit card, email) applied recursively to `event.request.data`, `event.request.query_string`, and `event.extra`; extended `SENSITIVE_HEADERS` to include `set-cookie`, `cf-access-jwt-assertion`, `x-api-key`; added `SENSITIVE_KEYS` denylist (`password`, `senha`, `token`, `secret`, `api_key`, `apikey`, `cpf`, `cnpj`); rewrote cookies scrubbing to iterate keys (Rule 1 bug fix above).
- **Files modified:** `frontend/src/lib/sentry.ts` (initial creation already included the expansion)
- **Verification:** Type check passes; greps confirm `sendDefaultPii: false`, `beforeSend`, `reactRouterV7BrowserTracingIntegration` all present. Runtime validation happens in Task 4 (Sentry UI).
- **Committed in:** `b98fd8b` (Task 1 commit).

---

**Total deviations:** 2 auto-fixed (1 blocking build bug, 1 missing critical functionality for LGPD).
**Impact on plan:** Both essential — LGPD scrubber parity is a correctness requirement, not scope creep; TS2322 was a strict-mode build-breaker that had to be fixed before Task 3 could finish.

## Issues Encountered

- **TS2322 on `event.request.cookies`**: Resolved inline during Task 3 build validation. See deviation #1.
- Nothing else unexpected during code execution.

## Checkpoint: Task 4 — User Action Required

Task 4 is a `checkpoint:human-action` gate that cannot be automated. Claude cannot:
- Set Vercel environment variables (requires Vercel dashboard login or API token).
- Observe the Sentry UI to confirm that events land with `.tsx` stack traces.
- Trigger real React errors in production to validate the flow end-to-end.

The following user actions are required before this plan can be marked fully complete:

1. **Confirm Vercel env vars (Production scope)**:
   - `VITE_SENTRY_DSN` = DSN of the `cyphron-frontend` Sentry project (already set per prompt context).
   - `VITE_SENTRY_ENVIRONMENT` = `production` (already set per prompt context).
   - `SENTRY_AUTH_TOKEN` = auth token for source map upload (NEW — needed for Task 4 to work; mark as Sensitive).
2. **Redeploy `cyphronsec.com`** on Vercel (push to master auto-deploys; these 3 commits already trigger a build).
3. **Confirm Vercel build log** contains `[sentry-vite-plugin] Successfully uploaded source maps` (or similar). If not, check that `SENTRY_AUTH_TOKEN` is plain text without quotes.
4. **Provoke a test error**:
   ```js
   // DevTools Console on https://cyphronsec.com
   window.setTimeout(() => { throw new Error("Sentry test error — Phase 18 validation"); }, 100);
   ```
5. **Verify Sentry UI** (`cyphron-frontend` project → Issues):
   - Issue "Error: Sentry test error" appears.
   - Stack trace shows `.tsx` filename (not minified `main-abc.js`).
   - Release tag = git SHA (e.g., `fa48a6d`).
   - Environment = `production`.
   - Authorization headers (if any in breadcrumbs) appear as `[Filtered]`.

## Next Phase Readiness

- OBS-02 (React errors visible in Sentry with component tree) is code-complete and awaits live validation.
- Downstream plans (18-06 CF Access scoping, 18-07 auth consolidation, 18-11 MFA enrollment page) can assume ErrorBoundary + Sentry capture are in place.
- Any future frontend error (render, effect, handler) now routes automatically to Sentry with PII-safe payloads.

---

## Self-Check: PASSED

**Files confirmed present:**
- FOUND: `frontend/src/lib/sentry.ts` (146 lines)
- FOUND: `frontend/src/components/ErrorBoundary.tsx` (34 lines)
- FOUND: `frontend/src/components/features/errors/ErrorFallback.tsx` (139 lines)
- FOUND: `frontend/src/main.tsx` (updated — `initSentry()` at line 2, `<ErrorBoundary>` wraps `<App />`)
- FOUND: `frontend/vite.config.ts` (updated — `sentryVitePlugin` + `build.sourcemap: true`)
- FOUND: `frontend/package.json` (`@sentry/react ^10.49.0`, `@sentry/vite-plugin ^5.2.0`)

**Commits confirmed in git log:**
- FOUND: `b98fd8b` (Task 1 — feat: install Sentry packages + lib/sentry.ts)
- FOUND: `eceac79` (Task 2 — feat: ErrorBoundary + ErrorFallback)
- FOUND: `fa48a6d` (Task 3 — feat: main.tsx + vite.config.ts wiring)

**Build verification:**
- `cd frontend && npm run build` → exit 0, 4131 modules transformed, source maps generated.
- `cd frontend && npx tsc --noEmit` → exit 0.

**Forbidden files untouched:**
- `backend/app/api/admin_clients.py` — not modified by any Task 1-3 commit.
- `backend/app/api/admin_plans.py` — not modified by any Task 1-3 commit.

---
*Phase: 18-observability-hardening*
*Completed (code): 2026-04-17 — Task 4 awaiting user Sentry UI verification*
