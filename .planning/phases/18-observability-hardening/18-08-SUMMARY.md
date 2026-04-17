---
phase: 18-observability-hardening
plan: 08
subsystem: backend/cors + middleware/cf-access
tags: [hardening, cors, cloudflare-access, zero-trust, d-23, d-28, hard-02, t-18-15, t-18-16]
dependency_graph:
  requires: []
  provides:
    - "CORS strict allowlist (somente cyphronsec.com + www.cyphronsec.com em prod; sem cyphron.vercel.app)"
    - "CF Access middleware path-scoped em /api/admin/* apenas (evita regressao Phase 17 que quebrou fluxo cliente)"
    - "CF Access Application 'Cyphron Admin' no Zero Trust com One-time PIN + Email policy (henrique@cyphron.com + henriqueaporfirio@gmail.com fallback)"
    - "CF_AUD_TAG + CF_TEAM_DOMAIN (com https://) setados em Fly secrets"
  affects:
    - backend/app/main.py (CORS allowlist + _ALLOWED_CORS_ORIGINS set)
    - backend/app/middleware/cf_access.py (PROTECTED_PREFIXES inversion)
    - "Fly secrets: CF_AUD_TAG, CF_TEAM_DOMAIN"
    - "Cloudflare Zero Trust: Application 'Cyphron Admin' + Policy 'Cyphron Admin Staff'"
tech_stack:
  added: []
  patterns:
    - "CF Access path-scoped via PROTECTED_PREFIXES tuple instead of EXEMPT_PATHS set"
    - "CORS allow_origins split prod/dev via BACKEND_URL prefix check"
    - "CF Access JWKS validation via httpx.get(f'{CF_TEAM_DOMAIN}/cdn-cgi/access/certs') — requires https:// protocol in CF_TEAM_DOMAIN"
key_files:
  created: []
  modified:
    - backend/app/main.py
    - backend/app/middleware/cf_access.py
decisions:
  - "D-23: CF Access reativado ESCOPADO em /api/admin/* — rotas cliente (/api/client/*) e auth (/api/auth/*) ficam publicas atras de WAF Cloudflare normal"
  - "D-24: identity providers One-time PIN (primary) + emergency henriqueaporfirio@gmail.com PIN fallback (sem Google OAuth por ora — setup 15min extras sem ROI imediato)"
  - "D-28: CORS strict em prod — apenas cyphronsec.com + www.cyphronsec.com; cyphron.vercel.app removido"
metrics:
  duration: "~25min (code 10min + CF Application setup 10min + debug CF_TEAM_DOMAIN https 5min)"
  tasks_completed: 3
  files_modified: 2
  commits: 2
  completed_at: "2026-04-17T19:45:00Z"
threats_mitigated:
  - "T-18-15 (Spoofing admin access): CF Access edge + backend JWKS validation + Supabase auth = 3 camadas defense-in-depth"
  - "T-18-16 (Information disclosure via CORS): allowlist restrita evita cross-origin reads de dominios maliciosos"
bugs_found_fixed_during_execution:
  - "CF_TEAM_DOMAIN setado como 'cyphron.cloudflareaccess.com' (sem protocol) causou httpx.UnsupportedProtocol no middleware; fix: 'https://cyphron.cloudflareaccess.com'"
  - "Este bug nao foi capturado por Sentry porque o crash aconteceu DENTRO do Sentry SDK httpx integration (edge case — SDK wrappa httpx client e quebra ao tentar instrumentar request com URL invalida). Logs Fly revelaram traceback completo"
---

# Phase 18 Plan 08: CORS strict + CF Access path-scope Summary

Duas mudancas pareadas de hardening: (1) CORS allowlist restrita em prod (remove cyphron.vercel.app conforme D-28/HARD-02) e (2) CF Access middleware path-scoped em /api/admin/* apenas (inverte logica pre-existente que protegia tudo exceto /health — evita regressao Phase 17 que quebrou fluxo cliente). CF Access Application "Cyphron Admin" reativada no Cloudflare Zero Trust com One-time PIN e policy de emails whitelisted. Validado ponta a ponta em producao: 3 camadas defense-in-depth (CF edge + backend JWKS + Supabase) funcionando.

## One-liner

CORS allowlist strict (cyphronsec.com only em prod) + middleware CF Access invertido pra proteger APENAS /api/admin/* (rotas cliente publicas) + CF Access Application ativa em Zero Trust com PIN email auth, validado E2E em producao com 3 camadas de auth respondendo corretamente (302 edge redirect sem cookie, 401 backend sem Supabase JWT com cookie CF valido).

## Objective

Entregar HARD-02 (CORS strict) e D-23 (CF Access path-scoped). Restabelecer camada de zero-trust em /api/admin/* sem regredir o bug da Phase 17 que quebrou fluxo cliente quando CF Access protegia tudo.

## What Was Built

### Task 1: CORS strict allowlist (commit `52a1089`)

**Arquivo:** `backend/app/main.py`

**Mudanca:**
- Removido `https://cyphron.vercel.app` do `_ALLOWED_CORS_ORIGINS` set e `CORSMiddleware` allow_origins (D-28)
- Producao agora tem apenas: `https://cyphronsec.com` + `https://www.cyphronsec.com`
- Dev mantem: `http://localhost:5173` + `http://localhost:5175`
- `_is_prod` check via `settings.BACKEND_URL.startswith("http://localhost")` preservado
- Sentry `init_sentry()` (do 18-03) preservado como primeira chamada em main.py

**Rationale:** cyphron.vercel.app e preview domain, nao production. Aceitar CORS de preview pode expor dev builds a usuarios finais.

### Task 2: CF Access middleware path-scope (commit `aa9c0e0`)

**Arquivo:** `backend/app/middleware/cf_access.py`

**Mudanca logica:**
- Antes: `EXEMPT_PATHS = {"/health"}` — protegia tudo exceto /health (regressao Phase 17)
- Depois: `PROTECTED_PREFIXES = ("/api/admin",)` — protege apenas /api/admin/* (D-23)

**Comportamento pos-mudanca:**
- `/health` → passa (sem JWT)
- `/api/auth/*` → passa (sem JWT) — rotas de auth publicas
- `/api/client/*` → passa (sem JWT) — rotas cliente publicas
- `/api/admin/*` → exige JWT CF Access valido (cookie `CF_Authorization` ou header `Cf-Access-Jwt-Assertion`)
- Se `CF_AUD_TAG` estiver vazio/None → middleware e no-op (graceful degradation — estado Phase 17)

### Task 3: CF Access Application reativada (manual, Cloudflare Zero Trust)

**Application criada:**
- Name: `Cyphron Admin`
- Type: Self-hosted
- Destination: `api.cyphronsec.com/api/admin/*`
- Session Duration: 24 hours
- AUD Tag: `317f3a6bbd949a84bbe093e2e2e01b5d8b187e6827095e2b35a6f2998f9cf77e`
- Team Domain: `cyphron.cloudflareaccess.com`

**Identity Providers:** One-time PIN (Google OAuth adiado — setup 15min extras sem ROI imediato; PIN email e suficiente pra 1 admin).

**Access Policy criada:**
- Name: `Cyphron Admin Staff`
- Action: Allow
- Session: 24h
- Include rules (OR):
  - Rule 1: `Emails = henrique@cyphron.com`
  - Rule 2: `Emails = henriqueaporfirio@gmail.com` (emergency fallback via Gmail pessoal)

**Fly secrets setados:**
- `CF_AUD_TAG="317f3a6bbd949a84..."`
- `CF_TEAM_DOMAIN="https://cyphron.cloudflareaccess.com"` (CRITICO: precisa do `https://` prefix pra httpx aceitar)

### Bug de deploy + fix durante execucao

**Sintoma:** apos primeira setagem de secrets Fly (`CF_TEAM_DOMAIN="cyphron.cloudflareaccess.com"` sem protocol), acesso autenticado a `/api/admin/clients/` retornava **500 Internal Server Error**.

**Root cause (via flyctl logs):**
```
httpx.UnsupportedProtocol: Request URL is missing an 'http://' or 'https://' protocol.
```
Middleware `cf_access.py` chama `httpx.get(f"{CF_TEAM_DOMAIN}/cdn-cgi/access/certs")` pra pegar JWKS. Sem `https://` prefix, httpx rejeita URL relativa.

**Fix:** `flyctl secrets set CF_TEAM_DOMAIN="https://cyphron.cloudflareaccess.com" -a cyphron-backend`.

**Lesson learned (registrado em follow-ups):**
- Middleware deveria validar/normalizar `CF_TEAM_DOMAIN` no startup (adicionar `https://` se ausente ou raise ValueError)
- Erro NAO foi capturado por Sentry: o crash aconteceu DENTRO do Sentry SDK httpx integration (edge case raro; SDK wrappa httpx e quebra ao instrumentar request com URL invalida). Defense-in-depth: Fly logs sempre disponiveis como fallback

### Validacao E2E em producao

**Smoke tests (curl):**

| Rota | Status | Comportamento |
|------|--------|---------------|
| `/health` | 200 | Passa livre (Fly backend responde) |
| `/api/auth/login` | 401 | Path-scope OK: CF nao intercepta; backend retorna 401 de cred invalid |
| `/api/admin/clients/` (sem cookie) | 302 | CF Access edge redireciona pra `cyphron.cloudflareaccess.com/cdn-cgi/access/login/...` |
| `/api/admin/clients/` (com cookie CF + sem Supabase JWT) | 401 | Backend middleware valida CF JWT, passa; `get_current_user` retorna 401 por missing Bearer |

**Browser E2E:**
- Janela anonima: acessar `https://api.cyphronsec.com/api/admin/clients/`
- Interstitial CF Access apareceu
- Email `henrique@cyphron.com` → PIN 6-dig recebido por email → cola → autentica
- Redirect de volta pra `api.cyphronsec.com/api/admin/clients/`
- Response: `{"detail":"Not authenticated"}` (JSON 401 limpo, sem 500)

## Acceptance Criteria — Resultado

- [x] CORS allowlist em main.py: producao tem apenas cyphronsec.com + www.cyphronsec.com (cyphron.vercel.app removido)
- [x] `_ALLOWED_CORS_ORIGINS` set sincronizado com CORSMiddleware allow_origins
- [x] Sentry init preservado como primeira chamada em main.py
- [x] PROTECTED_PREFIXES = ("/api/admin",) no cf_access.py
- [x] Middleware no-op quando CF_AUD_TAG vazio (graceful degradation)
- [x] CF Access Application criada no Zero Trust com path /api/admin/* + PIN auth
- [x] Access Policy Cyphron Admin Staff com 2 emails whitelisted (OR)
- [x] CF_AUD_TAG + CF_TEAM_DOMAIN setados em Fly secrets (com https:// no team domain)
- [x] Smoke tests prod: /health 200, /api/auth/login 401 (nao 403), /api/admin/clients/ 302 sem cookie, 401 com cookie valido
- [x] Browser E2E: interstitial → PIN → JSON 401 limpo (nao mais 500)
- [x] backend/app/api/admin_clients.py e admin_plans.py UNTOUCHED (WIP do usuario)

## Threats Mitigated

| Threat ID | Category | Status |
|-----------|----------|--------|
| T-18-15 | Spoofing admin access | **Mitigated** — 3 camadas defense-in-depth: CF edge + backend JWKS validation + Supabase auth |
| T-18-16 | Information Disclosure via CORS | **Mitigated** — allowlist strict em prod evita cross-origin reads nao autorizados |

## Known Follow-ups

1. **cf_access.py normalizacao CF_TEAM_DOMAIN**: adicionar validacao no startup que rejeita ou normaliza CF_TEAM_DOMAIN sem protocol (`if not CF_TEAM_DOMAIN.startswith("http"): CF_TEAM_DOMAIN = f"https://{CF_TEAM_DOMAIN}"` ou raise ConfigError). Evita o 500 de hoje.
2. **SPA frontend + CF Access UX**: quando user logar em React `/admin/login` normal, ele chama `/api/admin/*` via fetch. Sem cookie CF_Authorization valido, vira 302 que fetch nao segue → admin dashboard quebra com CORS. Solucao futura: (a) adicionar segunda CF Access Application pra `cyphronsec.com/admin/*` (frontend) pra interstitial disparar antes do React montar; OU (b) instruir usuario a primeiro acessar `api.cyphronsec.com/api/admin/clients/` uma vez pra pegar cookie, depois usar SPA normal. Registrar como backlog [phase-19 UX].
3. **Google OAuth no CF Access**: quando for onboardar Igor ou outro admin, ativar Google OAuth como identity provider (requer OAuth client no Google Cloud Console + callback URL, ~15min).
4. **Sentry + httpx edge case**: reportar bug pro Sentry Python SDK onde httpx integration crasha com UnsupportedProtocol antes de capturar o evento. Documentar em issue interno.

## Decisions Honored

- **D-23**: CF Access path-scope em /api/admin/* apenas. Rotas cliente/auth publicas com WAF normal.
- **D-24**: Identity providers Email (One-time PIN) + Gmail fallback. Google OAuth adiado.
- **D-28**: CORS strict em prod. cyphron.vercel.app removido.
- **HARD-02**: Reativado CF Access com admin-only scope, zero regressao no fluxo cliente.

## Commits Created

| Hash | Subject | Files |
|------|---------|-------|
| `52a1089` | feat(18-08): CORS strict allowlist (HARD-02 / D-28) | backend/app/main.py |
| `aa9c0e0` | feat(18-08): CF Access middleware path-scope (D-23) | backend/app/middleware/cf_access.py |

(Task 3 = Cloudflare dashboard + Fly secrets — state externo, documentado aqui com AUD tag + team domain; sem commit.)

## What This Unblocks

- **18-07 auth migration (Wave 3)** agora tem 3 camadas de defesa ativas na /admin: CF Access + backend JWKS + Supabase. Mesmo se algo quebrar no 18-07, rollback parcial (`flyctl secrets unset CF_AUD_TAG`) ou rollback total preservam acesso.
- **Observabilidade ativa** em caso de regressao: Sentry capturando, Fly logs persistentes, CF Access audit logs no Zero Trust dashboard.
- **18-12 dogfooding** cyphronsec.com como cliente: rotas cliente (/api/client/*) publicas, nao bloqueadas por CF Access — user pode criar conta cliente de teste sem passar pelo interstitial admin.
