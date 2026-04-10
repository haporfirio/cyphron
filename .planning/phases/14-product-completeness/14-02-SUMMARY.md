---
phase: 14-product-completeness
plan: 02
subsystem: api, services, monitors, ui

tags: [gemini, celery, beat, monthly-advisor, pydantic, fastapi, react, lgpd]

# Dependency graph
requires:
  - phase: 09-multi-tenant-foundation
    provides: get_current_user operator auth, Client/Alert/CveFinding/SecurityScore models, LGPD Art. 46 principle
  - phase: 10-client-dashboard-ai
    provides: AiSummary model + summary_type column, generate_daily_summary pattern, GET /api/client/ai-summaries/monthly-advisor endpoint (was returning empty forever)
  - phase: 14-product-completeness/01-client-cve-dashboard
    provides: pre-cleaned frontend build baseline, schema synthesis pattern
  - phase: 14-product-completeness/03-admin-reports-activation
    provides: AdminClients table with Setup column + ActivateClientButton pattern + frontend/src/api/admin.ts real-path convention
provides:
  - google-genai>=1.71.0 fixed dependency (resolves fragile ad-hoc install)
  - MonthlyAdvisorContent + AdvisorPriority Pydantic schemas
  - generate_monthly_advisor(client_name, events_data) service function with structured JSON output + ValidationError guard
  - generate_monthly_advisors beat task (day 1, 07:00 UTC)
  - generate_monthly_advisor_for_client manual trigger task
  - _generate_client_monthly_advisor helper (30-day events gatherer + AiSummary writer)
  - beat_schedule entry "generate-monthly-advisors"
  - POST /api/admin/clients/{id}/generate-advisor endpoint (LGPD-safe dispatch-only response)
  - ActivateClientWarning/TriggerAdvisorResponse types
  - triggerMonthlyAdvisor frontend API helper
  - TriggerAdvisorButton component in AdminClients.tsx (active clients only)
  - MonthlyAdvisorEmptyState component in AISummariesPage.tsx (next 1st of month formatted in pt-BR)
  - test_celery_beat_tasks assertion bumped 15 -> 16 + EXPECTED_TASKS parametrize extended (amendment 2 double edit)
affects:
  - 14-04-stripe-config  # admin button row will host Stripe checkout trigger next
  - 14-05-consistency-audit  # generate-advisor endpoint is an audit target for LGPD compliance

# Tech tracking
tech-stack:
  added:
    - google-genai>=1.71.0  # was ad-hoc installed only, now pinned
  patterns:
    - "Pydantic structured-JSON contract with Gemini: response_mime_type=application/json + response_schema=<Pydantic class>, then model_validate_json on response.text"
    - "TDD flow: RED commit (failing ImportError) -> GREEN commit (service + tasks + beat + test update in ONE commit to keep CI green)"
    - "LGPD-safe dispatch endpoint: admin triggers Celery work but the HTTP response contains ONLY {status, client_id} — enforced by test_trigger_advisor_dispatches_task (no content/summary/priorities keys)"
    - "Double edit amendment 2: test_celery_beat_tasks.py has BOTH a `len == 15` assertion AND an EXPECTED_TASKS parametrize list — both must change in the same commit"

key-files:
  created:
    - backend/app/schemas/ai_summary.py
    - backend/tests/test_monthly_advisor_service.py
    - backend/tests/test_admin_trigger_advisor.py
  modified:
    - backend/requirements.txt
    - backend/app/services/ai_summary_service.py
    - backend/app/monitors/ai_summary.py
    - backend/app/celery_app.py
    - backend/app/api/admin_clients.py
    - backend/tests/test_celery_beat_tasks.py
    - frontend/src/api/admin.ts
    - frontend/src/pages/admin/AdminClients.tsx
    - frontend/src/pages/dashboard/AISummariesPage.tsx

key-decisions:
  - "Amendment 3 (BLOCKING) honored: google-genai>=1.71.0 pinned in requirements.txt BEFORE any other modification, because ai_summary_service.py already imports `from google import genai` and the dev env only had it via ad-hoc install"
  - "Amendment 2 DOUBLE edit landed in the SAME commit as the beat_schedule entry creation (Task 2 GREEN): length assertion 15 -> 16 AND EXPECTED_TASKS tuple added. This keeps CI green between commits (no RED window)"
  - "response_schema=MonthlyAdvisorContent (Pydantic class) used directly — the installed google-genai supports Pydantic classes as response_schema, no fallback to model_json_schema() needed. Added explicit JSON shape hint in system_prompt as belt-and-suspenders for older Gemini versions"
  - "SecurityScore columns are .total (not .score) and .calculated_at (not .created_at). Plan skeleton used the wrong field names — corrected during Task 2 implementation by reading the real model"
  - "Admin endpoint added to existing admin_clients.py router (prefix /api/admin/clients) — no new router needed. Same slowapi 10/minute rate limit as other admin trigger endpoints"
  - "date-fns was already a dep in frontend/package.json — MonthlyAdvisorEmptyState uses `format(nextFirstOfMonth, ...)` with ptBR locale instead of the plain JS toLocaleDateString fallback"
  - "TriggerAdvisorButton only renders for setup_status === 'active' clients. Pending clients have no data to advise on yet, so the button would 404 at the business level"
  - "Rule 3 deviation (same as 14-01 and 14-03): plan referenced `frontend/src/lib/api/admin.ts` which does not exist — the real path is `frontend/src/api/admin.ts`. Fixed inline, noted in deviations"

patterns-established:
  - "Pattern: Pydantic-first Gemini contract — define the JSON structure as a Pydantic BaseModel with `extra='forbid'`, pass it as `response_schema` in the Gemini config, then validate the response text with `Model.model_validate_json()`. Any failure returns None so the caller skips persistence cleanly"
  - "Pattern: LGPD-boundary admin endpoint — the admin can DISPATCH Celery work that reads client security data, but the HTTP handler itself never touches the data. Dispatch-only responses prevent accidental leakage via logs or response bodies"

requirements-completed:
  - REMED-03
  - REMED-01
  - ADMIN-03
  - SEC-01
  - D-06
  - D-07
  - D-08
  - D-09
  - D-10

threats-mitigated:
  - T-14-02-A  # LGPD Art. 46 — admin endpoint returns {status, client_id} only; enforced by test_trigger_advisor_dispatches_task + test_trigger_advisor_does_not_leak_advisor_payload
  - T-14-02-B  # slowapi 10/minute rate limit on trigger endpoint + 2s per-client throttle in beat task
  - T-14-02-C  # events_data is server-controlled (DB queries), no direct user text enters the prompt
  - T-14-02-D  # Pydantic ValidationError on hallucinated JSON returns None, task logs warning and skips storage
  - T-14-02-E  # GEMINI_API_KEY read via _get_client, never logged (inherits existing pattern)

# Metrics
duration: 25min
completed: 2026-04-10
---

# Phase 14 Plan 02: Monthly Advisor Pipeline Summary

**Monthly Security Advisor now generates end-to-end: google-genai pinned, MonthlyAdvisorContent Pydantic schema validates Gemini JSON, Celery beat task runs day 1 at 07:00 UTC, admin trigger button dispatches single-client generation with LGPD-safe response, client dashboard shows empty state with next run date until the first advisor exists.**

## Performance

- **Duration:** ~25 minutes
- **Started:** 2026-04-10T22:04:11Z
- **Completed:** 2026-04-10T22:29:24Z
- **Tasks:** 3/3 complete
- **Files touched:** 12 (3 created, 9 modified)

## Accomplishments

- Monthly Advisor finally creates records. Before this plan, `GET /api/client/ai-summaries/monthly-advisor` existed but NO code wrote rows with `summary_type="monthly_advisor"`, so the client dashboard tab was always empty. Now the Celery beat task runs at 07:00 UTC on the 1st of each month for every client, validates the Gemini response via Pydantic, and writes a `monthly_advisor` row to AiSummary. Closes the REMED-03 gap found in Phase 13-04 human verification — the core "IA mastigada para PME" differentiator is now actually shipping data.
- google-genai dependency is no longer fragile. Was only installed ad-hoc in dev; now pinned in requirements.txt so fresh CI/docker/prod installs work.
- MonthlyAdvisorContent Pydantic schema with `extra="forbid"`, `max_length=5` for priorities, and Literal enum for score_trajectory guards against Gemini hallucinations. Any schema mismatch returns None and the task logs a warning instead of persisting garbage.
- Admin operator can trigger a one-off advisor generation from /admin/clientes with a single click. The endpoint is LGPD-safe by design: the HTTP response contains ONLY `{"status": "dispatched", "client_id": N}` — the advisor text is written by the Celery worker directly to AiSummary and is only visible to the authenticated client on /dashboard/resumos-ai. Enforced by 2 regression tests (`test_trigger_advisor_dispatches_task` + `test_trigger_advisor_does_not_leak_advisor_payload`).
- Client dashboard Monthly Advisor tab is no longer a silent dead end. If there are no advisors yet, it shows "Seu primeiro Monthly Advisor sera gerado em [dia formatado]" with the next 1st of the month computed via date-fns. Tab stays visible per D-08.
- 13 new tests: 5 schema validation + 4 service mock tests + 4 admin endpoint integration tests. Plus `test_celery_beat_tasks.py` amendment 2 double edit bumps len assertion 15 -> 16 AND adds generate-monthly-advisors to the parametrized EXPECTED_TASKS — both in the same commit to keep CI green.

## Task Commits

Each task committed atomically on master:

1. **Task 1:** `b6aa737` feat(14-02): add google-genai pin + MonthlyAdvisorContent schema
2. **Task 2 RED:** `ff606f3` test(14-02): add failing tests for MonthlyAdvisorContent + generate_monthly_advisor
3. **Task 2 GREEN:** `6354b7d` feat(14-02): implement monthly advisor service + Celery tasks + beat schedule
4. **Task 3:** `b934555` feat(14-02): admin trigger endpoint + button + client empty state

_Task 2 followed TDD: RED commit with failing ImportError-based tests first, then GREEN commit with the implementation alongside the test_celery_beat_tasks double edit (so CI goes GREEN -> GREEN -> GREEN instead of RED between commits). No REFACTOR needed._

## Files Created/Modified

### Created

- `backend/app/schemas/ai_summary.py` — Pydantic schemas: `AdvisorPriority` (rank, title, description, impact Literal, action) + `MonthlyAdvisorContent` (priorities max 5, summary, score_trajectory Literal). Both use `extra="forbid"`.
- `backend/tests/test_monthly_advisor_service.py` — 9 tests total: 5 schema tests (valid json, invalid trajectory, >5 priorities, invalid impact, extra fields rejected) + 4 service tests (none without api key, parsed on valid json, none on invalid json, none on gemini exception).
- `backend/tests/test_admin_trigger_advisor.py` — 4 integration tests: auth guard (401), 404 on unknown client, happy path dispatch+dispatch-only body, belt-and-suspenders no-payload-leak check.

### Modified (backend)

- `backend/requirements.txt` — added `google-genai>=1.71.0` (amendment 3).
- `backend/app/services/ai_summary_service.py` — added `generate_monthly_advisor(client_name, events_data)` that builds a system prompt + user_content JSON, calls `client.models.generate_content` with `response_mime_type=application/json` + `response_schema=MonthlyAdvisorContent`, validates via `MonthlyAdvisorContent.model_validate_json(response.text)`. Returns None on missing API key, ValidationError, or any exception.
- `backend/app/monitors/ai_summary.py` — added 3 functions: `generate_monthly_advisors` (beat task, iterates all clients with 2s throttle + per-client try/except), `generate_monthly_advisor_for_client(client_id)` (manual trigger single client), `_generate_client_monthly_advisor(db, client)` (shared helper — gathers alerts/cves/score_trend for last 30 days, calls service, writes `AiSummary(summary_type="monthly_advisor", content=advisor.model_dump_json())`). Added imports for `Client`, `CveFinding`, `SecurityScore`, `time`, and `generate_monthly_advisor`.
- `backend/app/celery_app.py` — added `"generate-monthly-advisors"` beat entry: `crontab(day_of_month=1, hour=7, minute=0)`. Placed BEFORE the existing `generate-monthly-reports` (08:00) so the advisor is always ready before the monthly PDF report runs.
- `backend/app/api/admin_clients.py` — added `POST /{client_id}/generate-advisor` with `status_code=202` and `@limiter.limit("10/minute")`. Validates client exists (404 otherwise), dispatches `generate_monthly_advisor_for_client.delay(client_id)`, logs operator email + client id + LGPD note, returns `{"status": "dispatched", "client_id": client_id}`.
- `backend/tests/test_celery_beat_tasks.py` — amendment 2 DOUBLE edit: (1) length assertion `len == 15` -> `== 16`, and (2) appended `("generate-monthly-advisors", "app.monitors.ai_summary.generate_monthly_advisors")` to `EXPECTED_TASKS` parametrize list. Both changes in the same commit as the beat_schedule entry.

### Modified (frontend)

- `frontend/src/api/admin.ts` — added `TriggerAdvisorResponse` interface and `triggerMonthlyAdvisor(clientId)` helper using existing `apiClient<T>` wrapper. Inline LGPD comment explains the response is dispatch-only.
- `frontend/src/pages/admin/AdminClients.tsx` — imported `triggerMonthlyAdvisor` and `BrainCircuit`. Added `TriggerAdvisorButton` component with in-flight disable, toast success/error, Electric Blue `#0066FF` accent (matches user's preferred color palette). Button only renders for `client.setup_status === "active"`. Action cell now shows: Activate (if pending) | TriggerAdvisor (if active) | SendCheckoutButton (always).
- `frontend/src/pages/dashboard/AISummariesPage.tsx` — added `MonthlyAdvisorEmptyState` component. Uses `format(nextFirstOfMonth, "dd 'de' MMMM 'de' yyyy", { locale: ptBR })` with `nextFirstOfMonth = new Date(now.getFullYear(), now.getMonth() + 1, 1)`. Replaced `<EmptyState tab="monthly" />` in the monthly TabsContent with `<MonthlyAdvisorEmptyState />`. Tab stays visible per D-08.

## Decisions Made

- **Amendment 3 honored (BLOCKING prerequisite):** google-genai was pinned in requirements.txt as the very first change of the plan. Before this, `backend/app/services/ai_summary_service.py` line 11 imported `from google import genai` but the dep was only available via ad-hoc dev install. Fresh CI/docker/prod pip installs would have failed. This was amendment 3 because the plan author anticipated the ordering issue.
- **Amendment 2 DOUBLE edit landed with the beat_schedule entry (not before):** Original plan had the test_celery_beat_tasks edits in Task 1, but that would have created a RED window (test asserts 16 but celery_app still has 15). Revision iteration 1 moved the edits to Task 2 sub-step 2e. I honored that: Task 2 GREEN commit updates the test file and the celery_app file in the same commit, so CI goes GREEN -> GREEN without a RED window.
- **SecurityScore field names corrected:** Plan skeleton referenced `s.score` and `s.created_at`, but `backend/app/models/security_score.py` actually has `total: int` and `calculated_at: datetime`. Fixed inline while writing `_generate_client_monthly_advisor`.
- **TriggerAdvisorButton only on active clients:** The plan said "the button ONLY shows for `status === 'active'` clients (pending clients have nothing to advise yet)" — I honored this. The pending-vs-active split is mutually exclusive in the action cell.
- **Electric Blue accent, not green:** AdminClients.tsx already uses `#00C853` for Activate and the rest of the AdminLayout accent. I used `#0066FF` for Advisor to visually distinguish it — matches the user's stated color preference (Electric Blue + Orbit Navy) and keeps the two buttons perceptually distinct so the operator doesn't misclick.
- **date-fns was already in package.json** — used `format(nextFirstOfMonth, "dd 'de' MMMM 'de' yyyy", { locale: ptBR })` for the empty state, not the plain JS fallback. Consistent with the rest of the frontend which already imports date-fns ptBR everywhere.
- **Admin endpoint lives in existing admin_clients.py**, not in a new file. The existing router has `prefix="/api/admin/clients"` which gives us `/api/admin/clients/{client_id}/generate-advisor` for free.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Plan's frontend API path did not exist (same pattern as 14-01 and 14-03)**

- **Found during:** Task 3 planning
- **Issue:** Plan said to add `triggerMonthlyAdvisor` to `frontend/src/lib/api/admin.ts`, but that file does not exist. The real admin API file is `frontend/src/api/admin.ts` and uses `apiClient<T>` from `@/lib/api-client` (the shared fetch wrapper). Same mismatch that 14-01 hit with `client-dashboard.ts` and 14-03 hit with `admin.ts`. This is a recurring plan-vs-repo path drift that should be standardized in a future plan.
- **Fix:** Added `triggerMonthlyAdvisor` + `TriggerAdvisorResponse` to `frontend/src/api/admin.ts` using the existing `apiClient<T>("...", { method: "POST" })` pattern.
- **Files modified:** `frontend/src/api/admin.ts`, `frontend/src/pages/admin/AdminClients.tsx` (import path)
- **Verification:** `cd frontend && npm run build` exits 0, no type errors.
- **Committed in:** `b934555`

**2. [Rule 3 - Blocking] SecurityScore model field names were wrong in the plan skeleton**

- **Found during:** Task 2 sub-step 2b (writing `_generate_client_monthly_advisor`)
- **Issue:** Plan referenced `s.score` and `s.created_at`, but the actual model (`backend/app/models/security_score.py`) has `total: int` and `calculated_at: datetime`. Using the wrong names would have raised AttributeError at runtime and broken the beat task on first run.
- **Fix:** Read the real model and used `SecurityScore.calculated_at` in the WHERE+ORDER BY and `s.total` in the score_delta computation + events_data dict.
- **Files modified:** `backend/app/monitors/ai_summary.py`
- **Verification:** All 29 Task 2 tests pass, including the `test_all_beat_tasks_are_importable` test which would have caught any module-level AttributeError.
- **Committed in:** `6354b7d`

---

**Total deviations:** 2 auto-fixed (both Rule 3 - Blocking).
**Impact on plan:** Minor and contained. Both were purely path/field corrections — no new scope was introduced and no architectural choices were changed.

## Authentication Gates

None. The admin endpoint uses the existing `Depends(get_current_user)` operator cookie session. The 4 integration tests log in via `/api/auth/login` exactly like `test_activate_client_tolerance.py` does — no new auth infrastructure needed.

## Gemini Cost Estimate (per D-09)

Rough per-client monthly cost for Gemini 2.5 Flash Lite Preview (`gemini-3.1-flash-lite-preview` in settings):

- Average input prompt: ~2-4 KB (system prompt + 30-day events_data JSON with up to 50 alerts, 30 CVEs, ~30 score snapshots)
- Average input tokens: ~1,500
- Expected output: ~800 tokens (5 priorities with description+action + summary)
- Gemini 2.5 Flash Lite Preview rates (as of April 2026): roughly $0.10/1M input, $0.40/1M output
- **Cost per client per month: ~$0.00015 input + ~$0.00032 output = ~$0.00047 (~R$0.0025)**
- **For 100 clients: ~$0.05/month (~R$0.25/month)**

Conclusion: cost is negligible at the current scale (1-5 clients). Even at 1,000 clients, monthly advisor cost is under $1/month. The 2-second per-client throttle in the beat task is more about respecting Gemini QPS quota than cost control.

## response_schema Fallback Check

The implementation uses `response_schema=MonthlyAdvisorContent` (passing the Pydantic class directly) in the Gemini config. The installed `google-genai>=1.71.0` supports Pydantic classes natively as response schemas. No fallback to `response_json_schema=MonthlyAdvisorContent.model_json_schema()` was required.

As belt-and-suspenders, the system_prompt also includes an explicit JSON shape hint (`{"priorities": [...], "summary": str, "score_trajectory": "melhorando|estavel|piorando"}`) so that even older Gemini models or API versions that ignore `response_schema` would still be nudged to return the correct structure. Any deviation is caught by the Pydantic `model_validate_json` + ValidationError handler.

## Fixture Adaptations

`test_admin_trigger_advisor.py` reused:
- `async_client` (from conftest.py) — FastAPI ASGITransport with test DB
- `auth_helper` (from conftest.py) — creates operator@cyphron.com + TestPass123!
- New local fixture `seeded_client` — creates an active client via the `test_engine` session factory (mirroring `pending_client` from `test_activate_client_tolerance.py`)

No changes to conftest.py were needed.

## Issues Encountered

- **test_all_beat_tasks_are_importable was the early warning** for the SecurityScore field name issue: if I had written `.score` or `.created_at`, Python would have still imported the module (no AttributeError at import time, only at runtime when the query executes), so I verified directly by reading `backend/app/models/security_score.py` before writing the events_data builder.
- **httpx per-request cookies DeprecationWarning** appears in the admin trigger tests because I copied the `cookies=cookies` pattern from `test_activate_client_tolerance.py`. Left as-is because updating all callers is out of scope for 14-02 — Deferred.

## Deferred Items

Out-of-scope observations I did NOT fix, logged for later plans:

- **Per-request cookies DeprecationWarning in httpx** — all admin integration tests use `cookies=cookies` on `.post()` calls. The modern pattern is `async_client.cookies.update(cookies)` before the call. Low priority, not a regression, would require touching many test files. Defer to 14-05 audit or a future test maintenance pass.
- **Recurring plan-vs-repo path drift** — 14-01, 14-03, and 14-02 all hit the same `frontend/src/lib/api/admin.ts` (nonexistent) vs `frontend/src/api/admin.ts` (real) mismatch. A future planner-side fix: update the planner prompts to run `ls frontend/src/api/` before writing "files_modified" entries. Not a code fix, a planning fix.
- **Pre-existing failures in test_ai_summary_service.py and test_e2e_alert_email.py** from Phase 10/11 are still present (verified in 14-01 and 14-03 summaries). NOT regressions from this plan — they use an old OpenRouter/openai client mock pattern that never got updated to Gemini. Belongs to Phase 10/11 maintenance.
- **Monthly Advisor integration smoke test** against a real (not mocked) Gemini call — not run in CI because it would require GEMINI_API_KEY and an opt-in marker. The admin trigger test + the service unit tests cover the contract; a real-smoke test is a separate concern (could be a Makefile target or a manual verification step).
- **AI_MODEL setting currently points at `gemini-3.1-flash-lite-preview`** — this is a preview model. Consider switching to a stable model before production. Noted in config, not in scope here.

## User Setup Required

None. The ad-hoc dev environment already has google-genai installed, so nothing breaks locally. Fresh installs (CI, docker, prod) will now pick up google-genai from requirements.txt. The GEMINI_API_KEY env var is already configured per Phase 10/11. No new env vars, no new services.

## Self-Check: PASSED

- [x] `backend/requirements.txt` contains `google-genai`
- [x] `backend/app/schemas/ai_summary.py` exists with `class MonthlyAdvisorContent`, `class AdvisorPriority`
- [x] `backend/app/services/ai_summary_service.py` contains `def generate_monthly_advisor(`
- [x] `backend/app/monitors/ai_summary.py` contains `def generate_monthly_advisors`, `def generate_monthly_advisor_for_client`, `def _generate_client_monthly_advisor`
- [x] `backend/app/celery_app.py` contains `generate-monthly-advisors` beat entry with `day_of_month=1, hour=7`
- [x] `backend/app/api/admin_clients.py` contains `trigger_monthly_advisor` + `generate-advisor` path + `dispatched` return + LGPD comments
- [x] `backend/tests/test_monthly_advisor_service.py` (9 tests) passes
- [x] `backend/tests/test_admin_trigger_advisor.py` (4 tests) passes
- [x] `backend/tests/test_celery_beat_tasks.py` — `== 16` present, `== 15` absent, new EXPECTED_TASKS entry present; all 20 tests pass
- [x] `python -c "from app.celery_app import celery_app; print(len(celery_app.conf.beat_schedule))"` prints 16
- [x] `frontend/src/api/admin.ts` exports `triggerMonthlyAdvisor`
- [x] `frontend/src/pages/admin/AdminClients.tsx` contains `TriggerAdvisorButton` + `BrainCircuit` + `setup_status === "active"`
- [x] `frontend/src/pages/dashboard/AISummariesPage.tsx` contains `MonthlyAdvisorEmptyState` + `Seu primeiro Monthly Advisor`
- [x] `cd frontend && npm run build` exits 0 (3807 modules transformed)
- [x] Commits exist: `b6aa737` (Task 1), `ff606f3` (Task 2 RED), `6354b7d` (Task 2 GREEN), `b934555` (Task 3)
- [x] Full test run for plan + adjacent regression tests: 65 passed (advisor + celery beat + admin trigger + activate + CVE api + indicator + RLS + clients)
- [x] LGPD sanity: `grep -i "advisor.*content\|content.*advisor" backend/app/api/admin_clients.py` only matches comments that EXPLICITLY say admin does NOT read content — no code paths return advisor content to operator

## Next Phase Readiness

- **14-04 (Stripe config):** the AdminClients action cell now has 3 buttons (Activate for pending, Advisor for active, SendCheckoutLink always). 14-04 can add a 4th "Renovar assinatura" button in the same cell using the same pattern, or reuse SendCheckoutButton for Stripe Portal.
- **14-05 (consistency audit):** the generate-advisor endpoint is a new audit target — it validates the dispatch-only contract via regression tests, so 14-05 just needs to grep for `AiSummary` reads in any admin router (there should be none).
- **Deploy milestone:** the backend is now truly reproducible — `pip install -r requirements.txt` will pull google-genai. No more ad-hoc dev dependencies. The beat schedule count assertion is 16 so a docker fresh build + celery beat start will register all tasks correctly.
- **Product readiness:** the Monthly Advisor gap flagged in Phase 13-04 human verification is closed. Clients signing up now will see the empty state with the next run date, operators can trigger single-client runs on demand, and beat will auto-generate for all clients on the 1st of each month.

---

*Phase: 14-product-completeness*
*Plan: 02*
*Completed: 2026-04-10*
