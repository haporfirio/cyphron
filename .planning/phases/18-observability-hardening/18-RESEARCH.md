# Phase 18: Observability & Hardening - Research

**Researched:** 2026-04-16
**Domain:** Observability (Sentry + Better Stack), Hardening (CF Access + MFA + CORS + Rate limit + Secrets), Auth consolidation (Supabase), schema cleanup
**Confidence:** HIGH (stack verificado via Context7 + docs oficiais; código base lido end-to-end)

## Summary

Fase 18 transforma a produção atual (backend Fly.io + frontend Vercel + Supabase + Upstash) em **operacionalmente segura e observável** antes do primeiro cliente pagante. Três pilares: (1) Sentry nativo em FastAPI e React com PII scrubbing LGPD-compliant, (2) hardening (CF Access path-scoped, MFA Supabase nativo, CORS estrito, rate limit diferenciado, branch protection), (3) consolidação (auth 100% Supabase removendo bcrypt, schema cleanup, UI cleanup, dogfooding cyphronsec.com). O escopo inclui validação end-to-end dos 10 passos da jornada do cliente.

**Bug crítico descoberto durante a pesquisa:** o log de produção `backend/fly-logs.txt:91-95` mostra `GET /api/admin/clients/` retornando **500 Internal Server Error** com `UndefinedColumnError: column clients.email_alerts_enabled does not exist`. Migration 009 já dropou essa coluna, mas `schemas/client.py:36,52,69`, `services/client_service.py:19-26`, `services/alert_email_service.py:151`, `services/monitor_service.py:229` e `api/clients.py:144` ainda referenciam o nome antigo — ou seja, D-02 não é uma limpeza cosmética, **está consertando um bug que quebra o painel admin agora mesmo em produção.** Esta é a primeira tarefa a executar na fase.

**Primary recommendation:** Ordem de execução sugerida — (1) schema cleanup + admin clients fix (destrava o painel), (2) auth migration Supabase + MFA (remove dual system), (3) CF Access path-scoped, (4) Sentry + Better Stack, (5) CORS strict + rate limits + branch protection, (6) dogfooding + jornada E2E. Cada etapa tem teste de fumaça concreto antes de avançar.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|--------------|----------------|-----------|
| Error capture (backend) | API (FastAPI + sentry-sdk) | — | Exceptions nascem no servidor; SDK captura via ASGI middleware |
| Error capture (frontend) | Browser (@sentry/react) | Build (Vite plugin) | Erros React acontecem no browser; source maps uploadados no build |
| Uptime monitoring | External (Better Stack) | — | Probe externo valida que o site está reachable da internet pública |
| Alert hub | External (Better Stack) | — | Concentrar Sentry+BS em um canal elimina 2 dashboards |
| PII scrubbing | API (before_send hook) + Browser (beforeSend hook) | — | Filtragem precisa acontecer antes do send; LGPD exige filtro na origem |
| CF Access JWT validation | API (middleware path-matched) | CF Edge (policy) | Middleware valida Authorization; CF Edge aplica policy antes da request sair |
| Rate limiting | API (SlowAPI + Upstash Redis) | — | Stateful counter precisa de store compartilhado entre réplicas Fly |
| IP extraction (rate limit key) | API (CF-Connecting-IP header) | CF Edge | CF já faz o trabalho; backend só confia no header quando veio de CF |
| MFA enrollment/verify | Browser (supabase-js) | Supabase Auth (auth.users + auth.mfa_factors) | SDK chama API Supabase; armazenamento em Supabase managed |
| MFA enforcement | API (JWT aal claim check) + Browser (AAL guard) | — | Backend valida `aal='aal2'` no JWT; frontend bloqueia rotas admin se AAL1 |
| Schema cleanup (email_notifications_enabled) | API (models + schemas + services) | Database (já migrado em 009) | Migration já rodou; falta alinhar código que ainda referencia nomes antigos |
| Secret rotation | Ops (fly secrets set + Vercel dashboard) | Runbook (docs) | Ação manual humana; código só consome env vars |
| Celery beat scheduling | Backend (celery-beat process, always-on) | Upstash Redis (broker) | `auto_start_machines` não acorda workers via Redis queue (ver Pitfall 2) |

## Standard Stack

### Core (Backend)

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| `sentry-sdk[fastapi]` | 2.56.0+ (latest 2.58.0) [VERIFIED: pypi 2026-04-16] | Error + APM do FastAPI | Oficial Sentry, auto-integra FastAPI/Starlette/Celery se libs em deps |
| `slowapi` | 0.1.9+ (já em uso) [VERIFIED: requirements.txt] | Rate limit | Já no projeto; Redis storage via `storage_uri` |
| `PyJWT` | 2.12.1+ (já em uso) [VERIFIED: requirements.txt] | Validar JWT Supabase (ES256) e CF Access (RS256) | Já usado para CF Access; adicionar fluxo Supabase |

### Core (Frontend)

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| `@sentry/react` | 10.49.0 (latest) [VERIFIED: npm 2026-04-16] | Error tracking React | Oficial; integra react-router v7 via `reactRouterV7BrowserTracingIntegration` |
| `@sentry/vite-plugin` | 5.2.0 (latest) [VERIFIED: npm 2026-04-16] | Source maps upload no build | Necessário pra stack traces legíveis em prod minified |
| `@supabase/supabase-js` | 2.103.2+ (já em uso) [VERIFIED: package.json] | MFA TOTP (enroll/challenge/verify), auth admin migração | Já no projeto; `supabase.auth.mfa.*` são métodos nativos |

### Supporting (SaaS)

| Service | Tier | Purpose | When to Use |
|---------|------|---------|-------------|
| Sentry Developer (free) | 5k erros/mês + 10k perf events [CITED: sentry.io pricing] | Erro backend + frontend | Suficiente para MVP pré-1º cliente pago |
| Better Stack Free | 10 monitores, 3-min checks, alertas ilimitados [VERIFIED: betterstack.com/pricing via WebSearch 2026] | Uptime + hub central | 2 monitores iniciais (backend `/health`, landing `cyphronsec.com`); 8 sobram pra expansão |
| Supabase MFA TOTP | Incluído em Free tier Supabase [CITED: supabase.com/docs/guides/auth/auth-mfa] | 2º fator admin | Habilitar em Project Settings → Authentication → MFA |
| Cloudflare Access | Free (até 50 users) [CITED: cloudflare.com/plans] | JWT validation admin | Zero Trust; já tinha `CF_AUD_TAG` (removido), reativar escopado |
| Upstash Redis | Free tier atual | SlowAPI storage + Celery broker | Já em uso; só passar `storage_uri` pro Limiter |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Sentry | Rollbar / LogRocket / self-hosted GlitchTip | Sentry é line padrão; GlitchTip é drop-in open source se custo estourar futuro [ASSUMED: não testado, deferred] |
| Better Stack | UptimeRobot / Pingdom / Datadog Synthetic | Better Stack tem webhook bidirecional + on-call embutido; UptimeRobot free é mais limitado (5 min checks no free) |
| Supabase MFA | Authy / Auth0 / pyotp custom | Supabase nativo evita TOTP custom (D-12); menos código pra manter |
| SlowAPI + Upstash | fastapi-limiter | SlowAPI já está no projeto; migração custaria tempo sem ganho |
| CF Access path-scoped | Rotas Cliente em subdomínio separado (ex: client.cyphronsec.com) | Subdomínio separado simplificaria CF Access (uma app protege tudo) mas exige reestruturar DNS+Vercel; path-scoped é menos invasivo |

### Installation

**Backend (add to `requirements.txt`):**
```
sentry-sdk[fastapi,celery,starlette]>=2.56.0
```

**Remove from `requirements.txt` (D-09 after migration):**
```
pwdlib[bcrypt]>=0.2.1   # remove when bcrypt path is fully dead
```

**Frontend:**
```bash
npm install @sentry/react
npm install --save-dev @sentry/vite-plugin
```

**Version verification (run before plan):**
```bash
pip index versions sentry-sdk | head -3
npm view @sentry/react version
npm view @sentry/vite-plugin version
```

## Architecture Patterns

### System Architecture Diagram

```
                              ┌──────────────────────────┐
                              │   Cloudflare Edge        │
                              │   (DNS + WAF + Access)   │
                              └──────────┬───────────────┘
                                         │
          ┌──────────────────────────────┼──────────────────────────────┐
          │                              │                              │
          ▼                              ▼                              ▼
┌───────────────────┐         ┌────────────────────┐         ┌──────────────────┐
│ cyphronsec.com    │         │ api.cyphronsec.com │         │ api.cyphronsec   │
│ (Vercel frontend) │         │ /api/admin/*       │         │ /api/auth/* +    │
│                   │         │ ← CF Access JWT    │         │ /api/client/*    │
│  React + Sentry   │         │   required         │         │ (WAF only,       │
│  @sentry/react    │         │                    │         │  no CF Access)   │
└──────┬────────────┘         └─────────┬──────────┘         └────────┬─────────┘
       │                                │                              │
       │       Supabase login           │                              │
       │  (signInWithPassword + MFA)    ▼                              ▼
       │                         ┌──────────────────────────────────────────┐
       ▼                         │ FastAPI (Fly.io gru, 2 workers)           │
┌───────────────────┐            │  ├── SentryASGI middleware                │
│ Supabase Auth     │            │  ├── CloudflareAccessMiddleware           │
│ - auth.users      │            │  │    (path-matched to /api/admin/*)     │
│ - auth.mfa_factors│            │  ├── CORSMiddleware (strict allowlist)   │
│ - JWKS (ES256)    │◄───────────┤  ├── SlowAPI Limiter (Upstash Redis)     │
└───────────────────┘  JWT       │  └── Route handlers (admin, client, auth) │
                       validate  └──────┬──────────────────┬─────────────────┘
                                        │                  │
                                        ▼                  ▼
                            ┌──────────────────┐  ┌──────────────────┐
                            │ Supabase Postgres│  │ Upstash Redis    │
                            │ (public.clients, │  │ (Celery broker + │
                            │  public.users*)  │  │  rate-limit KV)  │
                            └──────────────────┘  └────────┬─────────┘
                                                           │
                                                           ▼
                                              ┌────────────────────┐
                                              │ Celery worker/beat │
                                              │ (Fly.io, always-on)│
                                              │  + Sentry Celery   │
                                              └────────────────────┘

     Alerts pipeline:
     [Backend error] ──► Sentry ──► (webhook) ──► Better Stack ──► Email + Push
     [Frontend error] ─► Sentry ──► (same webhook) ──► Better Stack
     [Uptime probe] ───► Better Stack HTTP check ──► Email + Push

     *public.users é removido em D-11 após migração admin pra auth.users
```

### Recommended Project Structure (additions only)

```
backend/
├── app/
│   ├── core/
│   │   └── sentry.py          # NEW: sentry_sdk.init() + before_send scrubber
│   ├── middleware/
│   │   └── cf_access.py       # UPDATE: aplicar só em /api/admin/*
│   └── main.py                # UPDATE: importar app.core.sentry antes de tudo
frontend/
├── src/
│   ├── lib/
│   │   └── sentry.ts          # NEW: Sentry.init() com PII scrubber
│   ├── components/
│   │   └── ErrorBoundary.tsx  # NEW: wrap <App /> com Sentry.ErrorBoundary
│   └── main.tsx               # UPDATE: importar lib/sentry antes de React mount
├── vite.config.ts             # UPDATE: add @sentry/vite-plugin p/ source maps
CODEOWNERS                      # NEW: na raiz
.github/workflows/ci.yml        # (existing; ensure it's enforced via branch protection)
```

### Pattern 1: Sentry Backend Init (FastAPI + Celery + PII Scrubbing)

**What:** Single `sentry_sdk.init()` call no boot do backend. FastAPI integration é auto-enabled pela presença de `fastapi` nas deps. Mesmo para Celery.
**When to use:** No primeiro import do app — ANTES de qualquer outro middleware ou código que possa gerar exceção.

```python
# Source: https://docs.sentry.io/platforms/python/integrations/fastapi/
# + context7 /getsentry/sentry-python (2026-04-16)
# app/core/sentry.py
import os
import re
import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration
from sentry_sdk.integrations.starlette import StarletteIntegration
from sentry_sdk.integrations.celery import CeleryIntegration

# PII patterns to scrub from event body/headers (D-20 LGPD)
_PII_PATTERNS = [
    re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b"),       # CPF
    re.compile(r"\b\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}\b"), # CNPJ
    re.compile(r"\b(?:\d[ -]*?){13,19}\b"),             # Cartão
    re.compile(r"[\w\.-]+@[\w\.-]+\.\w+"),              # Email
]
_SENSITIVE_HEADERS = {
    "authorization", "cookie", "set-cookie",
    "cf-access-jwt-assertion", "x-api-key",
}
_SENSITIVE_KEYS = {"password", "senha", "token", "secret", "api_key", "cpf", "cnpj"}

def _scrub(obj):
    if isinstance(obj, dict):
        return {
            k: ("[Filtered]" if k.lower() in _SENSITIVE_KEYS else _scrub(v))
            for k, v in obj.items()
        }
    if isinstance(obj, list):
        return [_scrub(x) for x in obj]
    if isinstance(obj, str):
        s = obj
        for pat in _PII_PATTERNS:
            s = pat.sub("[REDACTED]", s)
        return s
    return obj

def before_send(event, hint):
    # Drop local dev noise
    if event.get("environment") == "local":
        return None
    # Scrub request body + headers
    if "request" in event:
        req = event["request"]
        if "headers" in req:
            req["headers"] = {
                k: ("[Filtered]" if k.lower() in _SENSITIVE_HEADERS else v)
                for k, v in req["headers"].items()
            }
        if "data" in req:
            req["data"] = _scrub(req["data"])
        if "cookies" in req:
            req["cookies"] = "[Filtered]"
    # Scrub extra / user / breadcrumbs
    if "extra" in event:
        event["extra"] = _scrub(event["extra"])
    if "user" in event and "email" in event["user"]:
        event["user"]["email"] = "[REDACTED]"
    return event

def init_sentry():
    dsn = os.environ.get("SENTRY_DSN")
    if not dsn:
        return  # local dev / CI — silent no-op
    sentry_sdk.init(
        dsn=dsn,
        environment=os.environ.get("SENTRY_ENVIRONMENT", "production"),
        # release auto-detected from SENTRY_RELEASE env or git SHA
        # [VERIFIED: Sentry Python auto-detection falls back to git HEAD SHA]
        release=os.environ.get("SENTRY_RELEASE"),
        send_default_pii=False,                # LGPD D-20
        traces_sample_rate=0.1,                # 10% perf (free tier friendly)
        profiles_sample_rate=0.0,              # off (paid)
        before_send=before_send,
        integrations=[
            StarletteIntegration(transaction_style="endpoint"),
            FastApiIntegration(transaction_style="endpoint"),
            CeleryIntegration(),               # auto if celery in deps
        ],
        ignore_errors=[
            "KeyboardInterrupt",
            # add known non-actionable exceptions here
        ],
    )
```

And wire it into `app/main.py` BEFORE imports that might raise:

```python
# app/main.py  (top of file)
from app.core.sentry import init_sentry
init_sentry()  # no-op if SENTRY_DSN unset

# ... rest of the file unchanged
```

### Pattern 2: Sentry Frontend Init (React + Vite + react-router v7)

```typescript
// Source: https://docs.sentry.io/platforms/javascript/guides/react/
// + context7 /getsentry/sentry-javascript (2026-04-16)
// frontend/src/lib/sentry.ts
import * as Sentry from "@sentry/react";
import { useEffect } from "react";
import {
  createRoutesFromChildren,
  matchRoutes,
  useLocation,
  useNavigationType,
} from "react-router";

export function initSentry() {
  const dsn = import.meta.env.VITE_SENTRY_DSN;
  if (!dsn) return; // local dev / preview — silent

  Sentry.init({
    dsn,
    environment: import.meta.env.VITE_SENTRY_ENVIRONMENT ?? "production",
    release: import.meta.env.VITE_VERCEL_GIT_COMMIT_SHA,  // Vercel auto-injects
    sendDefaultPii: false,                                 // LGPD
    tracesSampleRate: 0.1,
    replaysSessionSampleRate: 0,                           // free tier: off
    replaysOnErrorSampleRate: 0,                           // free tier: off
    integrations: [
      Sentry.reactRouterV7BrowserTracingIntegration({
        useEffect,
        useLocation,
        useNavigationType,
        createRoutesFromChildren,
        matchRoutes,
      }),
    ],
    beforeSend(event) {
      // Scrub authorization from breadcrumbs/request
      if (event.request?.headers) {
        for (const k of Object.keys(event.request.headers)) {
          if (["authorization", "cookie", "apikey"].includes(k.toLowerCase())) {
            event.request.headers[k] = "[Filtered]";
          }
        }
      }
      if (event.user?.email) event.user.email = "[REDACTED]";
      return event;
    },
  });
}
```

Wire in `main.tsx`:

```typescript
// frontend/src/main.tsx  (top of file)
import { initSentry } from "./lib/sentry";
initSentry();

// wrap App in ErrorBoundary:
// <Sentry.ErrorBoundary fallback={<ErrorFallback />}><App /></Sentry.ErrorBoundary>
```

### Pattern 3: Sentry Vite Plugin (source maps upload)

```typescript
// Source: /getsentry/sentry-javascript via context7
// vite.config.ts
import { sentryVitePlugin } from "@sentry/vite-plugin";
export default defineConfig({
  build: { sourcemap: true },   // required
  plugins: [
    react(),
    sentryVitePlugin({
      org: "cyphron",
      project: "cyphron-frontend",
      authToken: process.env.SENTRY_AUTH_TOKEN,  // Vercel env var (build-time)
      telemetry: false,
    }),
  ],
});
```

### Pattern 4: Supabase MFA Enrollment + Challenge (client-side)

```typescript
// Source: context7 /supabase/supabase-js (2026-04-16)
// Enrollment: first login after MFA enabled
async function enrollMfa() {
  const { data, error } = await supabase.auth.mfa.enroll({
    factorType: 'totp',
    friendlyName: 'Cyphron Admin',
  });
  if (error) throw error;
  // data.totp.qr_code  → render as <img> for Google Authenticator scan
  // data.totp.secret   → show for manual entry fallback
  // data.id            → factor_id to pass to verify step
  return data;
}

// Challenge + verify (step after enroll or on every login when AAL1→AAL2)
async function verifyTotp(factorId: string, code: string) {
  const { data: chall, error: cErr } = await supabase.auth.mfa.challenge({ factorId });
  if (cErr) throw cErr;
  const { data, error } = await supabase.auth.mfa.verify({
    factorId,
    challengeId: chall.id,
    code,
  });
  if (error) throw error;
  return data; // now session has AAL2
}

// Gate on current AAL (use on route guards)
async function isAal2() {
  const { data } = await supabase.auth.mfa.getAuthenticatorAssuranceLevel();
  return data?.currentLevel === 'aal2';
}
```

### Pattern 5: CF Access Path-Scoped Middleware

**Current code** (`backend/app/middleware/cf_access.py:49`) usa `EXEMPT_PATHS = {"/health"}` e valida tudo o resto.
**Mudança:** inverter a lógica — validar SÓ se request bate em `/api/admin/*`.

```python
# [VERIFIED: current middleware pattern, lines 41-95]
# Replace EXEMPT_PATHS with PROTECTED_PREFIXES
PROTECTED_PREFIXES = ("/api/admin",)

async def dispatch(self, request: Request, call_next):
    if not settings.CF_AUD_TAG:
        return await call_next(request)
    # Only enforce on admin paths (D-23)
    if not request.url.path.startswith(PROTECTED_PREFIXES):
        return await call_next(request)
    # ... rest of validation logic unchanged
```

CF Access application config (via Cloudflare dashboard → Zero Trust → Access → Applications):
- **Type:** Self-hosted
- **Application domain:** `api.cyphronsec.com`
- **Path:** `/api/admin/*` [CITED: https://developers.cloudflare.com/cloudflare-one/access-controls/policies/app-paths/ — wildcard `/api/admin/*` covers all subpaths but NOT `/api/admin` itself; add second path rule `/api/admin` exact if needed]
- **Identity providers:** Google OAuth (henrique@cyphron.com) + One-time PIN fallback [CITED: CF docs 2026]
- **Policy:** Allow include `emails: henrique@cyphron.com`

### Pattern 6: CORS Strict + Preflight

```python
# app/main.py (replaces current permissive list at lines 92-104)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://cyphronsec.com",
        "https://www.cyphronsec.com",
        # D-28: NO *.vercel.app fallback in production
    ] if _is_prod else [
        "http://localhost:5173",
        "http://localhost:5175",
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Accept", "Cookie", "Authorization"],
    max_age=600,  # cache preflight 10min
)
```

Also update `_ALLOWED_CORS_ORIGINS` (lines 34-40) used by the manual CORS-injection in `_cors_headers_for` for the generic exception handler — keep in sync.

### Pattern 7: Rate Limit Diferenciado (SlowAPI + Upstash)

```python
# app/limiter.py — adicionar storage_uri
# Source: context7 /laurents/slowapi (2026-04-16)
from slowapi import Limiter
from app.config import settings

limiter = Limiter(
    key_func=_get_real_ip,
    storage_uri=settings.REDIS_URL,  # upstash://... already in env
    default_limits=[],  # per-endpoint only
    swallow_errors=True,  # fallback to memory if redis blips
)
```

```python
# app/api/auth.py:28 — D-27 cliente 7/15min
@router.post("/login", response_model=LoginResponse)
@limiter.limit("7/15minutes")
async def login(...): ...
```

```python
# app/api/admin_auth.py (NEW or adjusted existing admin login)
# D-27 admin 5/15min
@router.post("/login")
@limiter.limit("5/15minutes")
async def admin_login(...): ...
```

Key note: `_get_real_ip` [VERIFIED: `backend/app/limiter.py:8-24`] já trata `CF-Connecting-IP` vs `get_remote_address`. Após path-scoping CF Access, rotas cliente NÃO têm `Cf-Access-Jwt-Assertion`, então cairão em `get_remote_address()` que vem do Fly proxy com `--proxy-headers`. Validar que Fly envia IP real do cliente via `Fly-Client-IP` ou `X-Forwarded-For`; se não, trocar `_get_real_ip` pra aceitar `CF-Connecting-IP` também pra rotas não-admin.

### Pattern 8: Supabase JWT Validation (Python backend para admin)

```python
# app/middleware/supabase_auth.py (NEW)
# Source: https://supabase.com/docs/guides/auth/signing-keys
# [VERIFIED: ES256 é o default em projects criados 2026+; JWKS em .well-known endpoint]
import jwt
from jwt import PyJWKClient
from app.config import settings

_jwks_client = PyJWKClient(
    f"{settings.SUPABASE_URL}/auth/v1/.well-known/jwks.json",
    cache_keys=True,
    lifespan=600,  # 10min cache (Supabase edge cache is 10min)
)

def verify_supabase_jwt(token: str) -> dict:
    signing_key = _jwks_client.get_signing_key_from_jwt(token)
    payload = jwt.decode(
        token,
        signing_key.key,
        algorithms=["ES256", "RS256", "HS256"],  # accept legacy HS256 during transition
        audience="authenticated",
        options={"require": ["exp", "sub"]},
    )
    return payload

# Use em deps.py pra admin routes:
def require_admin_aal2(authorization: str = Header(...)):
    token = authorization.removeprefix("Bearer ").strip()
    payload = verify_supabase_jwt(token)
    if payload.get("aal") != "aal2":
        raise HTTPException(403, "MFA required (AAL2)")
    if payload.get("email") not in settings.ADMIN_EMAILS:
        raise HTTPException(403, "Not an admin")
    return payload
```

### Pattern 9: Auth Migration (bcrypt → Supabase auth.users)

[CITED: https://supabase.com/docs/reference/python/auth-admin-generatelink + community discussions]

Estratégia recomendada para Henrique (único operador):

1. Via `supabase.auth.admin.createUser({ email, password, email_confirm: true })` com senha temporária aleatória (Admin API Python `supabase.auth.admin.create_user`) — **não tenta migrar bcrypt hash**, o custo é Henrique fazer 1 reset.
2. Disparar email via `supabase.auth.admin.generateLink({ type: 'recovery', email })` — link de reset.
3. Henrique clica, define nova senha, vira dono da conta em `auth.users`.
4. No primeiro login pós-reset, frontend detecta AAL1 + enrolled factors=0 → força enrollment MFA (Pattern 4).
5. `public.users` row de henrique marcada `is_active=False` ou tabela dropada via migration após validação (D-11).

Why not migrate bcrypt hash? Supabase Support permite via dump direto [CITED], mas o processo é manual e assíncrono. Para 1 usuário admin, reset é trivial e evita complicação.

### Anti-Patterns to Avoid

- **Sentry sem `before_send`:** vaza Authorization, cookies, user emails direto pra SaaS terceiro. Proibido por D-20 LGPD.
- **CF Access protegendo tudo (como antes):** quebra rotas cliente e auth — já foi o bug que removeu `CF_AUD_TAG` em Phase 17. Path-scoping é mandatório.
- **Rate limit global sem storage compartilhado:** com 2 workers Uvicorn em cada Fly machine, limitador em memória não compartilha contador → limites efetivos de 4x/15min vazam. `storage_uri=redis://` resolve.
- **CORS com `allow_origins=["*"]`:** incompatível com `allow_credentials=True` (bloqueado pelo browser) e viola D-28. Allowlist explícita obrigatória.
- **MFA enforcement só no frontend:** cliente malicioso passa AAL1 token ao backend direto. Validar `aal='aal2'` no backend em `require_admin_aal2`.
- **Cópia de `email_alerts_enabled`:** a coluna não existe no DB. Qualquer novo código que referencie perpetua o bug de produção atual.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| PII scrubbing | Regex bespoke em middleware custom | Sentry `before_send` hook | Integra na pipeline SDK nativo; não vaza se alguém chamar `capture_exception` direto |
| TOTP enrollment | pyotp + QR code custom | `supabase.auth.mfa.enroll()` | Supabase armazena factor + gera QR; um endpoint, zero cripto custom |
| JWT validation (Supabase) | `jwt.decode` com HS256 secret hardcoded | `PyJWKClient` fetch de JWKS | Rotação automática de keys, ES256 default, sem secret shipado no backend |
| Rate limit storage | Dict em memória | SlowAPI `storage_uri=redis://` | Compartilha entre réplicas Fly, sobrevive a restart |
| Uptime monitor | Script cron curlando `/health` | Better Stack HTTP monitor | Alertas multi-canal, status page grátis, SLA tracking |
| Source map upload | `curl` pra Sentry API no CI | `@sentry/vite-plugin` | Auto-detect sourcemaps, auto-release, zero script custom |
| MFA route guard | `if (!session.aal2) redirect` manual | Supabase `getAuthenticatorAssuranceLevel()` + RLS policy com `auth.jwt()->>'aal' = 'aal2'` | RLS backup caso frontend seja bypassado |
| Secret rotation automation | Script Python com dual-key window | `flyctl secrets set` + runbook manual | Para 9 secrets + 1 operador, automação complica mais do que ajuda (deferred pós-MVP) |

**Key insight:** Sentry, Supabase, Better Stack e Cloudflare já implementaram esses problemas melhor do que conseguiríamos em dias de trabalho. Aceitar cada SaaS como "caixa preta correta" e só integrar.

## Runtime State Inventory

Fase 18 é principalmente **adição** (Sentry, Better Stack, MFA, CF Access reativação), mas contém **auth migration + schema cleanup** que tocam runtime state. Inventário:

| Category | Items Found | Action Required |
|----------|-------------|------------------|
| Stored data | `public.users` table (1 row: henrique@cyphron.com com bcrypt hash); `public.sessions` table com sessions ativas da dual-auth; coluna `email_alerts_enabled` e `email_report_enabled` já **dropadas** em migration 009 | Criar user em `auth.users` via Admin API (D-08); invalidar todas sessões `public.sessions` quando migrar; fallback drop `public.users` (D-11) |
| Live service config | CF Access Application "Cyphron Admin" (removida na Phase 17), precisa recriar com path-scope `/api/admin/*`; Google OAuth no CF Zero Trust (se não existe, provisionar); Supabase Project Settings → Authentication → MFA TOTP (habilitar) | Provisionamento manual via dashboards (documentar no runbook) |
| OS-registered state | Nada aplicável (Fly machines, não Windows tasks/systemd/launchd) | None — validado por inspeção `fly.toml` |
| Secrets/env vars | `CF_AUD_TAG` (removido em Phase 17, precisa re-set); `CF_TEAM_DOMAIN` idem; `SENTRY_DSN` (backend, novo); `SENTRY_ENVIRONMENT` (novo); `SENTRY_AUTH_TOKEN` (Vercel build-time, novo); `VITE_SENTRY_DSN` (Vercel runtime, novo); `BETTER_STACK_WEBHOOK_URL` (se usar webhook Sentry→BS); `ADMIN_EMAILS` (CSV em backend, novo) | `flyctl secrets set ...` + Vercel dashboard; documentar no guia env vars |
| Build artifacts / installed packages | `pwdlib[bcrypt]` em `requirements.txt` — remoção deixa image slimmer; nenhum binário compilado | Após D-09 aplicado, próximo `flyctl deploy` rebuilda sem bcrypt |

**Bug latente que é state (!):** `schemas/client.py`, `services/client_service.py:19-26`, `services/alert_email_service.py:151`, `services/monitor_service.py:229`, `api/clients.py:144` — esses são **runtime code that breaks SELECTs** contra a DB atual (log confirma 500 em `/api/admin/clients/`). Não é "cleanup pendente", é "bug ativo".

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Fly CLI (`flyctl`) | Secret rotation, deploys | Presumed ✓ (Phase 17 live) | — | Use Fly dashboard |
| Vercel CLI | Env var rotation | Presumed ✓ | — | Use Vercel dashboard |
| Supabase CLI | Migration rodar local (opcional) | ✓ (via `supabase` pip or npm) | — | Aplicar migration via Alembic direto |
| Sentry account (Developer free) | Sentry projects + DSN | ✗ (não provisionado ainda) | — | Não há — criar conta grátis em sentry.io |
| Better Stack account (free) | Uptime + webhook | ✗ (não provisionado ainda) | — | Não há — criar conta grátis em betterstack.com |
| Cloudflare Zero Trust (CF Access) | JWT validation admin | ✓ (Phase 17 usou — removeram CF_AUD_TAG mas account existe) | free 50 users | Emergência: remover middleware e proteger via WAF rule restritiva por IP |
| Supabase MFA habilitado | Admin second factor | ✗ (não habilitado no project prod) | — | Não há — habilitar em Project Settings |
| Upstash Redis | SlowAPI storage + Celery broker | ✓ (Phase 16 live) | — | SlowAPI swallow_errors=True cai em memory |
| Google Authenticator / Authy / 1Password | Admin scan do QR | ✓ (Henrique tem celular) | — | Backup codes Supabase auto-geram |

**Missing dependencies with no fallback:**
- Sentry account + projects (backend + frontend) — criação manual obrigatória
- Better Stack account + monitors + webhook — criação manual obrigatória
- Supabase MFA enabled — toggle manual no dashboard

**Missing dependencies with fallback:**
- Nenhum crítico — tudo tem path viável ou é bloqueante explícito.

## Common Pitfalls

### Pitfall 1: `auto_start_machines` NÃO acorda Celery worker via Redis

**What goes wrong:** Você assume que configurar `auto_stop_machines=true` + `auto_start_machines=true` para o processo `worker` faz Fly acordar a machine quando Celery task é enfileirada em Upstash.
**Why it happens:** [VERIFIED: https://fly.io/docs/launch/autostop-autostart/ + community.fly.io/t/20878 2026-04-16] Fly Proxy só dispara auto-start em **HTTP requests**; Celery workers consomem Redis (não HTTP), então nunca recebem sinal de wake. Docs: *"Requests to apps without services configured on your private network don't get routed through Fly Proxy and so Machines can't be automatically stopped or started by Fly Proxy."*
**How to avoid:** Mantenha `auto_stop_machines='off'` e `min_machines_running=1` (já está no fly.toml atual, lines 28-31 — mas só aplicam ao `web`). Para worker + beat: **manter sempre ligado**. Validar em `fly.toml` que os blocos `[[vm]]` de `worker` e `beat` não têm auto_stop=true.
**Warning signs:** Monitores atrasados (tasks presas no Redis), relatórios mensais não gerados dia 1, alertas não disparam.

### Pitfall 2: `sqlalchemy.UndefinedColumnError` em produção HOJE

**What goes wrong:** `/api/admin/clients/` retorna 500 pra qualquer chamada (log 2026-04-16 20:05:19Z).
**Why it happens:** Migration 009 dropou `email_alerts_enabled` / `email_report_enabled` mas o CÓDIGO que ainda lê essas colunas via SQLAlchemy (`schemas/client.py`, `services/*.py`) continua enviando SELECT com elas. [VERIFIED: `backend/fly-logs.txt:91-95`]
**How to avoid:** Fix é D-02. Alinhar `schemas/client.py` (remove `email_alerts_enabled` e `email_report_enabled`; trocar por `email_notifications_enabled`) + todos os 7 arquivos listados em D-02.
**Warning signs:** `GET /api/admin/clients/` → 500; toasts "Erro ao carregar clientes" no painel admin.

### Pitfall 3: CF Access quebrando rotas cliente

**What goes wrong:** Você reativa `CF_AUD_TAG` sem path-scoping. Resultado: `/api/auth/login` (cliente) passa a exigir CF Access JWT, Supabase signInWithPassword falha com 403 "Missing CF Access token".
**Why it happens:** Middleware atual (`cf_access.py:49`) valida tudo exceto `/health`. A path-scoping inversion é a correção.
**How to avoid:** Implementar Pattern 5 — mudar `EXEMPT_PATHS` para `PROTECTED_PREFIXES = ("/api/admin",)`. Adicionar teste unitário confirmando que `/api/auth/login` passa sem JWT CF quando `CF_AUD_TAG` set.
**Warning signs:** Cliente relatando "não consigo logar", 403 em auth routes pós-deploy.

### Pitfall 4: CORS `allow_credentials=True` com wildcard

**What goes wrong:** Browser bloqueia request com `CORS error: cannot use credentials with wildcard origin`.
**Why it happens:** Spec CORS proíbe `Access-Control-Allow-Origin: *` junto com `Allow-Credentials: true`. FastAPI não avisa, só não funciona.
**How to avoid:** Sempre explicitar lista de origens. Nunca usar `["*"]`.
**Warning signs:** Login cliente funciona em curl mas falha no browser com erro CORS em DevTools.

### Pitfall 5: Sentry capturando senhas em validation errors

**What goes wrong:** Pydantic `ValidationError` no login inclui `password=...` no `ctx.input` — Sentry envia plaintext pra SaaS.
**Why it happens:** `send_default_pii=False` não cobre dados de request body parseado por FastAPI — precisa `before_send` pra raspar.
**How to avoid:** Pattern 1 `_scrub` function com `_SENSITIVE_KEYS`. Testar provocando Pydantic error e verificando no Sentry UI que `password` aparece como `[Filtered]`.
**Warning signs:** Auditoria LGPD aponta vazamento de senha em log Sentry.

### Pitfall 6: Source maps sem auth token → stack traces ilegíveis

**What goes wrong:** Sentry mostra `main-a3f5b2c.js:1:4523` em vez de `ClientLoginPage.tsx:35`.
**Why it happens:** `@sentry/vite-plugin` precisa `SENTRY_AUTH_TOKEN` no ambiente de build (Vercel); sem ele, sourcemaps não uploadam.
**How to avoid:** Criar `SENTRY_AUTH_TOKEN` em Vercel → Project Settings → Environment Variables → Production. [VERIFIED: /getsentry/sentry-javascript via context7]
**Warning signs:** Sentry React issues mostrando arquivos minified, não conseguindo debugar.

### Pitfall 7: JWKS cache stale após key rotation

**What goes wrong:** Supabase rotaciona signing key (automático em algum momento) → backend rejeita tokens válidos por ~20min porque cache JWKS tem key antiga.
**Why it happens:** [CITED: https://supabase.com/docs/guides/auth/signing-keys] *"The JWKS endpoint caches for 10 minutes at edge servers plus an additional 10 minutes in client libraries."*
**How to avoid:** Usar `PyJWKClient(lifespan=600)` + fallback try/catch que faz refetch em caso de `InvalidSignatureError`. Pattern segue o modelo já em `cf_access.py` (linhas 73-90) — "try cached, if fail, refresh once, retry".
**Warning signs:** Spike de 401 em `/api/admin/*` que some após ~20min.

### Pitfall 8: MFA resetPasswordForEmail bloqueia update (AAL2 gotcha)

**What goes wrong:** Admin esquece senha → pede reset → link chega → tentar atualizar senha dá erro "AAL2 required".
**Why it happens:** [CITED: github.com/supabase/auth/issues/2091] Supabase Auth adicionou regra que `updateUser({ password })` requer AAL2 se MFA enrolled — mas reset-flow volta AAL1 por definição, deadlock.
**How to avoid:** Estratégia: admin precisa **backup codes Supabase** (gerados no enrollment) OU operador root usar `supabase.auth.admin.updateUserById` (Admin API, bypass AAL). Documentar no runbook: "se perder MFA, use Supabase dashboard para reset — é operação de emergência".
**Warning signs:** Henrique reporta "travei na senha, MFA exige AAL2 mas reset dá AAL1".

### Pitfall 9: Upstash Redis URL format (rediss:// vs redis://)

**What goes wrong:** SlowAPI `storage_uri=redis://...` com Upstash falha com TLS error.
**Why it happens:** [ASSUMED: baseado em memória de produção] Upstash exige TLS — URL deve ser `rediss://` (duplo s). Fly secrets podem estar com um format ou outro.
**How to avoid:** Validar `REDIS_URL` em Fly secrets: `flyctl secrets list` confirm scheme. Se `redis://`, trocar pra `rediss://`.
**Warning signs:** Logs backend `ConnectionError: wrong_version_number` ou `SSL error`.

### Pitfall 10: Better Stack webhook Sentry não tem integração "Sentry" oficial

**What goes wrong:** Você procura "Sentry" na lista de integrations Better Stack → não existe.
**Why it happens:** [VERIFIED: betterstack.com/docs/uptime/incoming-webhooks/ 2026-04-16] Better Stack tem **incoming webhook genérico**, não plugin específico do Sentry. Sentry lado tem integração Generic Webhook.
**How to avoid:** (1) Better Stack → Integrations → Importing data → Incoming webhook → copiar URL. (2) Sentry → Project Settings → Integrations → Legacy Integrations → Webhooks → adicionar URL. (3) No Better Stack, configurar Incident Creation Rules por JSON key (ex: `event.project.slug == 'cyphron-backend'` vira incidente).
**Warning signs:** Sentry dispara mas Better Stack fica mudo; email não chega.

## Code Examples

### Fix schema cleanup (D-02) — minimum diff

```python
# backend/app/schemas/client.py (lines 30-53)
# BEFORE:
#   email_alerts_enabled: bool = False
#   email_report_enabled: bool = False
# AFTER:
class ClientCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    email: EmailStr
    domains: list[DomainCreate] = Field(default=[], max_length=50)
    endpoints: list[EndpointCreate] = Field(default=[], max_length=100)
    email_notifications_enabled: bool = False          # consolidated
    cloudflare_token: str | None = Field(default=None, max_length=1024)

class ClientResponse(BaseModel):
    id: int
    name: str
    email: str
    email_notifications_enabled: bool = False          # consolidated
    # ... rest unchanged

class ClientListResponse(BaseModel):
    id: int
    name: str
    email: str
    email_notifications_enabled: bool = False          # consolidated
    # ... rest unchanged
```

Mirror mudança em `services/client_service.py:19-26`, `services/alert_email_service.py:151` (`if not client.email_notifications_enabled`), `services/monitor_service.py:229`, `api/clients.py:144`, `monitors/report_generator.py:174`, `api/reports.py:101, 358`.

### Probe rate limit 429 (HARD-01 validation)

```bash
# 6 attempts with wrong password → expect 429 on the 6th
for i in $(seq 1 6); do
  curl -i -X POST https://api.cyphronsec.com/api/auth/login \
    -H 'Content-Type: application/json' \
    -d '{"email":"test@example.com","password":"wrong"}' \
    2>/dev/null | head -1
done
# Expected: 401,401,401,401,401,401,401,429  (7/15min = D-27 cliente)
```

### Trigger Sentry test error (OBS-01 validation)

```bash
# Option A: curl endpoint that raises (add a /debug/sentry-test route guarded by env=staging)
curl https://api.cyphronsec.com/api/debug/sentry-test
# Check Sentry UI: issue appears within 30s with stack trace

# Option B: provoke real error — malformed JSON
curl -X POST https://api.cyphronsec.com/api/auth/login -H 'Content-Type: application/json' -d 'not-json'
# Pydantic ValidationError → Sentry capture
```

### Trigger Better Stack uptime alert (OBS-03 validation)

```bash
# Stop the backend briefly
flyctl scale count web=0 -a cyphron-backend
# Wait 3min (Better Stack free tier check interval)
# Better Stack should fire email + push
# Restore:
flyctl scale count web=1 -a cyphron-backend
```

### CORS probe (HARD-02 validation)

```bash
# Good origin — should succeed
curl -i -X OPTIONS https://api.cyphronsec.com/api/auth/login \
  -H 'Origin: https://cyphronsec.com' \
  -H 'Access-Control-Request-Method: POST'
# Expected: 200 with Access-Control-Allow-Origin: https://cyphronsec.com

# Bad origin — should fail
curl -i -X OPTIONS https://api.cyphronsec.com/api/auth/login \
  -H 'Origin: https://evil.com' \
  -H 'Access-Control-Request-Method: POST'
# Expected: no Access-Control-Allow-Origin header → browser blocks
```

### Probe CF Access path-scoping

```bash
# /health should pass (exempt)
curl -i https://api.cyphronsec.com/health
# Expected: 200

# /api/client/* should pass (no CF Access)
curl -i https://api.cyphronsec.com/api/auth/login -X POST -H 'Content-Type: application/json' -d '{"email":"x","password":"y"}'
# Expected: 401 (auth fail, not 403 CF)

# /api/admin/* should fail without CF JWT
curl -i https://api.cyphronsec.com/api/admin/clients/
# Expected: 403 "Missing CF Access token"
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Sentry JS tracesSampleRate 1.0 default | 0.1 para free tier + dinâmico via `tracesSampler` | 2024+ [CITED: sentry docs] | Evita estourar 10k perf events free tier |
| Sentry auto session replay | Opt-in com `replaysSessionSampleRate` | SDK v7+ [CITED] | Free tier: deixar em 0 (deferred pós-MVP) |
| Supabase HS256 symmetric JWT | ES256 JWKS asymmetric | Supabase 2025 migration [CITED: supabase.com/docs/guides/auth/signing-keys] | Usar `PyJWKClient` em vez de `JWT_SECRET` hardcoded |
| Cloudflare Access "protect whole hostname" | Path-scoped Applications (Application Paths) | Generally available [CITED: developers.cloudflare.com 2026] | Permite CF Access só em admin sem quebrar cliente |
| Fly.io auto-start via Redis events | Manual always-on para Celery | Limitação permanente [VERIFIED: 2026 community docs] | Worker/beat precisam `auto_stop_machines='off'` |
| Bcrypt password custom via pwdlib | Supabase Auth managed | Project decision D-07 | Remove 100+ linhas de código de auth custom |

**Deprecated/outdated:**
- `email_alerts_enabled` + `email_report_enabled` campos: substituídos por `email_notifications_enabled` (migration 009, 2026-03-30). Qualquer código ainda os referenciando é bug.
- CF Access allowlist por hostname inteiro: substituído por path-scoping (D-23).
- SlowAPI sem `storage_uri`: em memória, não compartilha entre workers — só ok em dev.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | GitHub Sentry "Generic Webhook" integration continua disponível em 2026 | Pitfall 10 | Baixo — fallback é Sentry Alerts → email → BS incoming webhook |
| A2 | Upstash Redis URL no Fly secret já usa TLS (`rediss://`) | Pitfall 9 | Médio — se estiver `redis://`, rate limit cai silenciosamente em memory |
| A3 | Supabase project de produção criado em Phase 16 já está em ES256 (não HS256 legacy) | Pattern 8 | Baixo — aceitamos HS256 em algorithms fallback |
| A4 | Sentry free Developer tier hoje é 5k erros + 10k perf events/mês | D-16 ref | Baixo — confirmar em sentry.io pricing antes de decidir sampling rates |
| A5 | Better Stack incoming webhook não requer auth header especial | Pattern alertas | Baixo — se requerer token, Sentry Generic Webhook suporta header custom |
| A6 | Henrique tem 1 conta só em `public.users` (não há outros admins) | D-08 migration path | Baixo — se houver mais, repetir para cada; verificar com SELECT antes |
| A7 | Fly.io `[env] BACKEND_URL` string "https://cyphron-backend.fly.dev" vs "https://api.cyphronsec.com" afeta `_is_prod` check em main.py:78 | Pattern 1 | Baixo — ajustar pattern ou usar env var dedicada `ENVIRONMENT` |
| A8 | `react-router` v7 no projeto (confirmado em package.json "react-router: ^7.13.1") suporta `reactRouterV7BrowserTracingIntegration` | Pattern 2 | Baixo — docs confirmam suporte v7; se API renomear, cair pra `browserTracingIntegration` simples |
| A9 | Cloudflare Access application existente (Phase 6/17) pode ser recriada com mesmo TEAM_DOMAIN | Pattern 5 | Baixo — só reconfig UI |
| A10 | Admin email `henrique@cyphron.com` é válido em `auth.users` (não foi já migrado acidentalmente) | D-08 | Médio — se já existir, pular createUser e ir pra reset direto. Validar com `supabase.auth.admin.listUsers()` antes. |

## Open Questions

1. **Qual é o ADMIN_EMAILS format?**
   - What we know: precisamos distinguir "admin" de "cliente" no backend. Frontend confia em `/admin/*` route mas backend precisa validar.
   - What's unclear: CSV em env var? Lookup em tabela? Claim no JWT Supabase user_metadata?
   - Recommendation: Env var `ADMIN_EMAILS=henrique@cyphron.com` simples + check no `require_admin_aal2`. Fase futura: migrar pra `user_metadata.role='admin'` via Admin API.

2. **Should we use Sentry "Generic Webhook" ou "Alert Rule"?**
   - What we know: ambos suportam Better Stack; Alert Rule permite filtros (só erros críticos disparam BS).
   - What's unclear: granularidade desejada pela Henrique.
   - Recommendation: Alert Rule filtrado por `level:error and environment:production` — evita flood de warnings de dev no BS.

3. **Migration rollback para `email_alerts_enabled`?**
   - What we know: Migration 009 já tem `downgrade()` (recria colunas, copia back). Código limpo não consegue rollback (novas rows não têm os flags antigos).
   - What's unclear: Henrique precisa de plano de rollback se algo quebrar?
   - Recommendation: NÃO rollback de migration 009. Rollback é via hotfix (git revert deploy) do código, não do schema. Documentar.

4. **Better Stack monitor checks — intervalo 1min ou 3min?**
   - What we know: Free tier docs dizem "3-minute checks" [VERIFIED: betterstack.com/pricing]; alguns confirmam 1min em old plan.
   - What's unclear: exato intervalo do free tier atual.
   - Recommendation: configurar com `interval: 180s` (3min) no dashboard; monitorar se alerta chega em prazo aceitável. Se quiser 1min, upgrade ou mover pra UptimeRobot paralelo.

5. **CF Access "emergency PIN" — qual email recebe?**
   - What we know: Henrique tem henrique@cyphron.com (Google OAuth principal).
   - What's unclear: se Google Workspace cair, PIN vai pro mesmo email (inacessível)?
   - Recommendation: adicionar 2º email pessoal (Gmail) como fallback PIN recipient no CF Access policy. Documentar em runbook.

## Validation Architecture

Nyquist é obrigatório (`.planning/config.json` → `nyquist_validation: true`).

### Test Framework

| Property | Value |
|----------|-------|
| Framework (backend) | `pytest` + `pytest-asyncio` [VERIFIED: backend/pyproject.toml] |
| Framework (frontend) | **nenhum instalado** — Wave 0 gap (adicionar `vitest` + `@testing-library/react`) |
| Config file (backend) | `backend/pyproject.toml` [tool.pytest.ini_options] |
| Config file (frontend) | — (Wave 0) |
| Quick run command (backend) | `cd backend && pytest tests/test_auth.py -x --timeout=30` |
| Quick run command (frontend) | `cd frontend && npm run lint && npm run build` (no unit test runner yet) |
| Full suite command | `cd backend && pytest -x --timeout=30 && cd ../frontend && npm run build` |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| OBS-01 | Backend exception → Sentry issue com stack trace, request, env tag | integration + manual | `pytest backend/tests/test_sentry_init.py -x` (unit: init does not crash); manual: trigger via `/debug/sentry-test` curl e verificar Sentry UI | ❌ Wave 0 |
| OBS-02 | Frontend error → Sentry com component tree + release SHA | manual (browser) | DevTools → provocar erro em componente, checar Sentry UI | ❌ Wave 0 (no frontend test suite) |
| OBS-03 | Better Stack alerta quando `/health` cai | manual + curl | `flyctl scale count web=0 && sleep 180 && check BS dashboard`; restore | ❌ manual only |
| OBS-04 | Better Stack alerta quando `cyphronsec.com` cai | manual | Vercel pause deployment OR modify landing page to return 500; wait 3min | ❌ manual only |
| HARD-01 | Rate limit 5/15min admin, 7/15min cliente | integration | `pytest backend/tests/test_rate_limit.py::test_client_login_limit` + `::test_admin_login_limit` | ❌ Wave 0 |
| HARD-02 | CORS rejeita origem não-allowlist | integration | `pytest backend/tests/test_cors_strict.py::test_evil_origin_rejected` | ❌ Wave 0 |
| HARD-03 | Nenhum secret em `.env` commitado, todos em fly/vercel | manual grep + pytest | `pytest backend/tests/test_security_audit.py::test_no_secrets_in_repo`; `git log -p | grep -E '(SECRET\|DSN\|TOKEN)='` | ✅ parcial (test_security_audit.py existe) |
| HARD-04 | Stripe live keys configuradas como placeholders em Fly secrets | manual | `flyctl secrets list -a cyphron-backend \| grep STRIPE` | ❌ manual only |

**Acceptance auxiliar (user_journey 10 steps):**

| Step | Validation | Automated? |
|------|-----------|------------|
| 1. Landing carrega <3s | Lighthouse CI or curl + timing | ❌ manual browser |
| 2. Form contato envia | `curl -X POST cyphronsec.com/api/lead ...` + DB check | ✅ possível via pytest |
| 3. Admin login + MFA | Playwright script (fase 19) | ❌ Wave 0 |
| 4. Cliente ativa | curl POST `/api/auth/activate` com token válido | ✅ possível |
| 5. Cliente login Supabase | browser DevTools manual | ❌ manual |
| 6. Monitores rodam | Celery logs + DB check em `monitor_results` | ✅ pytest existente |
| 7. Alerta dispara | provocar condição + check `email_logs` table | ✅ possível |
| 8. Relatório mensal | manually trigger Celery task, check PDF em `reports` table | ✅ pytest existente |
| 9. Dogfooding | visual check dashboard com real data | ❌ manual |
| 10. Logout | Supabase signOut + redirect | ❌ manual |

### Sampling Rate

- **Per task commit (backend):** `pytest backend/tests/test_<relevant>.py -x --timeout=30` (≤30s)
- **Per task commit (frontend):** `cd frontend && npm run build` (lint + tsc + vite build, ~90s)
- **Per wave merge:** `cd backend && pytest -x --timeout=30 && cd ../frontend && npm run build` (~5min)
- **Phase gate:** full suite green + manual smoke tests 1-10 da user journey + Sentry/BS dashboards mostrando dados reais de teste

### Wave 0 Gaps

- [ ] `backend/tests/test_sentry_init.py` — smoke test que `init_sentry()` não crasha sem `SENTRY_DSN` e com DSN falso
- [ ] `backend/tests/test_rate_limit.py` — per-endpoint verification (POST /api/auth/login 8x → expect 429; /api/admin/login 6x → 429)
- [ ] `backend/tests/test_cors_strict.py` — OPTIONS preflight com origem boa/ruim
- [ ] `backend/tests/test_cf_access_path_scope.py` — unit test middleware: `/health` pass, `/api/client/*` pass, `/api/admin/*` 403 sem JWT
- [ ] `backend/tests/test_supabase_jwt_validation.py` — unit test PyJWKClient valida token ES256 válido, rejeita assinatura inválida
- [ ] `backend/tests/test_schema_cleanup_regression.py` — `GET /api/admin/clients/` retorna 200 (regressão D-02)
- [ ] Frontend framework: `npm install -D vitest @testing-library/react jsdom` + `vitest.config.ts` (Wave 0 before any frontend tests can exist — deferred se fase 19 cobre via Playwright)

## Security Domain

Security enforcement aplicável — fase é quase inteiramente sobre segurança.

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | **yes** | Supabase Auth (bcrypt managed) + MFA TOTP (Supabase native) |
| V3 Session Management | **yes** | Supabase JWT com aal claim; backend valida via JWKS |
| V4 Access Control | **yes** | CF Access path-scoped + backend `require_admin_aal2` dep + Supabase RLS |
| V5 Input Validation | **yes** | Pydantic schemas (já em uso); estender pra MFA factor_id/code |
| V6 Cryptography | **yes** | ES256 JWT (Supabase), bcrypt (Supabase managed); **nunca hand-roll** |
| V7 Error Handling & Logging | **yes** | Sentry `before_send` PII scrubber + generic 500 handler já existente |
| V9 Communications | **yes** | CORS strict (D-28), HTTPS forced via Fly `force_https=true` |
| V10 Malicious Code | **n/a** | (Supply chain: Snyk/Dependabot está fora do escopo da fase) |
| V14 Config | **yes** | Secrets em Fly/Vercel (D-29 rotation runbook); nothing em `.env` commit |

### Known Threat Patterns for Cyphron stack

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Credential stuffing em `/api/auth/login` | Spoofing | Rate limit 7/15min + Supabase password security (HIBP check) |
| Admin login brute force | Spoofing | Rate limit 5/15min + MFA AAL2 obrigatório + CF Access JWT |
| CSRF em `/api/admin/*` | Tampering | CF Access (cross-origin impossível sem token) + Supabase JWT em Authorization header (não cookie) — CSRF mitigated by design |
| PII vazamento em logs Sentry | Information Disclosure | `before_send` scrubber (D-20) + `send_default_pii=False` |
| Session hijacking | Spoofing | JWT short-lived Supabase (1h default) + refresh tokens rotating |
| CORS bypass | Tampering | Allowlist estrita + `allow_credentials=True` (browser enforces) |
| DoS via request flood | Denial of Service | Cloudflare WAF (pre-existing) + SlowAPI rate limit (HARD-01) |
| Exposed secrets em git | Info Disclosure | `test_security_audit.py` scanner + gitignore + Fly/Vercel secrets (HARD-03) |
| JWT replay após logout | Spoofing | `auth.signOut()` invalida refresh token Supabase; access token expira naturalmente |
| SQL Injection | Tampering | SQLAlchemy ORM parametriza; Pydantic valida inputs |

## Project Constraints (from CLAUDE.md)

`CLAUDE.md` não encontrado na raiz do projeto. Não há constraints project-wide adicionais além das já codificadas em `.planning/` (PROJECT.md, REQUIREMENTS.md, CONTEXT.md) e memórias do usuário (projeto_*, feedback_*).

**User memories que afetam plans de Fase 18:**
- `feedback_language.md` — communicacao pt-BR (aplicado)
- `feedback_security_review.md` — revisar segurança em cada fase + auditoria final (Fase 19 cobrirá full audit)
- `feedback_token_efficiency.md` — executor tight no uso de tokens (planner deve preferir planos concisos)
- `feedback_overwhelm_pace.md` — um passo por vez na execução (orchestrator obedece, não é research)
- `project_startup.md` — backend 8080 local, docker compose, frontend vite
- `project_operators.md` — único operador é Henrique (confirma D-08 migration path)
- `project_cloudflare_narrative.md` — gap: CF nunca testada em real → D-06 dogfooding resolve

## Sources

### Primary (HIGH confidence)
- Context7 `/getsentry/sentry-python` — init, before_send, integrations FastAPI/Celery/Starlette (fetched 2026-04-16)
- Context7 `/getsentry/sentry-javascript` — init, reactRouterV7, ErrorBoundary, Vite plugin (fetched 2026-04-16)
- Context7 `/supabase/supabase-js` v2.58.0 — mfa.enroll, mfa.challenge, mfa.verify, getAuthenticatorAssuranceLevel, admin.createUser (fetched 2026-04-16)
- Context7 `/laurents/slowapi` — storage_uri Redis, custom key_func, per-endpoint decorator, key_style (fetched 2026-04-16)
- https://docs.sentry.io/platforms/python/integrations/fastapi/ — FastAPI init canônica + failed_request_status_codes (2026-04-16)
- https://supabase.com/docs/guides/auth/signing-keys — ES256 JWKS, key rotation, cache 10min (2026-04-16)
- https://supabase.com/docs/guides/auth/auth-mfa — TOTP, AAL1/AAL2, RLS enforcement (2026-04-16)
- https://developers.cloudflare.com/cloudflare-one/access-controls/policies/app-paths/ — path-scoped Application, wildcard semantics (2026-04-16)
- https://fly.io/docs/launch/autostop-autostart/ — limitação "HTTP-only" do auto-start (2026-04-16)
- https://betterstack.com/docs/uptime/incoming-webhooks/ — webhook URL config (2026-04-16)

### Secondary (MEDIUM confidence)
- https://community.fly.io/t/configuring-fly-toml-to-auto-start-stop-celery-workers/20878 — Fly staff confirmando limitação
- https://github.com/supabase/auth/issues/2091 — MFA reset password AAL2 deadlock
- pypi.org/project/sentry-sdk/ — versão 2.56.0+ (via WebSearch)
- betterstack.com pricing via G2 + WebSearch — 10 monitores free tier, 3-min checks
- `backend/fly-logs.txt` — prova empírica do bug 500 em `/api/admin/clients/`
- `backend/app/middleware/cf_access.py` — pattern existente de JWT RS256 validation
- `backend/app/limiter.py` — `_get_real_ip` CF-Connecting-IP handling

### Tertiary (LOW confidence — validar em execução)
- Exato format `rediss://` vs `redis://` no Upstash Fly secret (Pitfall 9) — validar com `flyctl secrets list`
- Se Henrique já existe em `auth.users` ou não (A10) — validar com `supabase.auth.admin.listUsers()` antes de createUser
- Se Sentry "Generic Webhook" integration ainda é a via padrão 2026 (A1)

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — versões verificadas via npm/pypi 2026-04-16, todas as libs em uso ativo e documentadas via Context7
- Architecture: HIGH — patterns são composição de docs oficiais + código existente do projeto
- Pitfalls: HIGH — pitfalls #1 (Fly Celery) e #2 (SQL column missing) confirmados por fonte autoritativa (docs / logs reais); #8 (MFA AAL2 deadlock) confirmado por Supabase issue tracker
- User journey validation: MEDIUM — só 6/10 steps têm teste automatizável sem investir em Playwright (fase 19 problem)

**Research date:** 2026-04-16
**Valid until:** 2026-05-16 (30 dias — stack mature, baixa velocidade de churn; Supabase Auth mais volátil → re-check se passar 45 dias)
