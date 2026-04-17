---
gsd_state_version: 1.0
milestone: v2.0
milestone_name: Client-Ready
status: executing
stopped_at: Completed 18-08 (CF Access path-scope + CORS strict) — all 3 layers validated E2E in prod. Sub-Wave 2d done, 9/13 plans in Phase 18.
last_updated: "2026-04-17T19:45:00.000Z"
last_activity: 2026-04-17
progress:
  total_phases: 4
  completed_phases: 1
  total_plans: 22
  completed_plans: 17
  percent: 77
---

# Project State

## Project Reference

See: .planning/PROJECT.md (updated 2026-04-15)

**Core value:** Operador (Henrique) monitora multiplos clientes em um unico dashboard seguro e gera relatorios profissionais que demonstram diligencia tecnica perante a LGPD.
**Current focus:** Phase 18 — observability-hardening

## Current Position

Phase: 18 (observability-hardening) — EXECUTING
Plan: 10 of 13 (Wave 1 + 2a + 2b + 2c + 2d + 4 done: 18-01, 18-02, 18-13, 18-05, 18-10, 18-03, 18-04, 18-06, 18-09, 18-08 — Wave 3 next: 18-07 auth migration + 18-11 Better Stack)
Status: Ready to execute Wave 3 (HIGH RISK — auth migration)
Last activity: 2026-04-17

Progress: [░░░░░░░░░░░░░░░░░░░░] 0%

## Performance Metrics

**Velocity:**

- Total plans completed: ~44 (across v1.0 + v2.0 + v3.0 SaaS)
- Average duration: ~10min (recent phases trending longer due to complexity)
- Total execution time: ~7 hours

**By Phase (recent):**

| Phase | Plans | Total | Avg/Plan |
|-------|-------|-------|----------|
| 14 | 5/5 | complete | ~32min |
| 15 | 3/3 | complete | ~15min |
| 16-19 | 0/? | not started | - |

**Recent Trend:**

- Last 5 plans: 14-03 (40min), 14-04 (83min), 14-05 (9min), 15-01 (15min), 15-02+03 (~20min)
- Trend: Variable (deploy phases may be slower due to manual infra steps)

| Phase 18 P01 | 4min | 1 tasks | 7 files |
| Phase 18 P02 | 6min | 1 tasks | 7 files |
| Phase 18 P13 | 20min | 2 tasks | 2 files (inclui checkpoint flyctl + deploy prod) |
| Phase 18 P05 | 8min | 2 tasks | 3 files |
| Phase 18 P10 | 10min | 2/3 tasks (Task 3 deferred) | 3 files + 3 Fly secrets |
| Phase 18 P03 | 12min | 3 tasks | 5 files |
| Phase 18 P04 | 7min | 3 tasks | 7 files |
| Phase 18 P06 | 12 | 3 tasks | 4 files |
| Phase 18 P09 | 9 | 2 tasks | 4 files |

## Accumulated Context

### Decisions

Decisions are logged in PROJECT.md Key Decisions table.
Recent decisions affecting current work:

- [v3.0 Deploy]: Stack: Vercel (frontend) + Fly.io (backend/celery) + Supabase + Upstash + Cloudflare + Better Stack + Sentry
- [v3.0 Deploy]: Supabase production must be SEPARATE project from dev
- [v3.0 Deploy]: Fly.io needs 3 separate processes: backend, celery-worker, celery-beat
- [v3.0 Deploy]: Stripe live keys configured but NOT activated (CNPJ pending)
- [v3.0 Deploy]: NEVER monitor Cyphron with Cyphron itself
- [Phase 18]: D-02 schema cleanup atomico: 7 arquivos renomeados de email_alerts_enabled/email_report_enabled para email_notifications_enabled em commit unico (9148c89), destravando GET /api/admin/clients/ em producao
- [Phase 18]: Plan 18-05: require_admin_aal2 added atomically with ADMIN_EMAILS config field (prerequisite injection from reordered execution); legacy get_current_user intact for Plan 18-07 migration
- [Phase 18]: 18-03: Sentry Python SDK wired via init_sentry() (first call in main.py) + before_send scrubber (regex CPF/CNPJ/card/email + sensitive keys/headers denylists) + SENTRY_RELEASE staged from github.sha on every deploy. Drops environment=local events. LGPD D-20 compliant.
- [Phase 18]: 18-04: Sentry React SDK wired via initSentry() in main.tsx + ErrorBoundary wrapping App inside BrowserRouter + ErrorFallback (UI-SPEC Flow C pt-BR verbatim) + @sentry/vite-plugin for source map upload. beforeSend mirrors backend scrubber (CPF/CNPJ/card/email regex + SENSITIVE_KEYS + SENSITIVE_HEADERS) for LGPD D-20 parity. Tasks 1-3 code done; Task 4 (Vercel env vars + live UI verification) pending user action.
- [Phase 18]: Plan 18-06: Admin MFA UI entregue (OtpInput + MfaEnrollPage + MfaChallengePage) com strings pt-BR verbatim UI-SPEC. Step 1 'Sair' (W2 fix) wired a supabase.auth.signOut + /admin/login. Task 4 (toggle TOTP Supabase + E2E scan real) aguarda user action — testável completa apos Plan 18-07 migrar henrique para auth.users.
- [Phase 18]: Plan 18-09: Limiter migrou para Upstash Redis storage_uri + swallow_errors; /api/auth/forgot-password subiu de 3 para 5/15min (D-27 admin-hardening literal em owned code); /api/auth/login + /api/client/auth/signup em 7/15min (D-27 login/signup cap); conftest faz swap para MemoryStorage para suite rodar sem Redis local

### Pending Todos

- [follow-up] Add "Novo cliente" button to /admin/clientes page (found as gap during 14-04 smoke test)
- [follow-up] Investigate 500 on /api/reports/ endpoint (seen during 14-04 smoke test)
- [18-09 Task 3 pending] Supabase dashboard: set Authentication → Rate Limits → "Sign-ins per hour per IP" = 12 + doc em Bitwarden (ver 18-09-SUMMARY.md §Task 3)
- [deploy-ready] Ensure CI/CD injects STRIPE_PRICE_ID_COMPLETO before `alembic upgrade head`
- [deploy-ready] Phase 18 finalize: enable GitHub branch protection on master (D-25, plan 18-10 Task 3 deferred — steps documented in 18-10-SUMMARY.md)
- [hygiene] Cleanup tracked file `backend/=1.40.0` (looks like `pip install pkg>=1.40.0` redirect typo)

### Roadmap Evolution

- 2026-04-15: Milestone v3.0 Production Deploy roadmapped -- 4 phases (16-19), 30 requirements, coarse granularity

### Blockers/Concerns

- v2.0 Phase 7 still has 2 incomplete plans (07-02, 07-03)
- v3.0 Phase 11 (Signup & Onboarding) and Phase 12 plan 06 still incomplete from SaaS milestone
- Stripe PIX activation blocked on CNPJ (Stripe Brazil account verification)

## Session Continuity

Last session: 2026-04-17T18:08:54.263Z
Stopped at: Plan 18-09 Tasks 1+2 complete (commits 34d6142, 1192c91); Task 3 awaiting Supabase dashboard rate limit config (human-action)
Resume file: None
