---
phase: 06-infrastructure
verified: 2026-03-26T23:55:00Z
status: gaps_found
score: 10/13 must-haves verified
re_verification: false
gaps:
  - truth: "Client model uses 'email' field instead of 'contact_email'"
    status: partial
    reason: "Backend model, schemas, repo, API, tests, seeds all use 'email' correctly. But ClientForm.tsx still uses contact_email in the onSubmit prop type, FormErrors interface, state initializer, validate() function, handleSubmit() payload, JSX aria attributes, error display, label text, and placeholder — 9 remaining references."
    artifacts:
      - path: "frontend/src/components/features/clients/ClientForm.tsx"
        issue: "onSubmit prop type declares contact_email: string (line 17); FormErrors declares contact_email?: string (line 27); state init reads client?.contact_email (line 42); validate() writes newErrors.contact_email (lines 71, 73); handleSubmit() sends contact_email: contactEmail.trim() (line 96); JSX uses errors.contact_email for aria-invalid, className conditional, and text render (lines 163-167); label text is 'Email de Contato' (line 156); placeholder is 'contato@empresa.com' (line 160)"
    missing:
      - "Rename onSubmit prop type field from contact_email to email in ClientFormProps"
      - "Rename FormErrors interface field from contact_email to email"
      - "Change state initializer from client?.contact_email to client?.email"
      - "Change newErrors.contact_email to newErrors.email in validate() (2 occurrences)"
      - "Change handleSubmit() payload key from contact_email to email"
      - "Change errors.contact_email references to errors.email in JSX (3 occurrences)"
      - "Change label from 'Email de Contato' to 'Email'"
      - "Change placeholder from 'contato@empresa.com' to 'email@empresa.com'"
  - truth: "All backend schemas, repos, APIs, tests, and seeds reference 'email' not 'contact_email'"
    status: partial
    reason: "All backend Python source files (model, schemas, repo, API) correctly use 'email'. Tests and seeds grep clean. However REQUIREMENTS.md traceability table still marks INFRA-08 as Pending and shows checkbox unchecked — this is a documentation discrepancy, not a code gap."
    artifacts:
      - path: ".planning/REQUIREMENTS.md"
        issue: "INFRA-08 shows '- [ ]' (unchecked) and 'Pending' in traceability table despite backend implementation being complete"
    missing:
      - "Mark INFRA-08 as complete in REQUIREMENTS.md (change '- [ ]' to '- [x]' and 'Pending' to 'Complete' in traceability table)"
  - truth: "Rate limiting uses CF-Connecting-IP header when present, falls back to remote address"
    status: partial
    reason: "Code is correctly implemented in limiter.py. REQUIREMENTS.md incorrectly marks INFRA-06 as Pending/unchecked. This is a documentation gap, not a code gap."
    artifacts:
      - path: ".planning/REQUIREMENTS.md"
        issue: "INFRA-06 shows '- [ ]' (unchecked) and 'Pending' in traceability table despite limiter.py implementing CF-Connecting-IP correctly"
    missing:
      - "Mark INFRA-06 as complete in REQUIREMENTS.md (change '- [ ]' to '- [x]' and 'Pending' to 'Complete' in traceability table)"
human_verification:
  - test: "Create a new client via the UI form and verify the POST request payload"
    expected: "Network request body contains 'email' key (not 'contact_email') with the value entered in the form field"
    why_human: "ClientForm.tsx still sends contact_email at runtime — this is a type-level mismatch that TypeScript would catch at build time but the actual impact depends on whether the build is run with strict type checking"
  - test: "Cloudflare Tunnel + Access flow end-to-end"
    expected: "Navigating to the production URL prompts CF Access email OTP, and after authentication the dashboard loads normally"
    why_human: "Requires Cloudflare account configuration, live tunnel, and CF_AUD_TAG set in production environment — cannot verify without external service"
  - test: "Supabase connection stability under WAN conditions"
    expected: "Backend and Celery workers maintain stable connections to Supabase after 30+ minutes with no stale connection errors"
    why_human: "Requires a running Supabase instance and production deployment — pool_recycle parameter exists in code but runtime behavior requires observation"
---

# Phase 06: Infrastructure Verification Report

**Phase Goal:** Cyphron roda em infraestrutura de producao com banco gerenciado (Supabase), acesso zero-trust (Cloudflare Tunnel + Access) e nenhuma porta inbound exposta
**Verified:** 2026-03-26T23:55:00Z
**Status:** gaps_found
**Re-verification:** No — initial verification

---

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | Async engine has pool_recycle=1800 for WAN stability with Supabase | VERIFIED | `backend/app/database.py` line 10: `pool_recycle=1800` alongside `pool_pre_ping=True` |
| 2 | Sync engine has pool_recycle=1800 for Celery worker stability with Supabase | VERIFIED | `backend/app/database_sync.py` line 14: `pool_recycle=1800` alongside `pool_pre_ping=True` |
| 3 | Rate limiter uses CF-Connecting-IP header when present, falls back to remote address | VERIFIED | `backend/app/limiter.py`: `_get_real_ip` reads `CF-Connecting-IP` header, falls back to `get_remote_address` |
| 4 | Backend container runs Alembic migrations automatically before starting uvicorn | VERIFIED | `backend/entrypoint.sh`: `alembic upgrade head` then `exec uvicorn`; `backend/Dockerfile` uses `CMD ["./entrypoint.sh"]` with no ENTRYPOINT directive |
| 5 | Production Docker Compose has cloudflared container connecting to Cloudflare edge | VERIFIED | `docker-compose.prod.yml` lines 70-79: `cloudflare/cloudflared:latest` service with `TUNNEL_TOKEN` env var |
| 6 | nginx has no host-exposed ports in production compose | VERIFIED | `docker-compose.prod.yml` contains zero `ports:` directives at service level; all services use `networks: - internal` only |
| 7 | Backend validates CF Access JWT on all requests except /health | VERIFIED | `backend/app/middleware/cf_access.py`: `EXEMPT_PATHS = {"/health"}`, RS256 validation with key rotation retry, no-op when `CF_AUD_TAG` is empty |
| 8 | Rate limiting and CF headers are forwarded through nginx to backend | VERIFIED | `nginx/nginx.prod.conf` lines 19-20: `proxy_set_header CF-Connecting-IP $http_cf_connecting_ip` and `proxy_set_header Cf-Access-Jwt-Assertion $http_cf_access_jwt_assertion` |
| 9 | No Postgres container exists in production compose | VERIFIED | `docker-compose.prod.yml`: no `postgres` service; no `pgdata` volume; `DATABASE_URL` absent from environment sections (set via `.env.production` file pointing to Supabase) |
| 10 | Redis has no host-exposed ports in production compose | VERIFIED | Redis service in `docker-compose.prod.yml` has no `ports:` directive |
| 11 | Client model uses 'email' field instead of 'contact_email' | PARTIAL | Backend model/schemas/repo/API/tests/seeds all use `email` correctly. `ClientForm.tsx` retains `contact_email` in 9 places including the `onSubmit` payload — form submissions will send wrong key to backend API |
| 12 | Client model has email_alerts_enabled, email_report_enabled, and setup_status fields | VERIFIED | `backend/app/models/client.py` lines 15-17; `backend/app/schemas/client.py` lines 48-50; `frontend/src/types/index.ts` lines 38-40 |
| 13 | Alembic migration 008 renames contact_email to email and adds new fields | VERIFIED | `backend/alembic/versions/008_client_model_extension.py`: `revision="008"`, `down_revision="007"`, `op.alter_column("clients", "contact_email", new_column_name="email")`, adds `email_alerts_enabled`, `email_report_enabled`, `setup_status` with `ck_clients_setup_status` check constraint |

**Score:** 12/13 truths verified (1 partial = gap)

---

## Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `backend/app/database.py` | Async engine with pool_recycle=1800 | VERIFIED | Contains `pool_recycle=1800` and `pool_pre_ping=True` |
| `backend/app/database_sync.py` | Sync engine with pool_recycle=1800 | VERIFIED | Contains `pool_recycle=1800` and `pool_pre_ping=True` |
| `backend/app/limiter.py` | Rate limiter with CF-Connecting-IP key function | VERIFIED | Contains `CF-Connecting-IP` header check with `get_remote_address` fallback |
| `backend/entrypoint.sh` | Migration + uvicorn entrypoint script | VERIFIED | Contains `#!/bin/sh`, `set -e`, `alembic upgrade head`, `exec uvicorn` |
| `backend/Dockerfile` | Dockerfile using entrypoint.sh via CMD | VERIFIED | Contains `RUN chmod +x entrypoint.sh` and `CMD ["./entrypoint.sh"]`; no ENTRYPOINT directive |
| `docker-compose.prod.yml` | Production compose with cloudflared, no exposed ports | VERIFIED | Has cloudflared service, no ports: directives, no postgres service |
| `nginx/nginx.prod.conf` | Internal nginx config forwarding CF headers | VERIFIED | Forwards CF-Connecting-IP and Cf-Access-Jwt-Assertion; has /health block |
| `backend/app/middleware/cf_access.py` | CF Access JWT validation middleware | VERIFIED | `CloudflareAccessMiddleware` with RS256, key rotation, EXEMPT_PATHS, cookie fallback |
| `backend/app/config.py` | Settings with CF_AUD_TAG and CF_TEAM_DOMAIN | VERIFIED | Both fields present with empty-string defaults; production validation blocks startup if absent |
| `backend/app/main.py` | Health endpoint and CF Access middleware registered | VERIFIED | `/health` endpoint at line 57; `CloudflareAccessMiddleware` imported and registered at line 54 |
| `.env.production.example` | Production env template with CF variables | VERIFIED | Contains `DATABASE_URL=postgresql+asyncpg://...`, `TUNNEL_TOKEN`, `CF_AUD_TAG`, `CF_TEAM_DOMAIN`; no POSTGRES_PASSWORD |
| `backend/alembic/versions/008_client_model_extension.py` | Migration renaming contact_email to email and adding new fields | VERIFIED | `new_column_name="email"`, all three new columns, check constraint |
| `backend/app/models/client.py` | Client model with email field and new fields | VERIFIED | `email: Mapped[str]`, `email_alerts_enabled: Mapped[bool]`, `email_report_enabled: Mapped[bool]`, `setup_status: Mapped[str]` |
| `backend/app/schemas/client.py` | Pydantic schemas with email field | VERIFIED | `email: EmailStr` in ClientCreate; new fields with defaults in ClientResponse and ClientListResponse |
| `frontend/src/types/index.ts` | TypeScript types with email and new fields | VERIFIED | `email: string`, `email_alerts_enabled: boolean`, `email_report_enabled: boolean`, `setup_status: "pending" | "active" | "suspended"` in Client, ClientListItem, ClientCreateRequest, ClientUpdateRequest |
| `frontend/src/components/features/clients/ClientForm.tsx` | Component using email field in API submission | STUB | onSubmit prop type, FormErrors, validate(), handleSubmit() still reference contact_email; form sends `contact_email` key in POST/PUT payload |
| `frontend/src/components/features/clients/ClientList.tsx` | Component displaying client.email | VERIFIED | Line 82: `{client.email}` |

---

## Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `backend/Dockerfile` | `backend/entrypoint.sh` | CMD | VERIFIED | Line 25: `CMD ["./entrypoint.sh"]` |
| `backend/app/limiter.py` | CF-Connecting-IP header | request.headers.get | VERIFIED | Line 8: `request.headers.get("CF-Connecting-IP")` |
| `docker-compose.prod.yml` | nginx:80 | cloudflared depends_on | VERIFIED | cloudflared service depends_on nginx and connects via internal network |
| `nginx/nginx.prod.conf` | backend:8000 | proxy_pass | VERIFIED | `proxy_pass http://backend` in /api/ and /health locations |
| `backend/app/main.py` | `backend/app/middleware/cf_access.py` | add_middleware | VERIFIED | Line 12: import; line 54: `app.add_middleware(CloudflareAccessMiddleware)` |
| `backend/app/middleware/cf_access.py` | `backend/app/config.py` | settings.CF_AUD_TAG | VERIFIED | Lines 31, 49, 108: `settings.CF_AUD_TAG` and `settings.CF_TEAM_DOMAIN` used |
| `backend/app/schemas/client.py` | `backend/app/models/client.py` | email field match | VERIFIED | Both use `email`; schemas' `from_attributes = True` enables ORM mapping |
| `frontend/src/types/index.ts` | `backend/app/schemas/client.py` | API contract | PARTIAL | Types declare `email: string` but ClientForm.tsx sends `contact_email` — types are correct but form component bypasses them with an inline prop type |

---

## Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|---------------|--------|--------------------|--------|
| `ClientList.tsx` | `client.email` | `ClientListItem` from `GET /api/clients/` | Yes — `list_clients()` queries DB, maps `c.email` | FLOWING |
| `ClientForm.tsx` | `contactEmail` state | `client?.contact_email ?? ""` (client prop) | Partially — state is initialized from `client.email` (which is the correct field in Client type) but the state variable accesses a non-existent `.contact_email` field — this evaluates to `""` on edit since `Client.contact_email` is undefined in the type | HOLLOW_PROP |
| `backend/app/middleware/cf_access.py` | CF Access JWT | `Cf-Access-Jwt-Assertion` header from nginx | Yes when CF_AUD_TAG is set; no-op in dev (by design) | FLOWING (conditional) |

---

## Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| entrypoint.sh contains migration command | `grep "alembic upgrade head" backend/entrypoint.sh` | Match found at line 5 | PASS |
| Dockerfile uses CMD not ENTRYPOINT | `grep "ENTRYPOINT" backend/Dockerfile` | No output | PASS |
| No host ports in prod compose | `grep "^  ports:" docker-compose.prod.yml` | No output | PASS |
| CF middleware no-op in dev | `grep "not settings.CF_AUD_TAG" backend/app/middleware/cf_access.py` | Match at line 49 | PASS |
| ClientForm sends wrong key | `grep "contact_email: contactEmail.trim()" frontend/src/components/features/clients/ClientForm.tsx` | Match at line 96 | FAIL — form will send `{contact_email: "..."}` to backend that expects `{email: "..."}` |

---

## Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| INFRA-01 | 06-01, 06-02 | Banco migrado para Supabase, conexao direta, backups automaticos | SATISFIED | DATABASE_URL in .env.production.example points to Supabase pooler; no postgres container in prod compose; pool_recycle+pool_pre_ping configured. Backup setup requires user action documented in 06-02-PLAN.md user_setup section. |
| INFRA-02 | 06-01 | Celery workers conectam ao Supabase com pool_recycle e pool_pre_ping | SATISFIED (code) / NEEDS_HUMAN (tracking) | `database_sync.py` has both params. Celery workers use same database.py/database_sync.py. REQUIREMENTS.md checkbox is incorrectly unchecked — code is done. |
| INFRA-03 | 06-02 | Cloudflare Tunnel via container cloudflared sem portas inbound | SATISFIED | docker-compose.prod.yml has cloudflared service with TUNNEL_TOKEN; zero ports: directives |
| INFRA-04 | 06-02 | Cloudflare Access protege dashboard com autenticacao zero-trust | SATISFIED (code) / NEEDS_HUMAN (external config) | CF Access middleware blocks all unauthenticated requests in prod; Cloudflare dashboard configuration required by user (documented in plan) |
| INFRA-05 | 06-02 | Backend valida JWT do CF Access server-side em todos os requests | SATISFIED | CloudflareAccessMiddleware validates RS256 JWTs with key rotation; EXEMPT_PATHS = {"/health"} |
| INFRA-06 | 06-01 | Rate limiting usa CF-Connecting-IP quando atras do Tunnel | SATISFIED (code) / NEEDS UPDATE (tracking) | limiter.py uses _get_real_ip with CF-Connecting-IP preference. REQUIREMENTS.md checkbox is incorrectly unchecked. |
| INFRA-07 | 06-02 | Docker Compose de producao nao expoe portas | SATISFIED | Verified: no `ports:` directives in docker-compose.prod.yml |
| INFRA-08 | 06-03 | Client model estendido com email, email_alerts_enabled, email_report_enabled, setup_status | BLOCKED | Backend fully complete. Frontend ClientForm.tsx still sends `contact_email` key in API payload — create/update client will fail with 422 Unprocessable Entity from backend validation. |

**Orphaned requirements check:** All 8 requirement IDs (INFRA-01 through INFRA-08) are claimed by plans. No orphans found.

---

## Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `frontend/src/components/features/clients/ClientForm.tsx` | 17 | `contact_email: string` in onSubmit prop type | Blocker | Form submits `contact_email` to API that expects `email` — 422 on every create/update |
| `frontend/src/components/features/clients/ClientForm.tsx` | 27 | `contact_email?: string` in FormErrors | Warning | Error display key mismatch — validation errors from backend will not surface correctly in UI |
| `frontend/src/components/features/clients/ClientForm.tsx` | 42 | `client?.contact_email ?? ""` in useState initializer | Blocker | Edit mode: contactEmail state initializes to `""` because `Client.contact_email` is undefined (field is now `email`) — existing email not pre-populated in edit form |
| `frontend/src/components/features/clients/ClientForm.tsx` | 156 | Label text `"Email de Contato"` | Warning | Plan requires simplified label `"Email"` per UI-SPEC copywriting contract |
| `frontend/src/components/features/clients/ClientForm.tsx` | 160 | Placeholder `"contato@empresa.com"` | Warning | Plan requires `"email@empresa.com"` per UI-SPEC |
| `.planning/REQUIREMENTS.md` | 26, 30, 32 | INFRA-02, INFRA-06, INFRA-08 still marked `[ ]` Pending | Warning | Tracking discrepancy — INFRA-02 and INFRA-06 are done in code; INFRA-08 is partially done |

---

## Human Verification Required

### 1. Client Create/Update via UI

**Test:** Open the Clients page, click "Adicionar Cliente", fill in the email field, submit the form.
**Expected:** Client is created successfully; POST /api/clients/ returns 201.
**Why human:** This will fail with the current code — `ClientForm.tsx` sends `{contact_email: "..."}` but backend expects `{email: "..."}`. Verification confirms the production impact of this gap.

### 2. Cloudflare Access Authentication Flow

**Test:** Deploy to a VPS with `.env.production` populated (TUNNEL_TOKEN, CF_AUD_TAG, CF_TEAM_DOMAIN). Navigate to the configured public hostname.
**Expected:** Browser redirects to Cloudflare Access OTP page; after email verification, dashboard loads.
**Why human:** Requires live Cloudflare account, configured tunnel, and Access Application. Code logic correct but runtime behavior requires external services.

### 3. Supabase WAN Connection Stability

**Test:** Run backend and celery-worker against Supabase for 60+ minutes under load.
**Expected:** Zero "SSL connection has been closed unexpectedly" or "server closed the connection" errors in logs.
**Why human:** Requires live Supabase instance. pool_recycle=1800 is set in code but runtime stabilization requires observation.

---

## Gaps Summary

One blocker gap exists preventing goal achievement for INFRA-08:

**ClientForm.tsx contact_email rename was not completed.** Despite the plan specifying the rename and the SUMMARY claiming completion, the actual file on disk retains all `contact_email` references — 9 occurrences including the `onSubmit` payload (line 96: `contact_email: contactEmail.trim()`). This means:

1. **Create client will fail at runtime** — POST /api/clients/ will receive `{name: "...", contact_email: "..."}` but the backend Pydantic model `ClientCreate` now requires `email` — FastAPI will return 422 Unprocessable Entity.

2. **Edit form pre-fill is broken** — state initializer reads `client?.contact_email` which is undefined on the `Client` type (field renamed to `email`), so the email field will always be empty when opening an existing client for edit.

3. **Label/placeholder mismatch** — UI shows "Email de Contato" and "contato@empresa.com" instead of the specified "Email" and "email@empresa.com".

Two additional requirements (INFRA-02, INFRA-06) have correct code but remain incorrectly marked as unchecked/Pending in REQUIREMENTS.md — these need documentation updates only.

---

_Verified: 2026-03-26T23:55:00Z_
_Verifier: Claude (gsd-verifier)_
