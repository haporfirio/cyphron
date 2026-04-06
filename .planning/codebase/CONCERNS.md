# Codebase Concerns

**Analysis Date:** 2026-04-06

---

## Tech Debt

**Dual PDF service implementations:**
- Issue: Two fully implemented PDF services coexist — `pdf_service.py` (Playwright, 244 lines) and `pdf_reportlab_service.py` (ReportLab, 2098 lines). Only `pdf_service.py` (Playwright) is actually imported and used by the application. `pdf_reportlab_service.py` is dead code of 2098 lines.
- Files: `backend/app/services/pdf_service.py`, `backend/app/services/pdf_reportlab_service.py`
- Impact: Maintenance burden, Docker image bloat from unused `reportlab`/`pypdf` deps, confusion about which is canonical.
- Fix approach: Delete `pdf_reportlab_service.py`. Remove `reportlab` and `pypdf` from `requirements.txt` if they are not used elsewhere.

**Legacy `hasattr` guard for `setup_status`:**
- Issue: `report_generator.py` checks `if hasattr(Client, "setup_status")` before using it, with a comment that this is a "Phase 6 addition" workaround for multi-worktree compatibility. This guard is now stale dead code — the field has been present since migration `008`.
- Files: `backend/app/monitors/report_generator.py` (lines 69–77)
- Impact: Misleading comment, false fragility signal, slightly slower execution.
- Fix approach: Remove the `hasattr` branch; always use `Client.setup_status == "active"` filter.

**Seed scripts inside the `app/` package:**
- Issue: `backend/app/seed_phase3.py` (561 lines) lives inside the main application package and can be imported by Python's module system. Two additional seed scripts exist at the project root (`seeds/seed_operators.py`, `seeds/seed_sample_data.py`) with no production guard.
- Files: `backend/app/seed_phase3.py`, `backend/seeds/`
- Impact: Risk of accidental data population if invoked by mistake in a production environment. No `if IS_PROD: sys.exit()` guard.
- Fix approach: Move all seed scripts to a top-level `scripts/` directory outside the app package, and add a production environment guard (`sys.exit(1)` when `DATABASE_URL` points to production host).

**Duplicate import in `reports.py`:**
- Issue: `from app.limiter import limiter` is imported twice (lines 15 and 20).
- Files: `backend/app/api/reports.py`
- Impact: Cosmetic/style debt; no runtime impact.
- Fix approach: Remove one of the duplicate import lines.

**`_collect_sync_report_data` duplicates async `ReportDataService`:**
- Issue: `report_generator.py` contains `_collect_sync_report_data()` (125 lines) that duplicates data-collection logic already in `backend/app/services/report_data_service.py`. The sync version intentionally omits `avg_response_ms` and `sparkline`, returning hardcoded zeros/empty lists.
- Files: `backend/app/monitors/report_generator.py` (lines 203–327), `backend/app/services/report_data_service.py`
- Impact: Monthly auto-generated reports always show 0ms average response time and no uptime sparkline; diverges from on-demand reports.
- Fix approach: Refactor `report_data_service.py` to support a sync session path (e.g., overloaded factory), or query the missing fields in the existing sync function.

---

## Known Bugs

**Cloudflare token validation skipped in onboarding wizard (Step 3):**
- Symptoms: The wizard's `validateStep3()` function has a comment "For now, validate token format only; full validation happens after creation" — but performs no validation at all (the `try` block is empty). The token is sent unvalidated at creation time.
- Files: `frontend/src/components/features/clients/OnboardingWizard.tsx` (lines 127–145)
- Trigger: User enters a Cloudflare token in the wizard Step 3 and clicks Next; token is accepted without any client-side check.
- Workaround: Backend `/api/clients/{id}/cloudflare/validate` exists; it is called during client update form but not during wizard creation.

**Monthly report uptime data is always zero/empty:**
- Symptoms: Auto-generated monthly reports (via `generate_monthly_reports` Celery task) always contain `avg_response_ms: 0` and `sparkline: []` in the uptime section.
- Files: `backend/app/monitors/report_generator.py` (line 316–317)
- Trigger: Any monthly report generated via the scheduled Celery beat task.
- Workaround: Operator-triggered reports via the API use the full `ReportDataService` and produce correct data.

---

## Security Considerations

**Login rate limit is too permissive for production:**
- Risk: Login endpoint is currently limited to `10/15minutes` per IP. The known-correct production value is `5/15minutes` (per project memory notes from a previous deliberate dev-environment relaxation).
- Files: `backend/app/api/auth.py` (line 28)
- Current mitigation: SlowAPI `10/15minutes` does provide some protection.
- Recommendations: Change back to `@limiter.limit("5/15minutes")` before production deployment.

**Encryption key generates a new random key per process restart in dev:**
- Risk: If `ENCRYPTION_KEY` is empty (dev default), `_get_fernet()` calls `Fernet.generate_key()` at first use. On every process restart the key changes, making all previously encrypted `api_key_encrypted` and `cloudflare_token_encrypted` fields unreadable (decrypt returns `None` silently).
- Files: `backend/app/services/encryption_service.py` (line 18–20), `backend/app/models/client.py` (lines 56–60, 68–72)
- Current mitigation: `_validate_production_config()` blocks startup in production if `ENCRYPTION_KEY` is missing. Dev-only risk.
- Recommendations: Add a `.env.example` with a pre-generated dev `ENCRYPTION_KEY` so all devs share a stable key; update dev setup docs.

**Playwright PDF conversion runs with `--no-sandbox`:**
- Risk: Chromium is launched with `--no-sandbox` during PDF generation. If the HTML template contains untrusted content (e.g., injected client names), this widens the blast radius of an XSS attack inside the headless browser.
- Files: `backend/app/services/pdf_service.py` (line 64)
- Current mitigation: Jinja2 templates use `autoescape=True`. Client names come from the DB (operator-entered).
- Recommendations: Consider sandboxed Chromium with a dedicated low-privilege Linux user in the Docker container, or switch to ReportLab-only to eliminate the browser dependency entirely.

**AI token budget is per-request, not per-day per-client:**
- Risk: `AI_MAX_TOKENS_DAILY` (default 1500) is passed as `max_tokens` to the OpenRouter API per individual request, not enforced as a total daily budget. A single active client with frequent HIGH/CRITICAL alerts could exhaust API credits.
- Files: `backend/app/services/ai_summary_service.py` (line 101), `backend/app/config.py` (line 26)
- Current mitigation: `AI_MAX_TOKENS_ON_DEMAND` (500) and `AI_MAX_TOKENS_DAILY` (1500) cap token use per call.
- Recommendations: Track cumulative daily token usage per client in Redis or the DB and skip generation if the daily budget is already consumed.

---

## Performance Bottlenecks

**`scan_all_cves` runs all clients serially in a single Celery task:**
- Problem: The weekly CVE scan iterates through all clients in a single `scan_all_cves()` task with a blocking NVD API call per technology per client. Each NVD lookup takes at minimum 0.6s (with key) or 6s (without). With 10 clients and 5 technologies each, this is 50+ sequential NVD calls.
- Files: `backend/app/monitors/cve_scanner.py` (lines 47–60)
- Cause: No fan-out to per-client sub-tasks; `scan_single_client` exists but is not used by the scheduler.
- Improvement path: Change `scan_all_cves` to dispatch `scan_single_client.delay(client.id)` for each client so they run in parallel across Celery workers.

**Dashboard API fires 10+ independent async DB queries per client:**
- Problem: `GET /api/dashboard` fetches uptime metrics, SSL results, domain results, blacklist status, CVE counts, log detections, Cloudflare snapshots, AI summaries, and security scores in separate sequential repository calls per client.
- Files: `backend/app/api/dashboard.py`
- Cause: No caching layer; each page load issues N × 10 queries where N is the number of clients.
- Improvement path: Cache dashboard data in Redis per client with a 3-minute TTL (aligned with the uptime check interval).

**Uptime monitor checks all endpoints in one task with no concurrency:**
- Problem: `check_all_endpoints` iterates through all clients and endpoints sequentially; each HTTP check uses a default 10s timeout, meaning 20 endpoints could block the task for up to 200s.
- Files: `backend/app/monitors/uptime.py`
- Cause: Sequential httpx calls inside a sync Celery task.
- Improvement path: Use `asyncio.gather` or dispatch per-client `check_client_endpoints` tasks in parallel.

---

## Fragile Areas

**CF Access middleware uses a synchronous `httpx.get()` inside async middleware:**
- Files: `backend/app/middleware/cf_access.py` (lines 27–38)
- Why fragile: `_get_public_keys()` calls `httpx.get()` (blocking) from within `async def dispatch()`. Under high concurrency this blocks the asyncio event loop during key refresh, potentially causing request timeouts.
- Safe modification: Replace with `await httpx.AsyncClient().get(...)` or cache keys in a background refresh task.
- Test coverage: No test covers the key-refresh code path (`_get_public_keys()` not mocked in test suite).

**`_run_async_email` spawns threads from Celery workers:**
- Files: `backend/app/monitors/report_generator.py` (lines 24–56)
- Why fragile: The fallback path spawns a `threading.Thread` with a fresh event loop when `asyncio.run()` raises `RuntimeError`. If the Celery pool uses `gevent` or `eventlet`, the thread's event loop may also fail. The 60s `t.join()` timeout silently drops the thread if exceeded.
- Safe modification: Use a dedicated async email queue or fully synchronous SMTP (call `_send_smtp` directly without `asyncio.to_thread`).
- Test coverage: Thread fallback path is not tested.

**GeoIP singleton is not thread-safe for reinitialization:**
- Files: `backend/app/services/geoip_service.py` (lines 15–44)
- Why fragile: `_reader` and `_reader_initialized` are module-level globals without a lock. Under Celery prefork with concurrent worker startup, two processes could both enter `get_reader()` before `_reader_initialized` is set.
- Safe modification: Add a `threading.Lock` around the initialization block (standard pattern for lazy singletons).
- Test coverage: `reset_reader()` exists for testing but no concurrent test validates thread safety.

---

## Scaling Limits

**Single-user authentication model:**
- Current capacity: One operator account exists (Henrique). All routes require `get_current_user` but there is no role or tenant isolation at the query layer — any authenticated user sees all clients.
- Limit: Adding a second operator would give them full access to all clients.
- Scaling path: Add a `role` field to `users` table and scope queries (e.g., `ClientRepository`) to the requesting user's assigned clients.

**Access logs table has no partitioning:**
- Current capacity: `LOG_RETENTION_DAYS = 90`. With 10,000 log lines per ingest batch and multiple clients, the `access_logs` table could reach tens of millions of rows.
- Limit: PostgreSQL full-table scans will degrade as rows grow; the daily purge deletes rows one client at a time with no batch size limit.
- Scaling path: Implement PostgreSQL table partitioning by `logged_at` (monthly ranges), or add a hard cap on log batch size per day per client.

---

## Dependencies at Risk

**`python-whois` (0.9.4) — maintenance risk:**
- Risk: `python-whois` has a history of inconsistent WHOIS parsing depending on TLD registrar response formats. Breaking changes in registrar output break domain expiry detection silently.
- Impact: Domain monitor reports `None` expiry or incorrect days remaining for affected TLDs; no alert is raised.
- Migration plan: Consider `whois` (alternative fork) or a commercial WHOIS API with structured JSON responses.

**All dependencies use `>=` minimum-version constraints:**
- Risk: `requirements.txt` uses `>=` for all 30+ packages with no upper bound. A major version bump (e.g., `sqlalchemy>=3.0`) could silently introduce breaking changes in CI or a fresh `pip install`.
- Impact: Non-deterministic environments; potential for silent breakage between deployments.
- Migration plan: Add a lockfile strategy (e.g., `pip-tools` with `requirements.txt` generated from `requirements.in`, pinned to exact versions) or switch to Poetry.

---

## Missing Critical Features

**No password strength enforcement:**
- Problem: `change_password` and `reset_password` accept any non-empty string as `new_password` with no minimum length or complexity check.
- Files: `backend/app/services/auth_service.py` (lines 67–75, 103–125), `backend/app/schemas/auth.py`
- Blocks: Compliance requirements; brute-force resistance if session is compromised.

**No multi-factor authentication:**
- Problem: Authentication is single-factor (password + session cookie). No TOTP, WebAuthn, or backup codes exist.
- Files: `backend/app/api/auth.py`, `backend/app/services/auth_service.py`
- Blocks: Security posture for a security-focused product selling to PMEs.

---

## Test Coverage Gaps

**No frontend tests:**
- What's not tested: All React components, hooks, API client wrappers, and page logic have zero test coverage. No Vitest, Jest, Playwright (frontend), or Cypress test files exist in `frontend/src/`.
- Files: `frontend/src/` (all files)
- Risk: UI regressions in form validation, state management, and API error handling go undetected.
- Priority: High

**No test for `report_generator` monthly Celery task:**
- What's not tested: `generate_monthly_reports()`, `_generate_client_report()`, and `_collect_sync_report_data()` have no dedicated test. The `_run_async_email` thread fallback path is also untested.
- Files: `backend/app/monitors/report_generator.py`
- Risk: Silent failures in monthly report generation or email delivery pass unnoticed.
- Priority: High

**No test for `cf_access` middleware key-refresh path:**
- What's not tested: The `_get_public_keys()` refresh triggered by a `"invalid"` validation result (lines 74–81 of `cf_access.py`) is not covered by any test.
- Files: `backend/app/middleware/cf_access.py`
- Risk: A Cloudflare key rotation event could cause a 503 loop that is not caught until production.
- Priority: Medium

**No test for encryption key rotation:**
- What's not tested: No test verifies what happens when `ENCRYPTION_KEY` changes between restarts — i.e., that `decrypt_value` on old ciphertext returns `None` gracefully rather than raising an unhandled exception.
- Files: `backend/app/services/encryption_service.py`, `backend/app/models/client.py`
- Risk: Key rotation in production silently breaks all client API key and Cloudflare token reads.
- Priority: Medium

---

*Concerns audit: 2026-04-06*
