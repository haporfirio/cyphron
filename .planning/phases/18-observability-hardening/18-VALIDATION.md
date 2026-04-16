---
phase: 18
slug: observability-hardening
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-04-16
---

# Phase 18 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution. Filled by the planner after PLAN.md files are written. This draft captures known Wave 0 tests identified during research.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 7.x (backend) + Playwright (E2E, opcional) |
| **Config file** | `backend/pyproject.toml` or `backend/pytest.ini` (verificar) |
| **Quick run command** | `cd backend && pytest -x -q tests/` |
| **Full suite command** | `cd backend && pytest --cov=app tests/` |
| **Estimated runtime** | ~60s |

---

## Sampling Rate

- **After every task commit:** Run `pytest -x -q tests/test_<module>.py`
- **After every plan wave:** Run `pytest -x -q tests/`
- **Before `/gsd-verify-work`:** Full suite must be green + production smoke tests (curl + browser)
- **Max feedback latency:** 60s

---

## Per-Task Verification Map

*To be filled by planner after PLAN.md creation. Draft scaffold below.*

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 18-XX-XX | XX | X | OBS-01 | T-18-xx | Sentry init capta exception com scrubbing PII | integration | `pytest -k test_sentry_init` | ❌ W0 | ⬜ pending |
| 18-XX-XX | XX | X | OBS-02 | — | Sentry React ErrorBoundary captura erro com component tree | manual | browser → trigger Error → Sentry dashboard | — | ⬜ pending |
| 18-XX-XX | XX | X | OBS-03 | — | Better Stack monitor detecta /health offline | manual | stop `fly machine stop <backend>` → BS alert em 3min | — | ⬜ pending |
| 18-XX-XX | XX | X | OBS-04 | — | Better Stack monitor detecta landing offline | manual | Vercel pause → BS alert em 3min | — | ⬜ pending |
| 18-XX-XX | XX | X | HARD-01 | T-18-xx | 6 login attempts em 15min → 429 | integration | `pytest -k test_rate_limit_login` | ❌ W0 | ⬜ pending |
| 18-XX-XX | XX | X | HARD-02 | T-18-xx | Request com Origin diferente → CORS bloqueia | integration | `pytest -k test_cors_strict` | ❌ W0 | ⬜ pending |
| 18-XX-XX | XX | X | HARD-03 | T-18-xx | Nenhum secret commitado, todos em Fly/Vercel | manual | `grep -r 'SECRET\|KEY\|TOKEN' .env*` + `flyctl secrets list` | — | ⬜ pending |
| 18-XX-XX | XX | X | HARD-04 | — | Stripe live placeholder em Fly secrets (dummy ok até CNPJ) | manual | `flyctl secrets list \| grep STRIPE_LIVE_` | — | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

Testes a criar ANTES de implementação (regression + integration harness):

- [ ] `backend/tests/test_sentry_init.py` — stub for OBS-01 (mock sentry_sdk, assert scrubbing hook filtra senha/CPF/CNPJ)
- [ ] `backend/tests/test_rate_limit.py` — stub for HARD-01 (simular 6 POSTs, esperar 429 no 6º)
- [ ] `backend/tests/test_cors_strict.py` — stub for HARD-02 (OPTIONS com Origin inválido → rejeitado)
- [ ] `backend/tests/test_cf_access_path_scope.py` — D-23 (CF Access aplicado em /api/admin/*, ignorado em /api/client/*, /api/auth/*, /health)
- [ ] `backend/tests/test_supabase_jwt_validation.py` — D-10 (JWT Supabase ES256 via JWKS valida)
- [ ] `backend/tests/test_schema_cleanup_regression.py` — D-02 regression (GET /api/admin/clients/ não 500 — fix ref `email_alerts_enabled`)
- [ ] `backend/tests/conftest.py` — shared fixtures (Supabase client mock, Redis test fixture, FastAPI TestClient)
- [ ] Playwright E2E (deferido para Fase 19 VAL-01..04 per CONTEXT.md deferred)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Sentry captura erro React real com source map | OBS-02 | Depende de Vercel build + Sentry source map upload | Trigger Error React → abrir Sentry issue → confirmar component tree + linhas legíveis |
| Better Stack alerta por email + push mobile | OBS-03/04 | Depende de infra externa + app BS mobile | Parar backend → aguardar email + push em ≤5min |
| MFA TOTP enrollment flow | D-12/D-13 | Requer Google Authenticator scan real | Admin login → QR code → scan no phone → TOTP verify → login concluído |
| CF Access Google OAuth + emergency PIN | D-24 | Fluxo interativo CF UI | Acessar /api/admin em incognito → redirect CF → login Google → OK. Segundo browser → PIN via email |
| Dogfooding cyphronsec.com como cliente ativo | D-06 | Operação manual no painel admin | Admin cria cliente `cyphronsec.com` → ativa monitores → dashboard live com dados reais |
| Jornada end-to-end (10 steps CONTEXT.md) | all OBS/HARD | Valida integração final antes de abrir paying | Executar manualmente cada step da user_journey com screenshot/log |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references (6 test files + conftest)
- [ ] No watch-mode flags
- [ ] Feedback latency < 60s
- [ ] `nyquist_compliant: true` set in frontmatter after planner completes

**Approval:** pending
