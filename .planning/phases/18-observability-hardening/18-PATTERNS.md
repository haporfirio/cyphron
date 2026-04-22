# Phase 18: Observability & Hardening - Pattern Map

**Mapped:** 2026-04-16
**Files analyzed:** 28 (new/modified)
**Analogs found:** 25 / 28

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `backend/app/core/sentry.py` | **NEW** util (observability init) | event-driven (SDK hook) | `backend/app/middleware/cf_access.py` (module boot + JWT validation hooks) | partial — no exact analog for SDK init, closest is CF Access module with top-level setup + cached state |
| `backend/app/main.py` | config / composition root | request-response (middleware wiring) | self (lines 1-106) | exact — modify in place |
| `backend/app/api/auth.py` | controller | request-response (login/logout/reset) | self (lines 27-49) | exact — modify rate limit + deprecate bcrypt path |
| `backend/app/api/client_api/auth.py` | controller (Supabase-backed) | request-response | self + `backend/app/api/deps.py:61-129` (ES256 JWKS reference implementation) | exact |
| `backend/app/api/deps.py` | middleware helper | request-response | self (lines 40-129 has both bcrypt `get_current_user` + Supabase `get_current_client_user`) | exact — extend `get_current_client_user` pattern into `require_admin_aal2` |
| `backend/app/api/admin_auth.py` *(does not exist yet — merge into existing admin routers)* | controller | request-response | `backend/app/api/admin_invitations.py:28-60` (admin router pattern with `get_current_user` dep + `@limiter.limit`) | role-match |
| `backend/app/utils/security.py` | utility (bcrypt) | transform | self — to be deleted after D-09 | exact |
| `backend/app/models/user.py` | model | CRUD | self (minimal ORM mapping) — deprecate table | exact |
| `backend/app/middleware/cf_access.py` | middleware | request-response | self (lines 41-95 — invert `EXEMPT_PATHS` to `PROTECTED_PREFIXES`) | exact |
| `backend/app/limiter.py` | utility (rate-limit key) | request-response | self (lines 1-27 — add `storage_uri` to Limiter) | exact |
| `backend/app/schemas/client.py` | schema | CRUD | self (lines 30-75 — rename fields) | exact |
| `backend/app/services/client_service.py` | service | CRUD | self (lines 12-29 — rename attr usage) | exact |
| `backend/app/services/alert_email_service.py` | service | CRUD + email send | self (line 151 — rename attr) | exact |
| `backend/app/services/monitor_service.py` | service | event-driven | self (line 229 — rename attr) | exact |
| `backend/app/api/clients.py` | controller | CRUD | self (lines 131-153 — rename response mapping) | exact |
| `backend/app/api/reports.py` | controller | CRUD + email send | self (lines 101, 358 — rename attr) | exact |
| `backend/app/monitors/report_generator.py` | service (batch) | batch/email | self (line 174 — rename attr) | exact |
| `backend/alembic/versions/019_*.py` *(NEW if auth table drop needed)* | migration | schema change | `backend/alembic/versions/009_email_log_table_and_consolidate_client_email_flags.py` | exact |
| `frontend/src/lib/sentry.ts` | **NEW** utility (observability init) | event-driven | `frontend/src/lib/supabase.ts` (env-var bootstrap of SaaS client) | role-match |
| `frontend/src/main.tsx` | composition root | startup | self (lines 1-29) | exact — add `initSentry()` before `createRoot` |
| `frontend/src/App.tsx` | router | request-response | self (lines 1-90 — add 3 new routes) | exact |
| `frontend/src/components/ErrorBoundary.tsx` | **NEW** component | event-driven | `frontend/src/components/layout/ProtectedRoute.tsx` (ReactNode children wrapper pattern) | role-match — structural analog only |
| `frontend/src/components/features/errors/ErrorFallback.tsx` | **NEW** component | presentational | `frontend/src/pages/LoginPage.tsx` (centered auth surface + logo + card) | role-match |
| `frontend/src/components/features/auth/OtpInput.tsx` | **NEW** primitive | presentational | `frontend/src/components/ui/input.tsx` (shadcn Input primitive) | role-match |
| `frontend/src/pages/admin/MfaEnrollPage.tsx` | **NEW** page | request-response | `frontend/src/pages/LoginPage.tsx` (glassmorphic card shell) + `frontend/src/pages/client/ActivatePage.tsx` (multi-state wizard) | exact (combined) |
| `frontend/src/pages/admin/MfaChallengePage.tsx` | **NEW** page | request-response | `frontend/src/pages/LoginPage.tsx` + `frontend/src/components/features/auth/LoginForm.tsx` (Supabase error handling) | exact (combined) |
| `frontend/src/pages/client/ClientLoginPage.tsx` | page | request-response | self (lines 175-181 — remove footer "Criar conta" link) | exact |
| `CODEOWNERS` | **NEW** config (repo root) | static | — no analog in repo | none |
| `.github/workflows/ci.yml` | config (CI) | batch | self | exact — branch protection is configured via GitHub UI, not file |
| `fly.toml` (canonical at `backend/fly.toml`) | config | — | self (already has `auto_stop_machines='off'`) | exact — verification only |
| `backend/requirements.txt` | config | — | self | exact — remove `pwdlib[bcrypt]`, add `sentry-sdk[fastapi,celery,starlette]` |
| `backend/tests/test_sentry_init.py` | **NEW** test | test | `backend/tests/test_security_audit.py` (source-inspection style) | role-match |
| `backend/tests/test_rate_limit.py` | **NEW** test (Wave 0 rename) | test | `backend/tests/test_rate_limiting.py` (lines 55-67) | exact |
| `backend/tests/test_cors_strict.py` | **NEW** test | test | `backend/tests/test_auth.py` (httpx `async_client` fixture usage) | role-match |
| `backend/tests/test_cf_access_path_scope.py` | **NEW** test | test | `backend/tests/test_auth.py` + middleware direct import | role-match |
| `backend/tests/test_supabase_jwt_validation.py` | **NEW** test | test | `backend/tests/test_auth.py` | role-match |
| `backend/tests/test_schema_cleanup_regression.py` | **NEW** test | test | `backend/tests/test_clients.py` (GET `/api/admin/clients/` fixture) | role-match |

---

## Pattern Assignments

### `backend/app/core/sentry.py` (NEW utility, event-driven init)

**Analog:** `backend/app/middleware/cf_access.py` — similar structural pattern (module-level cached state, `logger = logging.getLogger(__name__)`, env-var-gated init that returns early when setting is empty). RESEARCH.md Pattern 1 is the authoritative source for the actual Sentry code.

**Module-level boot convention to follow** (from `cf_access.py:1-24`):
```python
"""<one-line docstring>.

<paragraph explaining env-var contract: skip when setting empty>.
"""
import logging
...
from app.config import settings

logger = logging.getLogger(__name__)

# In-memory cache for <runtime state> (refreshed on <condition>)
_cached_<thing>: list = []
```

**Env-var-gated no-op pattern** (from `cf_access.py:47-50`):
```python
async def dispatch(self, request: Request, call_next):
    # Skip validation in dev (no CF_AUD_TAG) or for exempt paths
    if not settings.CF_AUD_TAG or request.url.path in EXEMPT_PATHS:
        return await call_next(request)
```
→ Sentry equivalent: `if not dsn: return` at top of `init_sentry()`.

**New setting additions** (must follow existing style in `backend/app/config.py:37-50`):
```python
# Cloudflare Access (zero-trust)
CF_AUD_TAG: str = ""
CF_TEAM_DOMAIN: str = ""

# Supabase (Phase 9+: client auth)
SUPABASE_URL: str = ""
SUPABASE_ANON_KEY: str = ""
...
```
→ Add: `SENTRY_DSN: str = ""`, `SENTRY_ENVIRONMENT: str = "production"`, `SENTRY_RELEASE: str = ""`, `ADMIN_EMAILS: str = ""` (CSV per RESEARCH Open Q #1).

---

### `backend/app/main.py` (modified composition root)

**Analog:** self. All changes are in-place.

**Sentry init placement** — must be the FIRST import that runs (before `app.api.*` imports that may raise at import-time):
```python
# INSERT at line 1 (before any other project import)
from app.core.sentry import init_sentry
init_sentry()  # no-op if SENTRY_DSN unset

# Existing imports follow unchanged
import logging
import traceback
...
```

**CORS strictification** (current lines 34-40 + 92-104 are the two places to modify in sync):
```python
# BEFORE (lines 34-40, allowlist set):
_ALLOWED_CORS_ORIGINS = {
    "https://cyphronsec.com",
    "https://www.cyphronsec.com",
    "https://cyphron.vercel.app",         # REMOVE (D-28)
    "http://localhost:5173",
    "http://localhost:5175",
}

# BEFORE (lines 92-104, CORSMiddleware):
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://cyphronsec.com",
        "https://www.cyphronsec.com",
        "https://cyphron.vercel.app",     # REMOVE (D-28)
        "http://localhost:5173",
        "http://localhost:5175",
    ],
    ...
)
```
Apply RESEARCH Pattern 6 — split prod vs dev list on `_is_prod` (already defined at line 78).

**Middleware order convention** (lines 88-106) — Sentry SDK's FastAPI integration is attached automatically via `sentry_sdk.init()`, so no explicit `add_middleware(SentryAsgiMiddleware)` is required. Middleware order stays:
```python
app.add_middleware(CORSMiddleware, ...)           # outermost CORS
app.add_middleware(CloudflareAccessMiddleware)    # path-scoped in Phase 18
app.add_middleware(SecurityHeadersMiddleware)     # innermost
```

---

### `backend/app/api/auth.py` (rate limit adjustment)

**Analog:** self. Modify `@limiter.limit` decorator only.

**Current pattern** (line 27-28):
```python
@router.post("/login", response_model=LoginResponse)
@limiter.limit("10/15minutes")
async def login(
```

**Target pattern per D-27 cliente 7/15min**:
```python
@router.post("/login", response_model=LoginResponse)
@limiter.limit("7/15minutes")
async def login(
```

**Note on auth consolidation (D-07):** per RESEARCH Pattern 9, this entire endpoint becomes deprecated (clients use Supabase `signInWithPassword` directly; backend only validates JWTs). But within Phase 18, the minimum viable change is:
1. Keep endpoint functional until migration completes.
2. Adjust rate limit from `10/15minutes` → `7/15minutes`.
3. After D-08 migration (Henrique moved to `auth.users`), entire endpoint can be removed and backend auth surface reduces to `/api/admin/*` JWT validation + `/api/auth/*` public endpoints (signup proxy, activate, forgot-password).

---

### `backend/app/api/deps.py` (extend Supabase auth dep for admin)

**Analog:** self, lines 61-129 (`get_current_client_user`). This is the **gold-standard pattern** to replicate for `require_admin_aal2`.

**Imports block to mirror** (lines 1-17):
```python
import json
import logging

import httpx
import jwt as pyjwt
from jwt.algorithms import ECAlgorithm
from fastapi import Depends, HTTPException, Request
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models.client_user import ClientUser
from app.models.user import User
```

**JWKS fetch + cached keys pattern** (lines 21-37):
```python
_jwks_keys: list = []


def _get_jwks_keys() -> list:
    """Fetch Supabase JWKS public keys for ES256 JWT verification."""
    global _jwks_keys
    jwks_url = f"{settings.SUPABASE_URL}/auth/v1/.well-known/jwks.json"
    resp = httpx.get(jwks_url, timeout=10)
    resp.raise_for_status()
    jwk_set = resp.json()
    keys = []
    for key_dict in jwk_set.get("keys", []):
        public_key = ECAlgorithm(ECAlgorithm.SHA256).from_jwk(json.dumps(key_dict))
        keys.append(public_key)
    _jwks_keys = keys
    return keys
```

**Multi-algorithm JWT decode pattern** (lines 74-101 — HS256 legacy fallback + ES256 JWKS primary) — copy verbatim for admin dep; add `aal='aal2'` claim check after payload validation:

```python
# BEFORE (existing client pattern):
payload = None
try:
    payload = pyjwt.decode(
        token,
        settings.SUPABASE_JWT_SECRET,
        algorithms=["HS256"],
        audience="authenticated",
        leeway=30,
    )
except pyjwt.PyJWTError:
    keys = _jwks_keys or _get_jwks_keys()
    for key in keys:
        try:
            payload = pyjwt.decode(
                token,
                key,
                algorithms=["ES256"],
                audience="authenticated",
                leeway=30,
            )
            break
        except pyjwt.PyJWTError:
            continue

if payload is None:
    raise HTTPException(status_code=401, detail="Invalid token")

# NEW for require_admin_aal2 (append after validation):
if payload.get("aal") != "aal2":
    raise HTTPException(403, "MFA required (AAL2)")
if payload.get("email") not in settings.ADMIN_EMAILS.split(","):
    raise HTTPException(403, "Not an admin")
return payload
```

**Auth header extraction** (lines 67-72) — reuse verbatim:
```python
auth_header = request.headers.get("Authorization")
if not auth_header or not auth_header.startswith("Bearer "):
    raise HTTPException(status_code=401, detail="Not authenticated")

token = auth_header.split(" ", 1)[1]
```

---

### `backend/app/api/admin_invitations.py` (pattern for future `admin_auth.py` if needed)

**Analog:** self, lines 1-34 — canonical admin-router scaffold.

**Imports + router construction** (lines 1-26):
```python
"""Admin <feature> endpoints (<phase>).

Operator-only endpoints for <description>.
All endpoints require operator authentication (get_current_user).
"""
import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.api.deps import get_current_user        # <-- replace with require_admin_aal2 in Phase 18
from app.limiter import limiter
from app.models.user import User                  # <-- remove when fully on Supabase
from ...

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/admin/<feature>", tags=["admin-<feature>"])
```

**Rate-limited admin endpoint pattern** (lines 28-35):
```python
@router.post("/", response_model=..., status_code=201)
@limiter.limit("10/minute")                       # <-- for admin login, use "5/15minutes" per D-27
async def create_<thing>_endpoint(
    request: Request,
    data: ...Request,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
```

---

### `backend/app/middleware/cf_access.py` (path-scope inversion)

**Analog:** self. Minimum diff per RESEARCH Pattern 5.

**Current code** (lines 23, 47-50):
```python
EXEMPT_PATHS = {"/health"}
...
async def dispatch(self, request: Request, call_next):
    # Skip validation in dev (no CF_AUD_TAG) or for exempt paths
    if not settings.CF_AUD_TAG or request.url.path in EXEMPT_PATHS:
        return await call_next(request)
```

**Target code** (D-23 — protect only `/api/admin/*`):
```python
PROTECTED_PREFIXES = ("/api/admin",)
...
async def dispatch(self, request: Request, call_next):
    if not settings.CF_AUD_TAG:
        return await call_next(request)
    if not request.url.path.startswith(PROTECTED_PREFIXES):
        return await call_next(request)
    # ... rest of validation unchanged (lines 52-95)
```

**Preserve** the cached-key retry pattern (lines 62-90) — critical for JWKS rotation survivability.

---

### `backend/app/limiter.py` (Redis storage)

**Analog:** self.

**Current** (lines 26-27):
```python
limiter = Limiter(key_func=_get_real_ip)
```

**Target** (per RESEARCH Pattern 7 + Pitfall 9):
```python
from app.config import settings

limiter = Limiter(
    key_func=_get_real_ip,
    storage_uri=settings.REDIS_URL,   # must be rediss:// for Upstash TLS
    swallow_errors=True,              # fallback to memory if Redis blips
)
```

**Preserve** `_get_real_ip` (lines 8-24) — the CF-Connecting-IP header-trust logic. Revisit RESEARCH Pattern 7 note: with CF Access path-scoped, `/api/auth/*` rotas no longer receive `Cf-Access-Jwt-Assertion`, so `_get_real_ip` falls back to `get_remote_address()`. Confirm Fly proxy populates correct client IP.

---

### `backend/app/schemas/client.py` (D-02 schema cleanup)

**Analog:** self.

**Current** (lines 36-37, 52-53, 69-70):
```python
# ClientCreate
email_alerts_enabled: bool = False
email_report_enabled: bool = False

# ClientResponse
email_alerts_enabled: bool = False
email_report_enabled: bool = False

# ClientListResponse
email_alerts_enabled: bool = False
email_report_enabled: bool = False
```

**Target** (consolidation per RESEARCH Code Examples):
```python
# All three models:
email_notifications_enabled: bool = False
```

**Verify:** `backend/app/models/client.py` already has `email_notifications_enabled` (already cleaned per CONTEXT.md §Code Context). If field missing, copy pattern from any existing `Column(Boolean, default=False)` in same file.

---

### `backend/app/services/client_service.py` (D-02)

**Current** (lines 19-22, 26):
```python
if data.email_alerts_enabled:
    client.email_alerts_enabled = True
if data.email_report_enabled:
    client.email_report_enabled = True
...
if data.email_alerts_enabled or data.email_report_enabled or data.cloudflare_token:
```

**Target:**
```python
if data.email_notifications_enabled:
    client.email_notifications_enabled = True
...
if data.email_notifications_enabled or data.cloudflare_token:
```

---

### `backend/app/services/alert_email_service.py:151`, `backend/app/services/monitor_service.py:229`, `backend/app/monitors/report_generator.py:174`, `backend/app/api/reports.py:101,358`, `backend/app/api/clients.py:144-145` (D-02)

All five files: rename any read of `client.email_alerts_enabled` or `client.email_report_enabled` or `getattr(client, "email_report_enabled", False)` → `client.email_notifications_enabled`.

Example from `api/clients.py:144-145`:
```python
# BEFORE:
email_alerts_enabled=c.email_alerts_enabled,
email_report_enabled=c.email_report_enabled,

# AFTER:
email_notifications_enabled=c.email_notifications_enabled,
```

---

### `backend/alembic/versions/019_*.py` (if needed — drop `public.users` per D-11)

**Analog:** `backend/alembic/versions/009_email_log_table_and_consolidate_client_email_flags.py` (full file) — canonical migration with upgrade + downgrade + data backfill.

**Header block pattern** (lines 1-16):
```python
"""<description>.

Revision ID: 019
Revises: 018
Create Date: 2026-04-XX

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "019"
down_revision: Union[str, None] = "018"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None
```

**Data-migration-before-drop pattern** (lines 19-39):
```python
def upgrade() -> None:
    # 1. Add new structure (if any)
    op.add_column(...)

    # 2. Backfill / consolidate data
    op.execute("UPDATE ... SET ...")

    # 3. Drop old columns
    op.drop_column("table", "old_column")
```

**Reversible downgrade** (lines 90-114) — always include, even if irreversible semantically, so alembic can stamp.

---

### `frontend/src/lib/sentry.ts` (NEW Sentry React init)

**Analog:** `frontend/src/lib/supabase.ts` — the env-var bootstrap of a SaaS client module.

**Env-var + warn + export pattern** (`supabase.ts:1-17`):
```typescript
import { createClient } from '@supabase/supabase-js'

const supabaseUrl = import.meta.env.VITE_SUPABASE_URL
const supabaseAnonKey = import.meta.env.VITE_SUPABASE_ANON_KEY

if (!supabaseUrl || !supabaseAnonKey) {
  console.warn('Supabase env vars not set. Client auth will not work.')
}

export const supabase = createClient(supabaseUrl || '', supabaseAnonKey || '', {
  auth: {
    autoRefreshToken: true,
    persistSession: true,
    detectSessionInUrl: true,
  },
})
```

→ Sentry equivalent: export `initSentry()` function (called once from `main.tsx`), not a singleton. Follow RESEARCH Pattern 2 for actual `Sentry.init({...})` body.

**Env var prefix convention:** All client-side secrets in this project use `VITE_*` prefix. Follow for:
- `VITE_SENTRY_DSN`
- `VITE_SENTRY_ENVIRONMENT`
- `VITE_VERCEL_GIT_COMMIT_SHA` (auto-injected by Vercel)

---

### `frontend/src/main.tsx` (Sentry init placement)

**Analog:** self.

**Current** (lines 1-7):
```typescript
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import "./styles/globals.css";
import App from "./App.tsx";
```

**Target** — add `initSentry()` at the very top (before any React import that may throw):
```typescript
import { initSentry } from "./lib/sentry";
initSentry();  // no-op if VITE_SENTRY_DSN unset

import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
// ... unchanged
```

**ErrorBoundary wrap** — follow Sentry React docs (from RESEARCH Pattern 2 continuation). Wrap `<App />` inside the existing `<BrowserRouter>`:
```typescript
// Current structure (line 20-27):
createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <App />
      </BrowserRouter>
    </QueryClientProvider>
  </StrictMode>,
);

// Target — introduce ErrorBoundary between BrowserRouter and App:
<BrowserRouter>
  <ErrorBoundary>
    <App />
  </ErrorBoundary>
</BrowserRouter>
```

---

### `frontend/src/App.tsx` (add MFA routes)

**Analog:** self. Pattern for adding admin-only routes (lines 35-38 in current file):
```tsx
{/* Operator auth routes -- /admin/* prefix per D-05 */}
<Route path="/admin/login" element={<LoginPage />} />
<Route path="/admin/forgot-password" element={<ForgotPasswordPage />} />
<Route path="/admin/reset-password" element={<ResetPasswordPage />} />
```

**Target — add before the protected `<Route path="/admin" ...>` block (line 66)**:
```tsx
<Route path="/admin/mfa/enroll" element={<MfaEnrollPage />} />
<Route path="/admin/mfa/challenge" element={<MfaChallengePage />} />
```

These routes render WITHOUT `<ProtectedRoute>` wrapper because user is in AAL1 (passed password, no MFA yet) — gating logic lives inside the page component using `supabase.auth.mfa.getAuthenticatorAssuranceLevel()`.

---

### `frontend/src/components/ErrorBoundary.tsx` (NEW — Sentry-backed)

**Analog:** `frontend/src/components/layout/ProtectedRoute.tsx` (lines 1-30) — the canonical "wraps children" component.

**Component shape to follow**:
```tsx
import type { ReactNode } from "react";
...

interface ErrorBoundaryProps {
  children: ReactNode;
}

export function ErrorBoundary({ children }: ErrorBoundaryProps) {
  // Sentry.ErrorBoundary with fallback={<ErrorFallback />}
  return <>{children}</>;
}
```

**Import style:** `import type { ReactNode } from "react"` (mirrors `ProtectedRoute.tsx:1`). Sentry-specific code follows RESEARCH Pattern 2 (`<Sentry.ErrorBoundary fallback={...}>`).

---

### `frontend/src/components/features/errors/ErrorFallback.tsx` (NEW — Cyphron-branded error page)

**Analog:** `frontend/src/pages/LoginPage.tsx` (lines 1-53) — the gold-standard centered-card auth/error surface used already for admin login.

**Full-viewport centered card pattern** (`LoginPage.tsx:14-52`):
```tsx
return (
  <div className="relative min-h-screen flex items-center justify-center overflow-hidden px-4">
    {/* Background */}
    <div className="absolute inset-0 bg-[#080C14]" />
    <div
      className="absolute inset-0"
      style={{
        backgroundImage:
          "radial-gradient(circle at 50% 0%, rgba(0,102,255,0.08) 0%, transparent 60%)",
      }}
    />

    {/* Card */}
    <div className="relative z-10 w-full max-w-[420px]">
      <div
        className="relative rounded-2xl p-8 pt-10"
        style={{
          background: "rgba(255,255,255,0.03)",
          border: "1px solid rgba(255,255,255,0.08)",
        }}
      >
        {/* Logo */}
        <div className="flex flex-col items-center mb-10">
          <img src={logoIcon} alt="Cyphron" className="h-10 w-10 mb-4" />
          <span className="font-bold text-2xl text-[#F8FAFC]" style={{ fontFamily: "'Rajdhani', sans-serif" }}>
            Cyphron
          </span>
        </div>

        {/* <content here> */}
      </div>

      {/* Footer text */}
      <p className="text-center text-xs text-[#475569] mt-6">
        <!-- "Plataforma restrita a operadores autorizados" pattern -->
      </p>
    </div>
  </div>
);
```

**Logo import pattern** (`LoginPage.tsx:4`):
```tsx
import logoIcon from "@/assets/cyphron_logo/logo-icon.svg";
```

**Icon convention:** `lucide-react` imports inline — follow UI-SPEC §Flow C: `<AlertTriangle size={48} className="text-amber-500" />`.

**Event ID + Copy button pattern** — new behavior; UI-SPEC §Flow C dictates copy. Use `navigator.clipboard.writeText(eventId)` + `toast.success("ID copiado")` (sonner already imported app-wide via `main.tsx` Toaster, see `App.tsx:33`).

**Error banner pattern** (matches existing destructive alert in `ClientLoginPage.tsx:144-155`):
```tsx
<div
  className="flex items-center gap-2 rounded-lg px-3.5 py-2.5 text-sm"
  style={{
    background: "rgba(239,68,68,0.08)",
    border: "1px solid rgba(239,68,68,0.15)",
    color: "#FCA5A5",
  }}
>
  <div className="size-1.5 rounded-full bg-red-500 shrink-0" />
  {error}
</div>
```

---

### `frontend/src/components/features/auth/OtpInput.tsx` (NEW primitive)

**Analog:** `frontend/src/components/ui/input.tsx` (lines 1-19) — shadcn primitive scaffold. UI-SPEC §Component Spec is authoritative for visual/interaction.

**shadcn primitive shape** (full file):
```tsx
import * as React from "react"

import { cn } from "@/lib/utils"

function Input({ className, type, ...props }: React.ComponentProps<"input">) {
  return (
    <input
      type={type}
      data-slot="input"
      className={cn(
        "h-8 w-full min-w-0 rounded-lg border border-input bg-transparent px-2.5 py-1 ...",
        className
      )}
      {...props}
    />
  )
}

export { Input }
```

**Follow for `OtpInput`:**
- `import * as React from "react"` + `import { cn } from "@/lib/utils"`.
- Export named function (`export { OtpInput }`).
- Use `cn()` for className composition.
- Props signature: custom (not extending HTML attrs because 6 inputs) — `{ value, onChange, onComplete, disabled, error }`.
- Per UI-SPEC: handle paste, arrow keys, backspace, auto-advance. **Option A:** install `npx shadcn add input-otp` (official registry, no gate) and wrap. **Option B:** hand-roll with 6 `<input maxLength={1}>`.

**Focus ring + error visual** — use same palette as `LoginForm.tsx:52-56`:
```tsx
"focus-within:border-[#00C853]/50 focus-within:bg-[#030712]/80 " +
"focus-within:shadow-[0_0_0_3px_rgba(0,200,83,0.08)]"
```
Error state: `rgba(239,68,68,...)` matches existing destructive banner.

---

### `frontend/src/pages/admin/MfaEnrollPage.tsx` (NEW — 3-step wizard)

**Analog A (shell):** `frontend/src/pages/LoginPage.tsx` — glassmorphic card exactly as mandated by UI-SPEC §Design System ("same card shell").

**Analog B (multi-state pattern):** `frontend/src/pages/client/ActivatePage.tsx` (lines 1-70).

**State-machine pattern** (`ActivatePage.tsx:9-42`):
```tsx
type PageState = "loading" | "valid" | "expired" | "invalid" | "used" | "submitting" | "success" | "error";

export function ActivatePage() {
  const { token } = useParams<{ token: string }>();
  const [state, setState] = useState<PageState>("loading");
  ...

  useEffect(() => {
    if (!token) { setState("invalid"); return; }
    validateToken(token)
      .then((res) => {
        if (res.valid) { ... setState("valid"); }
        else { ... setState(errorMap[res.error_state] || "invalid"); }
      })
      .catch(() => setState("invalid"));
  }, [token]);
```

→ For enroll: `type EnrollStep = "qr" | "verify" | "backup" | "done"` + `const [step, setStep] = useState<EnrollStep>("qr")`.

**Supabase MFA calls** — follow RESEARCH Pattern 4 (`supabase.auth.mfa.enroll / challenge / verify`). Use `supabase` client from `@/lib/supabase`.

**Toast success pattern** (`ActivatePage.tsx:65`):
```tsx
toast.success("Conta ativada com sucesso!");
```
→ For enroll: `toast.success("Autenticação bem-sucedida")` (UI-SPEC §Color §Success text).

**Navigation after success** (`ClientLoginPage.tsx:44`):
```tsx
navigate("/dashboard", { replace: true });
```
→ For enroll: `navigate("/admin/metricas", { replace: true })` — UI-SPEC §Flow A final state.

**Form + submit handler pattern** (`ClientLoginPage.tsx:18-50`) — reuse structure:
```tsx
async function handleSubmit(e: FormEvent) {
  e.preventDefault();
  setError("");
  setIsSubmitting(true);
  try {
    const { error: authError } = await supabase.auth.<method>({...});
    if (authError) { setError("..."); return; }
    toast.success("...");
    navigate("...", { replace: true });
  } catch {
    setError("Erro ao conectar. Tente novamente.");
  } finally {
    setIsSubmitting(false);
  }
}
```

---

### `frontend/src/pages/admin/MfaChallengePage.tsx` (NEW)

**Analog:** `frontend/src/pages/LoginPage.tsx` (shell) + `frontend/src/components/features/auth/LoginForm.tsx` (lines 18-50 — Supabase error-aware submit).

**Supabase error mapping pattern** (`ClientLoginPage.tsx:34-41`):
```tsx
if (authError) {
  if (authError.message.includes("Email not confirmed")) {
    setError("Email não verificado. Verifique sua caixa de entrada.");
  } else {
    setError("Email ou senha inválidos.");
  }
  return;
}
```
→ For challenge (per UI-SPEC §Error States):
```tsx
if (authError) {
  if (authError.status === 429) {
    // render rate-limit full card per UI-SPEC
  } else {
    setError("Código inválido. Verifique seu app e tente novamente.");
  }
  return;
}
```

**Auto-submit on 6-digit complete** (new behavior — UI-SPEC §Flow B): when `<OtpInput onComplete={handleSubmit} />` fires, call verify — no explicit button press needed.

---

### `frontend/src/pages/client/ClientLoginPage.tsx` (remove "Criar conta")

**Analog:** self, lines 175-181 — the exact lines to delete.

**Current:**
```tsx
{/* Footer */}
<p className="text-gray-400 text-sm text-center mt-6">
  Não tem uma conta?{" "}
  <Link to="/signup" className="text-[#00C853] hover:underline">
    Criar conta
  </Link>
</p>
```

**Target:** delete the entire `<p>` block. Do NOT leave placeholder; visual parity with admin `LoginPage.tsx` which has no "criar conta" footer (only "Plataforma restrita a operadores autorizados" micro-text).

**Companion route update** already exists in `App.tsx:42`:
```tsx
<Route path="/signup" element={<Navigate to="/login" replace />} />
```
→ Keep this redirect (defends against stale bookmarks).

---

### `CODEOWNERS` (NEW — repo root)

**Analog:** none in this repo.

**Format per GitHub docs** (standard):
```
# Cyphron — code owners
# Global fallback
*       @haporfirio

# Backend
/backend/   @haporfirio

# Frontend
/frontend/  @haporfirio

# Planning, docs, CI
/.planning/ @haporfirio
/.github/   @haporfirio
```

**Branch protection** (configured via GitHub UI, not file-based):
- Require PR before merge
- Require CI checks passing
- Require review from CODEOWNERS
- Admin bypass DISABLED (D-25)

---

### `.github/workflows/ci.yml` (verification, no code change unless new test suites add jobs)

**Analog:** self. Existing pattern (lines 1-45):
```yaml
name: CI

on:
  pull_request:
    branches: [master]

jobs:
  frontend-lint:
    name: Frontend lint + build
    ...
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        ...
      - name: Install dependencies
        run: npm ci
      - name: ESLint
        run: npm run lint
      - name: Type-check + build (tsc -b && vite build)
        run: npm run build

  backend-lint:
    name: Backend ruff
    ...
    steps:
      - name: Ruff check
        run: ruff check .
```

**Add test job** if Wave 0 tests land:
```yaml
  backend-tests:
    name: Backend pytest
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: backend
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
          cache: 'pip'
          cache-dependency-path: backend/requirements.txt
      - name: Install deps
        run: pip install -r requirements.txt
      - name: Run pytest
        run: pytest -x --timeout=30
```

---

### `backend/fly.toml` (verification only per D-04)

**Analog:** self. Confirm worker/beat are NOT auto-stopped.

**Current** (lines 25-31):
```toml
[http_service]
  internal_port = 8000
  force_https = true
  auto_stop_machines = 'off'      # ✓ correct
  auto_start_machines = true
  min_machines_running = 1
  processes = ['web']
```

**Current VM blocks** (lines 44-57) — `worker` and `beat` have NO `[http_service]` section, so `auto_stop_machines` is N/A. They inherit default = always on (per RESEARCH Pitfall 1). **No change needed**, but document this in validation: `flyctl machine list -a cyphron-backend` should show worker + beat `started` permanently.

---

### `backend/requirements.txt`

**Current:**
```
pwdlib[bcrypt]>=0.2.1       # REMOVE (D-09)
slowapi>=0.1.9
PyJWT>=2.12.1
...
```

**Add:**
```
sentry-sdk[fastapi,celery,starlette]>=2.56.0
```

**Order convention:** lines already grouped by category (FastAPI stack, DB, auth, crypto, monitoring). Insert `sentry-sdk` near the end or near `slowapi` (observability cluster).

---

### `backend/tests/test_sentry_init.py` (NEW Wave 0)

**Analog:** `backend/tests/test_security_audit.py` (lines 1-45) — source-inspection + importability smoke tests.

**Imports & style convention** (`test_security_audit.py:1-16`):
```python
"""Phase <N> Security Audit: ... (docstring explaining intent).

Covers: <req IDs>, <OWASP category>.
"""
import inspect
import importlib
import os
import re
import glob
```

**Smoke test shape**:
```python
def test_init_sentry_does_not_crash_without_dsn():
    """OBS-01: init_sentry() is a no-op when SENTRY_DSN is not set."""
    import os
    os.environ.pop("SENTRY_DSN", None)
    from app.core.sentry import init_sentry
    # Should not raise
    init_sentry()


def test_init_sentry_with_fake_dsn():
    """OBS-01: init_sentry() accepts a valid-shaped DSN without raising."""
    import os
    os.environ["SENTRY_DSN"] = "https://public@sentry.example.com/1"
    from app.core.sentry import init_sentry
    init_sentry()
```

---

### `backend/tests/test_rate_limit.py` (NEW or extend existing `test_rate_limiting.py`)

**Analog:** `backend/tests/test_rate_limiting.py:55-67` — exact pattern for limit-probing.

**Pattern to replicate** (verbatim):
```python
async def test_auth_rate_limit_preserved(async_client, auth_helper):
    """HARD-02: Auth rate limits are stricter than 60/min -- login is 10/15min."""
    for _ in range(10):
        await async_client.post(
            "/api/auth/login",
            json={"email": auth_helper["email"], "password": "wrong"},
        )

    response = await async_client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": "wrong"},
    )
    assert response.status_code == 429
```

**Target for Phase 18** — adjust count to `7` (D-27 cliente) and add admin test at `5`:
```python
async def test_client_login_limit_7_per_15min(async_client, auth_helper):
    """HARD-01 D-27: Client /api/auth/login limits at 7/15min."""
    for _ in range(7):
        await async_client.post("/api/auth/login", json={...})
    response = await async_client.post("/api/auth/login", json={...})
    assert response.status_code == 429


async def test_admin_login_limit_5_per_15min(async_client, ...):
    """HARD-01 D-27: Admin /api/admin/login limits at 5/15min."""
    for _ in range(5):
        await async_client.post("/api/admin/login", json={...})
    response = await async_client.post("/api/admin/login", json={...})
    assert response.status_code == 429
```

**Rate limiter reset fixture** (conftest.py:14-22) — already exists, runs automatically before/after every test. Do not redefine.

---

### `backend/tests/test_cors_strict.py` (NEW)

**Analog:** `backend/tests/test_auth.py` (lines 1-32) — `async_client` fixture usage.

**Fixture convention** (`test_auth.py:1-10`):
```python
async def test_login_success(async_client, auth_helper):
    """<REQ-ID>: <description>."""
    response = await async_client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": auth_helper["password"]},
    )
    assert response.status_code == 200
```

**Target for CORS preflight** (per RESEARCH Code Examples):
```python
async def test_cors_good_origin_allowed(async_client):
    """HARD-02: OPTIONS preflight from allowed origin returns 200 + ACAO."""
    response = await async_client.options(
        "/api/auth/login",
        headers={
            "Origin": "https://cyphronsec.com",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "https://cyphronsec.com"


async def test_cors_evil_origin_rejected(async_client):
    """HARD-02: OPTIONS preflight from non-allowlist origin has no ACAO header."""
    response = await async_client.options(
        "/api/auth/login",
        headers={
            "Origin": "https://evil.com",
            "Access-Control-Request-Method": "POST",
        },
    )
    # Browser blocks because no ACAO; backend may still return 200 but without the header
    assert response.headers.get("access-control-allow-origin") != "https://evil.com"
```

---

### `backend/tests/test_cf_access_path_scope.py` (NEW)

**Analog:** `backend/tests/test_auth.py` + direct middleware import pattern from `test_security_audit.py:41-45`.

**Middleware-direct-import pattern:**
```python
import os
from starlette.requests import Request
from starlette.testclient import TestClient

# Force CF_AUD_TAG set to activate middleware
os.environ["CF_AUD_TAG"] = "fake-aud-for-test"

from app.main import app

client = TestClient(app)


def test_health_passes_without_jwt():
    """D-23: /health exempt — always 200."""
    r = client.get("/health")
    assert r.status_code == 200


def test_client_route_passes_without_cf_jwt():
    """D-23: /api/auth/login is not protected by CF Access (path-scoped)."""
    r = client.post("/api/auth/login", json={"email": "x@x.com", "password": "y"})
    # Should hit the login handler (401 for bad creds), NOT the CF middleware (403)
    assert r.status_code in (401, 429)  # NOT 403


def test_admin_route_rejected_without_cf_jwt():
    """D-23: /api/admin/* requires CF Access JWT."""
    r = client.get("/api/admin/clients/")
    assert r.status_code == 403
    assert "CF Access" in r.json().get("detail", "")
```

---

### `backend/tests/test_supabase_jwt_validation.py` (NEW)

**Analog:** `backend/tests/test_auth.py` (async fixture pattern) + `backend/app/api/deps.py:61-129` (code under test).

**Test approach:** unit-test `require_admin_aal2` (or equivalent) with crafted JWT payloads. Use `pyjwt` to sign tokens with a fake key, mock `_get_jwks_keys` via monkeypatch.

**Skeleton:**
```python
import jwt as pyjwt
import pytest


def test_valid_aal2_admin_token_accepted(monkeypatch):
    """HARD-01: require_admin_aal2 accepts a valid AAL2 JWT."""
    # Generate a dummy token with aal=aal2 + admin email
    token = pyjwt.encode(
        {"sub": "abc", "aal": "aal2", "email": "henrique@cyphron.com",
         "aud": "authenticated", "exp": 9999999999},
        "secret",
        algorithm="HS256",
    )
    # Monkeypatch JWKS / config, call verify
    ...


def test_aal1_token_rejected_with_403():
    """HARD-01: require_admin_aal2 returns 403 when JWT has aal=aal1."""
    ...
```

---

### `backend/tests/test_schema_cleanup_regression.py` (NEW)

**Analog:** `backend/tests/test_clients.py` (tests `/api/admin/clients/` — find existing test for 200-path).

**Regression shape** (per RESEARCH Pitfall 2):
```python
async def test_admin_clients_list_returns_200_not_500(async_client, auth_helper):
    """D-02 regression: GET /api/admin/clients/ no longer raises UndefinedColumnError.

    Before D-02 cleanup, production logs showed 500 with
    `column clients.email_alerts_enabled does not exist`. This test locks in
    the fix by asserting the endpoint returns 200 with the new schema.
    """
    cookies = await _login(async_client, auth_helper)
    response = await async_client.get("/api/admin/clients/", cookies=cookies)
    assert response.status_code == 200
    clients = response.json()
    if clients:
        assert "email_notifications_enabled" in clients[0]
        assert "email_alerts_enabled" not in clients[0]  # proves rename
        assert "email_report_enabled" not in clients[0]
```

---

## Shared Patterns

### Supabase JWT Validation (Backend)
**Source:** `backend/app/api/deps.py:21-37, 74-101` — `_get_jwks_keys()` + ES256/HS256 fallback decode.
**Apply to:** any new backend dependency that reads a Supabase-issued bearer token (including `require_admin_aal2`).
```python
_jwks_keys: list = []

def _get_jwks_keys() -> list:
    global _jwks_keys
    jwks_url = f"{settings.SUPABASE_URL}/auth/v1/.well-known/jwks.json"
    resp = httpx.get(jwks_url, timeout=10)
    resp.raise_for_status()
    ...
```

### Rate-Limited Endpoint
**Source:** `backend/app/api/auth.py:27-28`, `backend/app/api/client_api/auth.py:28-29`, `backend/app/api/admin_invitations.py:28-29`.
**Apply to:** every login/admin/state-changing endpoint.
```python
@router.post("<path>", response_model=<Response>)
@limiter.limit("<N>/15minutes")
async def <handler>(request: Request, data: ...Request, session: AsyncSession = Depends(get_db), ...):
```
The `request: Request` parameter is REQUIRED by SlowAPI; don't forget it.

### Error Banner (Frontend Destructive Alert)
**Source:** `frontend/src/components/features/auth/LoginForm.tsx:114-126`, `frontend/src/pages/client/ClientLoginPage.tsx:144-155`.
**Apply to:** MfaEnrollPage, MfaChallengePage, ErrorFallback.
```tsx
{error && (
  <div
    className="flex items-center gap-2 rounded-lg px-3.5 py-2.5 text-sm"
    style={{
      background: "rgba(239,68,68,0.08)",
      border: "1px solid rgba(239,68,68,0.15)",
      color: "#FCA5A5",
    }}
  >
    <div className="size-1.5 rounded-full bg-[#EF4444] shrink-0" />
    {error}
  </div>
)}
```

### Glassmorphic Auth Card Shell
**Source:** `frontend/src/pages/LoginPage.tsx:13-52`.
**Apply to:** MfaEnrollPage, MfaChallengePage, ErrorFallback.
- `<div className="relative min-h-screen flex items-center justify-center overflow-hidden px-4">` viewport
- `absolute inset-0 bg-[#080C14]` background
- `radial-gradient(circle at 50% 0%, rgba(0,102,255,0.08) 0%, transparent 60%)` glow
- `max-w-[420px]` card width (matches UI-SPEC §Responsive)
- `rounded-2xl p-8 pt-10` card padding
- `background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.08)` surface
- Logo block: `flex flex-col items-center mb-10`
- Footer micro text: `text-center text-xs text-[#475569] mt-6`

### Supabase Submit Handler
**Source:** `frontend/src/pages/client/ClientLoginPage.tsx:18-50`.
**Apply to:** MfaEnrollPage (verify step), MfaChallengePage.
```tsx
async function handleSubmit(e: FormEvent) {
  e.preventDefault();
  setError("");
  // <validation>
  setIsSubmitting(true);
  try {
    const { error: authError } = await supabase.auth.mfa.<method>({...});
    if (authError) { setError("<pt-BR message>"); return; }
    toast.success("<pt-BR success>");
    navigate("<path>", { replace: true });
  } catch {
    setError("Erro ao conectar. Tente novamente.");
  } finally {
    setIsSubmitting(false);
  }
}
```

### Submit Button (Accent Green)
**Source:** `frontend/src/components/features/auth/LoginForm.tsx:128-148`.
**Apply to:** all Phase 18 primary CTAs (Verificar código, Entrar no painel, Concluir e ir ao painel, Tentar novamente).
```tsx
<Button
  type="submit"
  disabled={isSubmitting}
  className="relative w-full h-11 text-sm font-semibold tracking-wide rounded-lg
             bg-[#00C853] text-white
             hover:bg-[#00C853]/90
             disabled:opacity-50 disabled:cursor-not-allowed
             transition-all duration-200
             shadow-[0_0_20px_-4px_rgba(0,200,83,0.4)]
             hover:shadow-[0_0_28px_-4px_rgba(0,200,83,0.55)]"
>
  {isSubmitting ? (
    <><Loader2 className="size-4 animate-spin" /> Entrando...</>
  ) : (
    "Entrar"
  )}
</Button>
```
Note: UI-SPEC §Accessibility overrides height to `h-10` (40px) for mobile. Update to `h-10` for Phase 18 CTAs.

### Audit Logging (Backend)
**Source:** `backend/app/api/auth.py:61-67`.
**Apply to:** any new admin auth action (MFA enrollment, MFA verify).
```python
await record_audit(
    session=session,
    user_id=current_user.id,
    action="<action_verb>",
    resource_type="<resource>",
    ip_address=request.client.host if request.client else "unknown",
)
```

### Async Test Client Fixture
**Source:** `backend/tests/conftest.py:14-60` + `backend/tests/test_auth.py:1-10`.
**Apply to:** all Wave 0 tests.
- Use `async_client` fixture (not `TestClient` directly) — provides httpx + in-memory SQLite.
- Rate limiter auto-resets via `_reset_rate_limiter` autouse fixture (lines 14-22).
- `auth_helper` fixture provides pre-seeded user credentials.

---

## No Analog Found

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| `CODEOWNERS` | config | static | First CODEOWNERS file in repo. Format is GitHub-standard (pure pattern → owner lines); no internal analog exists. |
| `backend/app/core/sentry.py` (init module) | util | event-driven | No prior SDK-init module with `before_send` hook exists. RESEARCH.md Pattern 1 is the authoritative source. Structural analog (`cf_access.py`) used for module conventions only. |
| `frontend/src/lib/sentry.ts` | util | event-driven | No prior `initX()` client-side bootstrap. `supabase.ts` provides env-var style only. RESEARCH Pattern 2 is authoritative. |
| **Dogfooding (D-06)** | operational | — | No code — operational task. Requires Henrique to create a client record for `cyphronsec.com` via the admin panel after schema cleanup lands and enable all monitors. Validate via dashboard visual inspection. |
| **Sentry dashboard provisioning** | external config | — | Manual: create Sentry account, create `cyphron-backend` + `cyphron-frontend` projects, copy DSNs into Fly (`flyctl secrets set SENTRY_DSN=...`) + Vercel (env var). Documented in RESEARCH §Environment Availability. |
| **Better Stack dashboard provisioning** | external config | — | Manual: create Better Stack account, add 2 monitors (`/health` backend + `cyphronsec.com`), configure incoming webhook URL, wire Sentry Alert Rule → Better Stack webhook. Documented in RESEARCH Pattern 10. |
| **Supabase MFA enable** | external config | — | Toggle in Supabase dashboard → Project Settings → Authentication → MFA → TOTP enabled. No code change. |
| **Cloudflare Access application** | external config | — | Recreate "Cyphron Admin" application in CF Zero Trust dashboard with path `/api/admin/*` + Google OAuth policy. Re-add `CF_AUD_TAG` + `CF_TEAM_DOMAIN` Fly secrets. |
| **Stripe live keys (HARD-04)** | external config | — | Placeholder: `flyctl secrets set STRIPE_SECRET_KEY=<dummy>`. Migration 018 already parameterizes `STRIPE_PRICE_ID_COMPLETO` via env; follow same pattern for new keys. No code analog needed. |
| **Vitest install (frontend Wave 0)** | tooling | — | `npm install -D vitest @testing-library/react jsdom` + `vitest.config.ts` — no prior frontend unit-test suite. Defer if Phase 19 covers via Playwright (see RESEARCH §Wave 0 Gaps). |

---

## Metadata

**Analog search scope:**
- `backend/app/api/` (20 files)
- `backend/app/middleware/` (2 files)
- `backend/app/services/` (7 files read)
- `backend/app/schemas/client.py`
- `backend/app/models/user.py`, `client.py`
- `backend/app/limiter.py`, `main.py`, `config.py`
- `backend/alembic/versions/` (latest: 018)
- `backend/tests/` (conftest + 4 representative tests)
- `frontend/src/pages/` (LoginPage, ClientLoginPage, ActivatePage)
- `frontend/src/components/features/auth/` (LoginForm)
- `frontend/src/components/ui/` (input, alert)
- `frontend/src/components/layout/` (ProtectedRoute)
- `frontend/src/lib/` (supabase, api-client)
- `frontend/src/App.tsx`, `main.tsx`, `vite.config.ts`
- `.github/workflows/ci.yml`
- `backend/fly.toml`

**Files scanned:** ~45 existing files read end-to-end or in focused ranges.

**Pattern extraction date:** 2026-04-16

**Key insights surfaced during mapping:**

1. **`get_current_client_user` is the gold-standard Supabase-JWT dep** — `deps.py:61-129` has the exact JWKS + ES256 + HS256-fallback pattern that admin routes should copy. No need to reinvent.
2. **`cf_access.py` provides module conventions** for any new middleware/init (logger, cached keys, env-gated no-op, rotate-and-retry).
3. **Visual parity between admin and client auth is accidental** — `LoginPage.tsx` (admin, uses shadcn `<Button>`) and `ClientLoginPage.tsx` (client, raw `<button>`) diverge on button styling. UI-SPEC forces Phase 18 new pages onto the admin pattern (`<Button>` + `h-10`).
4. **No frontend test framework exists** — Phase 18 Wave 0 should either install Vitest or defer frontend tests to Phase 19 Playwright E2E (RESEARCH §Wave 0 Gaps already flags this).
5. **D-02 schema cleanup is a bug fix, not hygiene** — RESEARCH §Pitfall 2 confirms `/api/admin/clients/` is throwing 500 in production **right now**. The 7 files listed in CONTEXT `<canonical_refs>` must be fixed together; partial fix will keep the bug alive in some code paths.
