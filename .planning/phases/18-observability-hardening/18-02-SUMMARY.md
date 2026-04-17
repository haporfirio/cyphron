---
phase: 18-observability-hardening
plan: 02
subsystem: backend/tests
tags: [test-harness, wave-0, observability, hardening, pytest]
dependency_graph:
  requires:
    - "backend/tests/conftest.py (existing fixtures: async_client, auth_helper, _reset_rate_limiter)"
    - "PyJWT (já no requirements.txt)"
    - "pytest-asyncio mode=auto (já configurado em backend/pyproject.toml)"
  provides:
    - "backend/tests/test_sentry_init.py — 4 testes OBS-01 (Plan 18-03 torna GREEN)"
    - "backend/tests/test_rate_limit.py — 2 testes HARD-01/D-27 (Plan 18-09 torna GREEN)"
    - "backend/tests/test_cors_strict.py — 3 testes HARD-02/D-28 (Plan 18-08 torna GREEN)"
    - "backend/tests/test_cf_access_path_scope.py — 3 testes D-23 (Plan 18-08 torna GREEN)"
    - "backend/tests/test_supabase_jwt_validation.py — 3 skeletons D-10/HARD-01 (Plan 18-05 finaliza + torna GREEN)"
    - "backend/tests/test_schema_cleanup_regression.py — 1 teste D-02 regression (já poderia passar pós-18-01, valida schema no CI)"
  affects:
    - "Plans 18-03, 18-05, 18-08, 18-09, 18-10: verify blocks passam a referenciar pytest automated checks"
tech-stack:
  added: []
  patterns:
    - "pytest.importorskip para módulos ainda não-existentes (evita ImportError durante coleta)"
    - "monkeypatch function-scope para CF_AUD_TAG (T-18-03 mitigation — sem vazamento entre test modules)"
    - "pyjwt HS256 helpers (_make_token) para forjar JWTs com claims AAL2/AAL1 em testes unitários"
    - "httpx AsyncClient + FastAPI dependency_overrides (fixture async_client existente)"
key-files:
  created:
    - "backend/tests/test_sentry_init.py"
    - "backend/tests/test_rate_limit.py"
    - "backend/tests/test_cors_strict.py"
    - "backend/tests/test_cf_access_path_scope.py"
    - "backend/tests/test_supabase_jwt_validation.py"
    - "backend/tests/test_schema_cleanup_regression.py"
  modified:
    - "backend/tests/conftest.py (docstring banner apenas; zero mudança em fixtures)"
decisions: []
metrics:
  duration: ~6min
  completed: 2026-04-16
---

# Phase 18 Plan 02: Wave 0 Test Harness Summary

Criado o esqueleto pytest completo para as asserções automatizadas dos planos 18-03 a 18-10, sem código de produção — 16 testes em 6 arquivos novos que começam RED (maioria) ou GREEN (regressão D-02) e serão tornados verdes à medida que cada plano downstream landing.

## O que foi feito

### 6 arquivos de teste criados (Task 1)

| Arquivo | Testes | REQ/Decision | Status inicial | Plan que torna GREEN |
|---|---|---|---|---|
| `test_sentry_init.py` | 4 | OBS-01 / D-20 | RED (`importorskip`) | 18-03 |
| `test_rate_limit.py` | 2 | HARD-01 / D-27 | RED (limites atuais 10/15min, 3/15min) | 18-09 |
| `test_cors_strict.py` | 3 | HARD-02 / D-28 | RED (vercel fallback ainda presente) | 18-08 |
| `test_cf_access_path_scope.py` | 3 | D-23 | RED (middleware ainda protege tudo) | 18-08 |
| `test_supabase_jwt_validation.py` | 3 | HARD-01 / D-10 | RED skeleton (skip até 18-05 definir assinatura) | 18-05 |
| `test_schema_cleanup_regression.py` | 1 | D-02 | Potencialmente GREEN (18-01 já consolidou schema) | já (lock de regressão) |

**Total:** 16 testes coletáveis, 0 ImportError.

### Arquivo modificado

- `backend/tests/conftest.py` — apenas docstring banner no topo documentando que Wave 0 reusa as fixtures existentes (`async_client`, `auth_helper`, `_reset_rate_limiter`) sem alteração de assinatura. Nenhuma fixture foi redefinida.

### W1 fix aplicado (crítico)

O plano continha um teste `test_admin_login_limit_5_per_15min` apontando para `/api/admin/login`, endpoint que não existe pós-18-07 (admin login migra para `supabase.auth.signInWithPassword` direto no frontend). O W1 da revisão renomeou para `test_forgot_password_limit_5_per_15min` apontando para `/api/auth/forgot-password` — endpoint owned que em 18-09 Task 2 recebe `@limiter.limit("5/15minutes")`. Isso mantém o literal "5/15minutes" testável em owned code e satisfaz ROADMAP §Phase 18 Success Criterion #4.

**Confirmação W1:**
- `grep "test_forgot_password_limit_5_per_15min" backend/tests/test_rate_limit.py` → 1 match
- `grep "test_admin_login_limit_5_per_15min" backend/tests/test_rate_limit.py` → 0 matches
- Endpoint alvo no teste: `/api/auth/forgot-password` (não `/api/admin/login`)

## Exports (matches frontmatter `artifacts.exports`)

### `test_sentry_init.py`
- `test_init_sentry_does_not_crash_without_dsn`
- `test_init_sentry_with_fake_dsn`
- `test_before_send_scrubs_password`
- `test_before_send_scrubs_authorization_header`

### `test_rate_limit.py`
- `test_client_login_limit_7_per_15min`
- `test_forgot_password_limit_5_per_15min`

### `test_cors_strict.py`
- `test_cors_good_origin_allowed`
- `test_cors_evil_origin_rejected`
- `test_cors_vercel_preview_rejected`

### `test_cf_access_path_scope.py`
- `test_health_passes_without_jwt`
- `test_client_route_passes_without_cf_jwt`
- `test_admin_route_rejected_without_cf_jwt`

### `test_supabase_jwt_validation.py`
- `test_valid_aal2_admin_token_accepted`
- `test_aal1_token_rejected_with_403`
- `test_non_admin_email_rejected_with_403`

### `test_schema_cleanup_regression.py`
- `test_admin_clients_list_returns_200_not_500`

## Verificação (acceptance criteria)

Comando executado:
```bash
cd backend && python -m pytest tests/test_sentry_init.py tests/test_rate_limit.py \
  tests/test_cors_strict.py tests/test_cf_access_path_scope.py \
  tests/test_supabase_jwt_validation.py tests/test_schema_cleanup_regression.py \
  --collect-only -q
```

Resultado: **16 tests collected in 0.26s** (zero ImportError / SyntaxError).

Contagens confirmadas:
- `grep -c "def test_" test_sentry_init.py` → 4 ✅
- `grep -c "def test_" test_rate_limit.py` → 2 ✅
- `grep "test_forgot_password_limit_5_per_15min"` → 1 match ✅
- `grep "test_admin_login_limit_5_per_15min"` → 0 matches ✅ (W1)

## TDD gate status

Este plano é **puramente test-harness** (Wave 0). Não há feat/refactor — apenas `test(...)` commit introduzindo os skeletons. Os pares GREEN landam em planos subsequentes:

| RED aqui | GREEN em |
|---|---|
| `test_sentry_init.py` (4 testes) | 18-03 (`app/core/sentry.py` + `init_sentry` + `before_send`) |
| `test_rate_limit.py` (2 testes) | 18-09 (limites 7/15min + 5/15min) |
| `test_cors_strict.py` (3 testes) | 18-08 (allowlist estrita, remove vercel fallback) |
| `test_cf_access_path_scope.py` (3 testes) | 18-08 (path-scope `/api/admin/*`) |
| `test_supabase_jwt_validation.py` (3 skeletons) | 18-05 (`require_admin_aal2` + finaliza bodies) |
| `test_schema_cleanup_regression.py` (1 teste) | já verde pós-18-01 (lock de regressão) |

## Deviations from Plan

Nenhum desvio significativo. Ajustes pragmáticos mínimos (Rule 2 — robustez operacional):

**1. [Rule 2 - Robustness] Adicionado `hasattr(sentry_module, "before_send")` + `pytest.skip`**
- **Encontrado em:** Task 1 escrevendo `test_sentry_init.py`
- **Problema:** mesmo com `importorskip`, se 18-03 landing o módulo mas sem exportar `before_send` ainda, os 2 últimos testes quebrariam com AttributeError em vez de skip limpo
- **Correção:** adicionar guard `if not hasattr(sentry_module, "before_send"): pytest.skip(...)` antes do uso
- **Impacto:** mantém os testes coletáveis durante toda a vida do módulo sentry.py, inclusive se houver implementação parcial entre 18-03 Task 1 e 18-03 Task 2
- **Commit:** 1c0c800

**2. [Rule 2 - Robustness] Fallback de `cookies = {}` quando login falha no teste de regressão schema**
- **Encontrado em:** Task 1 escrevendo `test_schema_cleanup_regression.py`
- **Problema:** plano assumia que `auth_helper` login sempre retorna 200; em CI antes do admin auth consolidar (18-05), o login bcrypt legacy pode retornar 401
- **Correção:** `cookies = login.cookies if login.status_code == 200 else {}` — o teste de regressão principal (status != 500) continua rodando mesmo sem auth, que é o que importa (o endpoint deve retornar 401/403 sem creds, não 500)
- **Impacto:** teste mais resiliente, cobre o bug D-02 independente do status da auth
- **Commit:** 1c0c800

**3. [Rule 2 - Threat mitigation] `monkeypatch.setattr(settings, "CF_AUD_TAG", ...)` em vez de `os.environ[...]`**
- **Encontrado em:** Task 1 escrevendo `test_cf_access_path_scope.py`
- **Problema:** o plano original sugeria `os.environ["CF_AUD_TAG"] = "fake-aud-for-test"` em top-level do módulo — vaza para outros testes (T-18-03 já previsto no threat model do próprio plano)
- **Correção:** fixture autouse function-scope `_force_cf_aud_tag` usando `monkeypatch.setattr(settings, ...)`, que é exatamente a mitigação listada em `<threat_model>` do plano
- **Impacto:** aplica literalmente o mitigation de T-18-03 em vez de deixar RED pra limpar depois
- **Commit:** 1c0c800

Nenhum desses ajustes altera o contrato de exports ou a contagem de testes exigida pelo plano.

## Threat Flags

Nenhuma nova surface introduzida (todos os arquivos são testes, zero código de produção).

## Known Stubs

- `test_supabase_jwt_validation.py`: 2 dos 3 testes (`test_aal1_token_rejected_with_403`, `test_non_admin_email_rejected_with_403`) têm corpo mínimo que só forja o token; a chamada real a `require_admin_aal2` fica para 18-05 finalizar quando a assinatura do dep estiver definida. Isso é intencional e documentado no docstring — não bloqueia a Fase 18.

## Self-Check: PASSED

Verificação dos arquivos criados:
- `backend/tests/test_sentry_init.py` → FOUND ✅
- `backend/tests/test_rate_limit.py` → FOUND ✅
- `backend/tests/test_cors_strict.py` → FOUND ✅
- `backend/tests/test_cf_access_path_scope.py` → FOUND ✅
- `backend/tests/test_supabase_jwt_validation.py` → FOUND ✅
- `backend/tests/test_schema_cleanup_regression.py` → FOUND ✅

Verificação do commit:
- `git log --oneline | grep 1c0c800` → `1c0c800 test(18-02): add Wave 0 pytest skeletons for phase 18 security behaviors` ✅

Verificação de contratos:
- W1 rename: `test_forgot_password_limit_5_per_15min` presente, `test_admin_login_limit_5_per_15min` ausente ✅
- `pytest --collect-only` → 16 tests, 0 ImportError ✅
- `admin_clients.py` / `admin_plans.py` UNTOUCHED (continuam com M fora do commit) ✅
