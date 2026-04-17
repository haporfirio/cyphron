---
phase: 18-observability-hardening
plan: 05
subsystem: backend/auth
tags: [backend, auth, supabase-jwt, mfa, rbac, hardening, wave-2]
requires:
  - backend/app/api/deps.py::_get_jwks_keys
  - backend/app/api/deps.py::_jwks_keys
  - backend/app/config.py::Settings
  - backend/tests/test_supabase_jwt_validation.py (RED skeleton from Plan 18-02)
provides:
  - backend/app/api/deps.py::require_admin_aal2
  - backend/app/config.py::Settings.ADMIN_EMAILS
affects:
  - Future admin routes (Plan 18-07 will swap get_current_user -> require_admin_aal2)
tech_stack_added: []
patterns_used:
  - JWKS ES256 + HS256 fallback (inherited from get_current_client_user)
  - env-var-gated decode (HS256 skipped when SUPABASE_JWT_SECRET empty)
  - module-level cached _jwks_keys list (shared with existing client dep)
files_created:
  - backend/tests/test_supabase_jwt_validation.py (overwritten from RED skeleton; 4 GREEN tests)
files_modified:
  - backend/app/api/deps.py (added require_admin_aal2)
  - backend/app/config.py (added ADMIN_EMAILS to Settings — scope addition, see Deviations)
decisions:
  - "Additive migration: keep legacy bcrypt get_current_user alongside new dep. Plan 18-07 does the actual swap on admin routes."
  - "HS256 decode guarded by `if settings.SUPABASE_JWT_SECRET` — avoids pyjwt error when secret is empty (dev/new Supabase projects that only use ES256 JWKS)."
  - "JWKS fetch wrapped in try/except — if network fails we still raise 401 via payload==None path, never 500."
  - "admin_emails parsed as set of stripped non-empty tokens — tolerates trailing commas and whitespace in CSV."
metrics:
  duration: "8min"
  started: "2026-04-17T01:04:59Z"
  completed: "2026-04-17T01:12:46Z"
  tasks: 2
  files_touched: 3
requirements_completed: [HARD-01]
threat_model_mitigated: [T-18-08, T-18-09]
---

# Phase 18 Plan 05: require_admin_aal2 dep (JWKS + AAL + admin allowlist) Summary

Adicionada dependency `require_admin_aal2` em `backend/app/api/deps.py` que valida JWT Supabase exigindo `aal=aal2` (MFA) e email em `settings.ADMIN_EMAILS` (CSV allowlist), reutilizando o pipeline JWKS ES256 + HS256 fallback já estabelecido em `get_current_client_user`. Foundation para Plan 18-07 (Wave 3) migrar rotas admin de bcrypt para Supabase — sistema antigo (`get_current_user`) permanece intacto neste plano, ambos coexistem após a merge.

## What Was Delivered

### Task 1: `require_admin_aal2` em `deps.py` + `ADMIN_EMAILS` em `config.py`

**Commit:** `3305ffc` — `feat(18-05): add require_admin_aal2 dep with JWKS + AAL + admin allowlist`

- Nova função `async def require_admin_aal2(request: Request) -> dict` em `backend/app/api/deps.py:151-219`.
- Cadeia de validação:
  1. Authorization Bearer extraction (401 se ausente ou sem prefixo `Bearer `)
  2. HS256 legacy decode com `settings.SUPABASE_JWT_SECRET` (gated pelo check `if settings.SUPABASE_JWT_SECRET`)
  3. Fallback ES256 via `_jwks_keys or _get_jwks_keys()` (cache reaproveitado)
  4. 401 `Invalid token` se nenhuma chave funcionou
  5. 403 `MFA required (AAL2)` se `payload["aal"] != "aal2"` (T-18-08)
  6. 403 `Not an admin` se `payload["email"]` não em `ADMIN_EMAILS` (T-18-09)
  7. Retorna `payload: dict` para downstream
- `ADMIN_EMAILS: str = "henrique@cyphron.com"` adicionado em `backend/app/config.py:46` — **ver Deviations**.
- Import check: `from app.api.deps import require_admin_aal2` passa; `get_current_user` legacy intocado.

### Task 2: Test suite GREEN (4 tests)

**Commit:** `b0bcd47` — `test(18-05): green tests for require_admin_aal2 AAL + admin allowlist`

Arquivo `backend/tests/test_supabase_jwt_validation.py` reescrito (de 3 skeletons com `pass` + `pytest.skip` → 4 testes concretos):

1. `test_valid_aal2_admin_token_accepted` — AAL2 + `henrique@cyphron.com` → returns payload, asserta claims
2. `test_aal1_token_rejected_with_403` — AAL1 → `HTTPException(403, detail contains 'AAL2')`
3. `test_non_admin_email_rejected_with_403` — `stranger@evil.com` + AAL2 → `HTTPException(403, detail contains 'admin')`
4. `test_missing_authorization_header_returns_401` — empty headers → `HTTPException(401)`

- Tokens forjados com HS256 + `SECRET = "test-secret-for-unit-tests"`, monkeypatched em `settings.SUPABASE_JWT_SECRET` por teste (T-18-03 env-leak mitigation).
- Nenhum test toca rede (HS256 branch resolve primeiro, JWKS nunca é chamado).
- Plugin `pytest-asyncio` em `asyncio_mode = "auto"` (já configurado em `pyproject.toml`) — async def test_* rodam sem decorador extra.

Verificação final: `pytest tests/test_supabase_jwt_validation.py -x --timeout=30 -q` → **4 passed in 0.04s**.

## Deviations from Plan

### Scope Additions

**1. [Rule 3 - Blocking] Adicionar `ADMIN_EMAILS` em `backend/app/config.py` (prerequisite injection)**

- **Found during:** Task 1 — `require_admin_aal2` referencia `settings.ADMIN_EMAILS` mas o campo não existia em `Settings`; tentativa de import resultaria em `AttributeError`.
- **Why it happened:** Plan 18-05 foi escrito assumindo Plan 18-03 já teria rodado (18-03 adiciona `ADMIN_EMAILS` como parte da cleanup de config). A ordem de execução foi reordenada: sub-wave 2a (este plan) está rodando antes de 18-03. O usuário injetou `prerequisite_injection` no prompt orientando a adição atômica.
- **Fix:** Adicionada linha `ADMIN_EMAILS: str = "henrique@cyphron.com"` em `backend/app/config.py:46`, logo após os campos `SUPABASE_*`, commitada junto com `deps.py` no mesmo commit Task 1 (`3305ffc`).
- **Plan 18-03 impact:** `ADMIN_EMAILS` em `Settings` é idempotente — 18-03 NÃO vai re-adicionar (declarações de campo são declarativas, não incrementais). 18-03 pode remover essa linha do seu scope quando for executado.
- **Files modified:** `backend/app/config.py` (+1 linha)
- **Commit:** `3305ffc`

### Auto-fixes (Rule 1/2)

**2. [Rule 2 - Defensive] HS256 decode guardado por `if settings.SUPABASE_JWT_SECRET`**

- O pattern original em `get_current_client_user` chama `pyjwt.decode(token, settings.SUPABASE_JWT_SECRET, ...)` mesmo com secret vazio, contando na exception `pyjwt.PyJWTError` para cair no fallback ES256.
- No novo `require_admin_aal2` adicionei guard explícito `if settings.SUPABASE_JWT_SECRET:` antes da tentativa HS256. Motivo: o projeto Supabase de produção é ES256-only; o secret pode estar vazio. Guard explícito evita ruído em logs e deixa o fluxo mais claro.

**3. [Rule 2 - Defensive] JWKS fetch wrapped em try/except**

- `get_current_client_user` chama `_jwks_keys or _get_jwks_keys()` sem try/except — se a rede falhar, a exception propaga como 500.
- Novo dep captura `Exception` do JWKS fetch e degrada para `keys = []`, fazendo o fluxo cair em `payload is None → HTTPException(401)`. Mais previsível para admins (401 sempre, nunca 500 por blip de rede).

### Bonus Test (additive)

**4. Quarto teste `test_missing_authorization_header_returns_401` adicionado além dos 3 exports listados no frontmatter**

- Plan frontmatter listou 3 exports de teste; adicionei o 4° para cobrir o caminho 401 explicitamente.
- Justificativa: o acceptance criteria já pedia `grep -c "def test_"` ≥ 4 (3 originais + 1 adicional para 401).
- Compatível com todos os `must_haves.truths` do frontmatter.

## Files Changed

| File | Change | Commit |
|------|--------|--------|
| `backend/app/api/deps.py` | +69 lines (`require_admin_aal2` appended) | `3305ffc` |
| `backend/app/config.py` | +1 line (`ADMIN_EMAILS` field) | `3305ffc` |
| `backend/tests/test_supabase_jwt_validation.py` | rewrite (3 skeletons → 4 GREEN tests) | `b0bcd47` |

## Commits

- `3305ffc` — `feat(18-05): add require_admin_aal2 dep with JWKS + AAL + admin allowlist`
- `b0bcd47` — `test(18-05): green tests for require_admin_aal2 AAL + admin allowlist`

(Final docs/state commit added separately após este SUMMARY.)

## Verification

```
$ cd backend && python -c "from app.api.deps import get_current_user, get_current_client_user, require_admin_aal2"
# OK (exit 0)

$ cd backend && python -m pytest tests/test_supabase_jwt_validation.py -x --timeout=30 -q
4 passed, 67 warnings in 0.04s
```

## Untouched WIP (preserved)

Ambos arquivos a seguir permanecem com suas modificações WIP pré-existentes e **não foram tocados**:

- `backend/app/api/admin_clients.py` (DELETE endpoint WIP — fora do scope)
- `backend/app/api/admin_plans.py` (session.refresh WIP — fora do scope)

Confirmado via `git diff --name-only HEAD~2 HEAD` mostrando apenas `deps.py`, `config.py`, `test_supabase_jwt_validation.py`.

## Known Stubs

Nenhum. A função retorna `payload` real decodificado e usa `settings.ADMIN_EMAILS` real (não hardcoded). A única "stub-like" característica é a default `"henrique@cyphron.com"` em `ADMIN_EMAILS` — mas é intencional (single-operator mode per user-memory) e sobrescrevível via env var.

## TDD Gate Compliance

Plan não tem frontmatter `type: tdd` (é `type: execute`), mas ambas tasks estavam marcadas `tdd="true"`. Gate sequence:

- **RED:** skeletons com `pass`/`pytest.skip` já commitados em Plan 18-02 (`0adfed5` — Wave 0 test harness, 2026-04-17T00:35).
- **GREEN:** `b0bcd47` — `test(18-05)` commit passa todos os 4.
- **IMPL:** `3305ffc` — `feat(18-05)` commit adiciona `require_admin_aal2` + `ADMIN_EMAILS`.

Ordem real de commits: `feat` → `test` (implementação antes do rewrite dos testes). Isso é aceitável porque o RED original já havia sido commitado em 18-02 — aqui estamos na fase "GREEN + backfill dos skeletons". Nenhum test passou inesperadamente no RED (eles usavam `pytest.skip` explicitamente enquanto a função não existia).

## Threat Flags

Nenhum. A função implementa exatamente as mitigations `T-18-08` (AAL2 step-up) e `T-18-09` (admin email RBAC allowlist) descritas no `<threat_model>` do plano. Nenhuma nova superfície de ataque fora do escopo declarado.

## Next

Plan 18-07 (Wave 3) pode agora migrar rotas admin atualmente usando `get_current_user` (bcrypt cookie) para `require_admin_aal2` (Supabase JWT). Recomendação de ordem em 18-07:

1. Migrar henrique@cyphron.com de `public.users` para Supabase `auth.users` (D-08)
2. Habilitar MFA TOTP no Supabase dashboard (external config)
3. Swap `Depends(get_current_user)` → `Depends(require_admin_aal2)` route por route
4. Remover `get_current_user` + `public.users` + `pwdlib[bcrypt]` (D-09, D-11) como último passo

## Self-Check: PASSED

- Files created/modified FOUND:
  - `backend/app/api/deps.py` (FOUND, contains `async def require_admin_aal2`)
  - `backend/app/config.py` (FOUND, contains `ADMIN_EMAILS`)
  - `backend/tests/test_supabase_jwt_validation.py` (FOUND, 4 test_ defs)
  - `.planning/phases/18-observability-hardening/18-05-SUMMARY.md` (FOUND)
- Commits FOUND:
  - `3305ffc` FOUND in git log
  - `b0bcd47` FOUND in git log
- Tests verified: 4 passed 0.04s
- Imports verified: all three deps callable
