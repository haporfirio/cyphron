# Phase 9: Multi-Tenant Foundation - Research

**Researched:** 2026-04-06
**Domain:** Multi-tenancy (RLS), Dual Authentication (Supabase Auth + Cookie Sessions), Celery Tenant Isolation
**Confidence:** HIGH

## Summary

Phase 9 transforms Cyphron from a single-operator tool into a multi-tenant SaaS platform. The core challenge is threefold: (1) enforce data isolation at the database level using PostgreSQL Row-Level Security with Supabase, (2) add a second authentication system (Supabase Auth for client users) alongside the existing operator cookie auth, and (3) ensure background Celery tasks never leak data between tenants.

The critical architectural insight is that the backend connects to Supabase as the `postgres` role (via direct connection on port 5432, session mode), which has `bypassrls` privilege. This means RLS alone does NOT protect against bugs in application code -- the backend must implement a dual strategy: (a) application-level tenant scoping on every query via SQLAlchemy (primary defense), and (b) RLS policies that protect against direct Supabase REST API access and serve as a second enforcement layer for defense-in-depth.

A second critical architecture concern is the Cloudflare Access middleware. Currently, ALL requests are validated by `CloudflareAccessMiddleware` (CF Access JWT). Client users authenticated via Supabase Auth will NOT have CF Access tokens. The middleware must be modified to exempt client-facing paths (`/api/client/*`) or the Cloudflare Access Application configuration must create a separate policy for client routes. This is a **breaking change** in the security model that must be handled carefully.

**Primary recommendation:** Use a hybrid approach -- application-level `client_id` filtering (already partially exists in all queries) as the primary enforcement layer, supplemented by RLS policies with `FORCE ROW LEVEL SECURITY` for defense-in-depth. For Supabase Auth, use `@supabase/supabase-js` on the frontend for signup/login/reset flows, and PyJWT on the backend to validate JWTs from the `Authorization: Bearer` header. Modify CF Access middleware to exempt `/api/client/*` paths while keeping operator routes protected.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

- **D-01:** Nova tabela `tenant_users` mapeia `auth.uid()` (UUID do Supabase Auth) ao `client_id` (tenant). Vinculo no banco permite RLS verificar ownership diretamente. Suporta multiplos usuarios por tenant no futuro (MULTI-01/02 no v3.x).
- **D-02:** Signup cria conta Supabase Auth + registro Client (tenant) em operacao atomica. Client comeca com `setup_status='pending'`. Usuario nunca existe sem tenant -- elimina janela de risco.
- **D-04:** Admin (operador) NUNCA acessa dados de seguranca dos clientes. Apenas metricas da plataforma (MRR, total clientes, saude do sistema). Alinhado com LGPD Art. 46 e requisito ADMIN-03. Endpoints de seguranca retornam 403 para role admin.
- **D-05:** Mesma app React com rotas separadas -- /admin/login para operador, /login para cliente. Seguranca e enforced no backend (JWT + RLS), nao no frontend. Alinhado com decisao "site + app no mesmo dominio" do PROJECT.md.
- **D-07:** Backend (API operador + Celery) conecta como role `postgres` que bypassa RLS automaticamente. Isolamento do operador e via codigo (`WHERE client_id = X`). RLS protege exclusivamente acesso via Supabase Auth (endpoints do cliente).
- **D-08:** RLS policies criadas via Alembic migration (versionado no git, reproduzivel, mesmo padrao da migration 010 existente).
- **D-09:** Celery mantem loop por `client_id` (padrao atual). Backend usa role `postgres` (bypassa RLS). Isolamento no codigo com filtro `WHERE client_id = X` em cada query. Sem mudanca na arquitetura do scheduler para <50 clientes.
- **D-10:** Validacao extra `assert client_id` antes de persistir resultados de monitoramento, relatorios e alertas. Defense in depth contra bugs de contaminacao cruzada entre tenants.

### Claude's Discretion

- **D-03:** Separacao de rotas operador vs cliente (prefixo /api/client/* ou middleware unico com role detection -- Claude decide a melhor abordagem tecnica).
- **D-06:** Mecanismo de identidade RLS -- escolher entre `auth.uid()` + JOIN `tenant_users` ou `SET app.tenant_id` via backend. Criterio: maxima seguranca para isolamento de dados do cliente.
- Schema da tabela `tenant_users` (campos, constraints, indexes)
- Supabase Auth configuration (custom access token hook, email templates)
- Alembic migration structure para RLS policies (quantas migrations, ordem)
- Middleware/dependency injection para validacao JWT do Supabase Auth
- Email verification e password reset flow via Supabase Auth (configuracao)
- Como o frontend detecta role do usuario (operador vs cliente) para routing

### Deferred Ideas (OUT OF SCOPE)

None -- discussion stayed within phase scope

</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| TENANT-01 | All tables apply RLS restricting access to authenticated tenant | RLS policies using `app.current_tenant` session variable + `FORCE ROW LEVEL SECURITY` on all tables (migration 010 already enables RLS). Custom access token hook adds `client_id` to JWT `app_metadata`. See Pattern 5. |
| TENANT-02 | Every API endpoint validates resource belongs to authenticated tenant | SQLAlchemy-level `get_db_tenant` dependency that sets `app.current_tenant` via `set_config`. Dual dependency: `get_current_client_user` for client endpoints, `get_current_user` (existing) for operator endpoints. See Patterns 1-2. |
| TENANT-03 | Celery tasks process data scoped per tenant without cross-contamination | Existing pattern already loops per `client_id`. Add `assert client_id` guard (D-10) and per-client try/except for error isolation. See Pattern 6. |
| TENANT-04 | Indexes on `client_id` for high-volume tables | Most single-column indexes exist. Need composite indexes `(client_id, checked_at)` for `monitor_results` and verify `access_logs` composite exists. See Index Inventory. |
| AUTH-01 | User signup with email/password | `@supabase/supabase-js` `auth.signUp()` on frontend. Backend creates `Client` + `ClientUser` record atomically THEN calls Supabase admin API. See Pattern 7 + Pitfall 5. |
| AUTH-02 | Email verification after signup | Supabase Auth handles natively (Confirm Email enabled by default on hosted projects). Dashboard configuration required for Site URL and redirect URLs. No custom code. |
| AUTH-03 | Password reset via email link | `supabase.auth.resetPasswordForEmail()` on frontend + redirect to password update page + `supabase.auth.updateUser({password})`. Redirect URL must be registered in Dashboard. |
| AUTH-04 | Session persists after browser refresh | `@supabase/supabase-js` stores tokens in localStorage by default. `onAuthStateChange` listener re-establishes session on page load. Access token auto-refreshes via refresh token. |
| AUTH-05 | Operator (admin) and client auth separated with distinct roles | Operators use existing cookie-based sessions (`/api/auth/*`). Clients use Supabase Auth JWT via `Authorization: Bearer` header on `/api/client/*` routes. Different FastAPI dependency functions. See Pattern 1. |
</phase_requirements>

## Standard Stack

### Core (Backend - New Dependencies)

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| PyJWT | 2.12.1 | Decode/validate Supabase Auth JWTs on backend | Already installed. Lightweight local validation without network round-trip. HS256 with Supabase JWT secret. |
| supabase (Python) | 2.28.3 | Server-side Supabase client for admin operations (create_user, set app_metadata) | Official Python SDK. Needed for atomic signup (admin API creates user with metadata). |

### Core (Frontend - New Dependencies)

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| @supabase/supabase-js | 2.101.1 | Client-side Supabase Auth (signup, login, password reset, session management) | Official JS client. Handles PKCE flow, token refresh, localStorage persistence, onAuthStateChange. |

### Existing (No Changes Needed)

| Library | Version | Purpose | Status |
|---------|---------|---------|--------|
| SQLAlchemy | 2.0.48 | ORM + async database access | Already installed. Use `set_config` for RLS session variables. |
| FastAPI | 0.135.1 | API framework | Already installed. Add new dependency functions for client auth. |
| Celery | 5.6.2 | Background task processing | Already installed. Existing per-client loop pattern continues. |
| Alembic | 1.18.4 | Database migrations | Already installed. New migrations for RLS policies and indexes. |
| react-router | 7.13.1 | Frontend routing | Already installed. Add /login and /admin/login routes. |
| zustand | 5.0.12 | State management | Already installed. New store for client auth state. |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| PyJWT for backend validation | supabase-py `auth.get_user()` | get_user() makes HTTP call to Supabase on every request (~50-600ms latency). PyJWT validates locally with JWT secret -- sub-millisecond. Use PyJWT. |
| @supabase/supabase-js for frontend | Custom fetch to Supabase GoTrue API | supabase-js handles PKCE, token refresh, session persistence, auth state changes. Hand-rolling error-prone. Use supabase-js. |
| @supabase/ssr | @supabase/supabase-js | @supabase/ssr is for server-rendered frameworks (Next.js, SvelteKit) using cookies. Cyphron is a React SPA -- use supabase-js with localStorage. |
| supabase (Python SDK) for admin ops | Direct HTTP calls to Supabase REST API | SDK handles auth header injection, retries, type safety. Worth the dependency for admin operations (create_user, update_metadata). |

**Installation:**
```bash
# Backend
pip install supabase>=2.28.0

# Frontend
npm install @supabase/supabase-js@^2.101.0
```

**Version verification (2026-04-06):**
- `@supabase/supabase-js`: 2.101.1 (verified via `npm view`)
- `supabase` (Python): 2.28.3 (verified via `pip index versions`)
- `PyJWT`: 2.12.1 (verified via `pip show`)

## Architecture Patterns

### Recommended Project Structure (New/Modified Files)

```
backend/
  app/
    api/
      deps.py              # MODIFY: add get_current_client_user, get_db_tenant
      client_api/          # NEW: client-facing API routes (separate from operator)
        __init__.py
        auth.py            # signup proxy, session validation
        dashboard.py       # Phase 10 placeholder stub
    middleware/
      cf_access.py         # MODIFY: exempt /api/client/* paths
    models/
      client_user.py       # NEW: links Supabase Auth UUID to client_id
      __init__.py          # MODIFY: export ClientUser, ClientUserRole
    services/
      supabase_service.py  # NEW: server-side Supabase admin client wrapper
    config.py              # MODIFY: add SUPABASE_URL, SUPABASE_SERVICE_KEY, SUPABASE_JWT_SECRET, SUPABASE_ANON_KEY
    main.py                # MODIFY: register client_api router, update CORS allow_headers
  alembic/versions/
    011_client_users_table.py  # NEW: client_users table + indexes
    012_rls_policies.py        # NEW: RLS policies per table for authenticated role
    013_tenant_indexes.py      # NEW: composite indexes for high-volume tables

frontend/
  src/
    lib/
      supabase.ts          # NEW: Supabase client initialization
    api/
      client-auth.ts       # NEW: Supabase Auth calls (signup, login, reset)
    stores/
      clientAuthStore.ts   # NEW: Zustand store for client auth state
    hooks/
      useClientAuth.ts     # NEW: auth state management hook
    pages/
      client/              # NEW: client-facing pages
        ClientLoginPage.tsx
        ClientSignupPage.tsx
        ClientResetPasswordPage.tsx
  .env                     # MODIFY: add VITE_SUPABASE_URL, VITE_SUPABASE_ANON_KEY
```

### Pattern 1: Dual Auth Dependencies (FastAPI)

**What:** Two separate FastAPI dependency functions for operator vs client authentication.
**When to use:** Every protected endpoint must use one or the other, never both.
**Recommendation (D-03):** Use path prefix `/api/client/*` for all client endpoints. This is cleaner than middleware-level role detection because: (a) CF Access exemption is path-based, (b) rate limiting can be configured per prefix, (c) CORS can be tightened per route group.

```python
# backend/app/api/deps.py

# EXISTING: Operator auth (cookie-based, unchanged)
async def get_current_user(request: Request, session: AsyncSession = Depends(get_db)) -> User:
    token = request.cookies.get("session_token")
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    # ... existing session validation ...
    return user

# NEW: Client auth (Supabase JWT)
async def get_current_client_user(
    request: Request,
    session: AsyncSession = Depends(get_db),
) -> "ClientUser":
    """Validate Supabase Auth JWT from Authorization header.
    Returns ClientUser with client_id for tenant scoping."""
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    token = auth_header.split(" ", 1)[1]
    try:
        payload = jwt.decode(
            token,
            settings.SUPABASE_JWT_SECRET,
            algorithms=["HS256"],
            audience="authenticated",
        )
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    supabase_uid = payload.get("sub")
    if not supabase_uid:
        raise HTTPException(status_code=401, detail="Invalid token claims")
    
    # Check email is verified
    email_confirmed = payload.get("email_confirmed_at")
    if not email_confirmed:
        raise HTTPException(status_code=403, detail="Email not verified")
    
    # Lookup ClientUser by Supabase UUID
    result = await session.execute(
        select(ClientUser).where(ClientUser.supabase_uid == supabase_uid)
    )
    client_user = result.scalar_one_or_none()
    if not client_user or not client_user.is_active:
        raise HTTPException(status_code=401, detail="User not found")
    
    # Attach tenant context to request state for downstream use
    request.state.tenant_id = client_user.client_id
    return client_user
```

**Source:** JWT validation pattern from [Supabase + FastAPI guide](https://dev.to/zwx00/validating-a-supabase-jwt-locally-with-python-and-fastapi-59jf). Key parameters: `audience="authenticated"`, `algorithms=["HS256"]`.

### Pattern 2: Tenant-Scoped Database Session

**What:** A dependency that wraps the DB session to set a PostgreSQL session variable for RLS.
**When to use:** For client-facing endpoints where RLS should be active as defense-in-depth.
**Recommendation (D-06):** Use `SET app.current_tenant` via backend (not `auth.uid()` + JOIN). Rationale: the backend connects as `postgres` role which bypasses RLS anyway. The session variable approach is simpler, has no JOIN overhead, and the primary defense is the application-level filtering in the dependency chain. RLS with `app.current_tenant` is purely defense-in-depth.

```python
# backend/app/api/deps.py

async def get_db_tenant(
    request: Request,
    session: AsyncSession = Depends(get_db),
) -> AsyncSession:
    """Set tenant context in PostgreSQL session for RLS enforcement.
    Must be used AFTER get_current_client_user has set request.state.tenant_id."""
    tenant_id = getattr(request.state, "tenant_id", None)
    if tenant_id is None:
        raise HTTPException(status_code=500, detail="Tenant context not set")
    
    # set_config third param = true = local to current transaction
    # Resets automatically when transaction ends. Safe with connection pooling.
    await session.execute(
        text("SELECT set_config('app.current_tenant', :tid, true)"),
        {"tid": str(tenant_id)},
    )
    return session
```

**Critical:** Always use `true` (transaction-local) as third parameter. `false` (session scope) leaks tenant context across pooled connections.

### Pattern 3: Client Users Table (Linking Supabase Auth to Tenant)

**What:** A bridge table mapping Supabase Auth user UUIDs to the existing `clients.id` (tenant boundary).
**Why:** Supabase Auth manages credentials. The application maps each user to their tenant.

```python
# backend/app/models/client_user.py
import enum
from sqlalchemy import String, ForeignKey, Enum as SqlEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .base import Base, TimestampMixin

class ClientUserRole(str, enum.Enum):
    OWNER = "owner"      # Created the account, full access
    MEMBER = "member"    # Future: invited team members (v3.x MULTI-01)

class ClientUser(TimestampMixin, Base):
    __tablename__ = "client_users"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    supabase_uid: Mapped[str] = mapped_column(
        String(36), unique=True, index=True  # Supabase Auth UUID
    )
    client_id: Mapped[int] = mapped_column(
        ForeignKey("clients.id", ondelete="CASCADE"), index=True
    )
    email: Mapped[str] = mapped_column(String(255))
    name: Mapped[str] = mapped_column(String(255))
    role: Mapped[ClientUserRole] = mapped_column(
        SqlEnum(ClientUserRole), default=ClientUserRole.OWNER
    )
    is_active: Mapped[bool] = mapped_column(default=True)
    
    client: Mapped["Client"] = relationship()
```

### Pattern 4: Custom Access Token Hook (Supabase)

**What:** PostgreSQL function in Supabase that injects `client_id` into JWT `app_metadata` on token issuance.
**Why:** Enables RLS policies to access tenant ID directly from JWT without extra DB lookups.
**When:** Configured in Supabase Dashboard > Authentication > Hooks (Beta).
**Important:** This CANNOT be deployed via Alembic. It must be run in Supabase SQL Editor and enabled in the Dashboard manually. This is a documented prerequisite (blocker in STATE.md).

```sql
-- Run in Supabase SQL editor (NOT via Alembic -- Supabase Auth infrastructure)
CREATE OR REPLACE FUNCTION public.custom_access_token_hook(event jsonb)
RETURNS jsonb
LANGUAGE plpgsql
STABLE
AS $$
DECLARE
    claims jsonb;
    tenant_id int;
BEGIN
    -- Lookup client_id for this user
    SELECT cu.client_id INTO tenant_id
    FROM public.client_users cu
    WHERE cu.supabase_uid = (event->>'user_id')::text;
    
    IF tenant_id IS NOT NULL THEN
        claims := event->'claims';
        
        -- Ensure app_metadata exists
        IF jsonb_typeof(claims->'app_metadata') IS NULL THEN
            claims := jsonb_set(claims, '{app_metadata}', '{}');
        END IF;
        
        -- Add client_id to app_metadata (immutable by user, safe for RLS)
        claims := jsonb_set(claims, '{app_metadata, client_id}', to_jsonb(tenant_id));
        
        -- Write back
        event := jsonb_set(event, '{claims}', claims);
    END IF;
    
    RETURN event;
END;
$$;

-- Grant permissions (REQUIRED -- supabase_auth_admin must access client_users)
GRANT ALL ON TABLE public.client_users TO supabase_auth_admin;
REVOKE ALL ON TABLE public.client_users FROM authenticated, anon, public;
GRANT EXECUTE ON FUNCTION public.custom_access_token_hook TO supabase_auth_admin;
REVOKE EXECUTE ON FUNCTION public.custom_access_token_hook FROM authenticated, anon, public;
```

**Source:** [Supabase Custom Access Token Hook docs](https://supabase.com/docs/guides/auth/auth-hooks/custom-access-token-hook)

### Pattern 5: RLS Policies for Tenant Isolation

**What:** PostgreSQL RLS policies using session variable for tenant restriction.
**Strategy:** Policies target the `authenticated` role (used by Supabase PostgREST). The `postgres` role used by the backend BYPASSES these policies.

```sql
-- For tables with client_id column (14 tables)
CREATE POLICY tenant_isolation_{table} ON {table}
    FOR ALL
    TO authenticated
    USING (client_id = current_setting('app.current_tenant', true)::int)
    WITH CHECK (client_id = current_setting('app.current_tenant', true)::int);
```

**Tables requiring policies (14 with client_id):**
`domains`, `endpoints`, `alerts`, `monitor_results`, `monitor_configs`, `access_logs`, `log_detections`, `technologies`, `cve_findings`, `cloudflare_snapshots`, `ai_summaries`, `reports`, `security_scores`, `email_logs`

**Tables with special handling:**
- `client_users` -- policy uses `supabase_uid = current_setting('request.jwt.claim.sub', true)`
- `clients` -- policy restricts to own tenant: `id = current_setting('app.current_tenant', true)::int`

**Tables excluded from tenant policies (operator-only):**
- `users` -- operator accounts only
- `sessions` -- operator sessions only
- `operator_settings` -- operator config only
- `audit_logs` -- operator audit trail only

**Performance:** Always wrap function calls in SELECT per Supabase docs (94.97% improvement). Add `TO authenticated` role specifier (99.78% improvement). Ensure indexes exist on `client_id` columns.

**Source:** [Supabase RLS docs](https://supabase.com/docs/guides/database/postgres/row-level-security), [Crunchy Data blog](https://www.crunchydata.com/blog/row-level-security-for-tenants-in-postgres)

### Pattern 6: Celery Tenant-Scoped Task

**What:** Every Celery task processes tenant data with `client_id` as explicit boundary.
**Status:** Existing pattern already works (see `uptime.py`). Minimal changes needed.

```python
# Enhancement per D-10: add assert guard before persisting
def store_result(db, client_id: int, monitor_type: str, target: str, **kwargs):
    assert client_id is not None, "client_id must be set before storing results"
    # ... existing store logic ...
```

The existing pattern of `for client in clients:` with per-client processing is already correct. The enhancement is:
1. Add `assert client_id` before `store_result`, `create_or_escalate_alert`, and similar persist functions
2. Wrap per-client logic in try/except so one tenant's error does not stop others

### Pattern 7: Frontend Supabase Auth (React SPA)

**What:** Initialize Supabase client for client authentication flows.
**Why:** Handles PKCE flow, token refresh, localStorage persistence automatically.

```typescript
// frontend/src/lib/supabase.ts
import { createClient } from '@supabase/supabase-js'

const supabaseUrl = import.meta.env.VITE_SUPABASE_URL
const supabaseAnonKey = import.meta.env.VITE_SUPABASE_ANON_KEY

export const supabase = createClient(supabaseUrl, supabaseAnonKey, {
  auth: {
    autoRefreshToken: true,
    persistSession: true,
    detectSessionInUrl: true,  // Required for email confirmation redirect
  }
})
```

```typescript
// frontend/src/hooks/useClientAuth.ts
import { useEffect } from 'react'
import { supabase } from '@/lib/supabase'
import { useClientAuthStore } from '@/stores/clientAuthStore'

export function useClientAuth() {
  const { setSession, setLoading } = useClientAuthStore()

  useEffect(() => {
    setLoading(true)
    supabase.auth.getSession().then(({ data: { session } }) => {
      setSession(session)
      setLoading(false)
    })

    const { data: { subscription } } = supabase.auth.onAuthStateChange(
      (_event, session) => {
        setSession(session)
      }
    )

    return () => subscription.unsubscribe()
  }, [])
}
```

**Auth flows from frontend:**
- **Signup:** `supabase.auth.signUp({ email, password, options: { emailRedirectTo, data: { name } } })`
- **Login:** `supabase.auth.signInWithPassword({ email, password })`
- **Logout:** `supabase.auth.signOut()`
- **Password reset request:** `supabase.auth.resetPasswordForEmail(email, { redirectTo: '/reset-password' })`
- **Password update:** `supabase.auth.updateUser({ password: newPassword })`
- **Get access token:** `(await supabase.auth.getSession()).data.session?.access_token`

**Source:** [Supabase Auth with React](https://supabase.com/docs/guides/auth/quickstarts/react), [Password-based Auth](https://supabase.com/docs/guides/auth/passwords)

### Pattern 8: CF Access Middleware Modification

**What:** Exempt client-facing API paths from CF Access JWT validation.
**Why:** Client users authenticate via Supabase Auth, not Cloudflare Access. CF Access protects the operator dashboard only.
**Critical:** This is the most significant security architecture change in this phase.

```python
# backend/app/middleware/cf_access.py (modification)
EXEMPT_PATHS = {"/health"}
EXEMPT_PREFIXES = ("/api/client/",)  # Client endpoints use Supabase Auth, not CF Access

class CloudflareAccessMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # Skip validation in dev or for exempt paths/prefixes
        if not settings.CF_AUD_TAG or request.url.path in EXEMPT_PATHS:
            return await call_next(request)
        
        # NEW: Exempt client API routes (authenticated by Supabase JWT instead)
        if any(request.url.path.startswith(p) for p in EXEMPT_PREFIXES):
            return await call_next(request)
        
        # ... existing CF Access JWT validation ...
```

**Security implication:** Client API endpoints are no longer behind Cloudflare Access zero-trust. They are protected by:
1. Supabase Auth JWT validation (dependency `get_current_client_user`)
2. Rate limiting (slowapi with CF-Connecting-IP)
3. RLS policies (defense-in-depth)
4. Application-level tenant scoping

### Anti-Patterns to Avoid

- **Shared auth dependency for both user types:** NEVER create a single dependency that tries to detect "is this a cookie or JWT?" and handle both. Use separate dependency functions on separate route groups.
- **Trusting client_id from JWT without backend validation:** Always verify the `client_id` from JWT `app_metadata` matches the `client_users` table. The JWT claim is a cache -- the source of truth is the database.
- **Global Celery tasks without per-client try/except:** If one tenant's data causes an error, all subsequent tenants in the loop get skipped. Always isolate per tenant.
- **Using `set_config('app.current_tenant', ..., false)` (session scope):** Use `true` (local/transaction scope) so the setting resets automatically when the transaction ends. Session scope leaks tenant context across pooled connections.
- **Forgetting to add RLS policy to new tables:** Every new table with `client_id` must have an RLS policy in the same migration that creates the table.
- **Exempting all /api/ paths from CF Access:** Only exempt `/api/client/*`. Operator routes (`/api/auth/*`, `/api/clients/*`, etc.) MUST remain behind CF Access.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| User signup flow | Custom email verification, password hashing, token generation | Supabase Auth (`auth.signUp()`) | Email templates, rate limiting, PKCE flow, token rotation all built-in. Hundreds of edge cases. |
| Password reset | Custom reset token generation, email sending, token validation | Supabase Auth (`auth.resetPasswordForEmail()`) | Secure token generation, expiry, single-use tokens, redirect handling. |
| JWT validation | Custom JWT parsing, signature verification, claim extraction | PyJWT (`jwt.decode()`) with HS256 + audience check | Already in requirements.txt. Sub-millisecond local validation. |
| Session persistence (client) | Custom localStorage token management, refresh logic | `@supabase/supabase-js` `onAuthStateChange` | Auto-refreshes tokens, handles tab focus, race conditions with concurrent refreshes. |
| RLS policies | Application-only filtering without database enforcement | PostgreSQL `CREATE POLICY` + `FORCE ROW LEVEL SECURITY` | Database-level enforcement cannot be bypassed by application bugs (defense-in-depth). |
| Custom JWT claims | Backend-side claim injection, custom JWT signing | Supabase Custom Access Token Hook (PostgreSQL function) | Runs inside Supabase Auth pipeline, no extra network call, claims always fresh on token issuance. |

**Key insight:** Supabase Auth provides the entire client authentication lifecycle (signup, verification, login, session, password reset) as a managed service. The backend only needs to (a) validate JWTs, (b) maintain the `client_users` bridge table, and (c) enforce tenant scoping on queries.

## Common Pitfalls

### Pitfall 1: Backend Postgres Role Bypasses RLS

**What goes wrong:** Developer writes RLS policies and assumes all queries are filtered. Backend connects as `postgres` role which has `bypassrls` -- no filtering happens for backend queries.
**Why it happens:** Supabase's `postgres` role (used in connection strings) has superuser-like privileges including RLS bypass.
**How to avoid:** Application-level filtering is the PRIMARY defense. RLS is defense-in-depth. Every query in client-facing endpoints MUST include `.where(Model.client_id == tenant_id)`.
**Warning signs:** Tests pass with RLS disabled (they connect as postgres too). Must test RLS separately with `SET ROLE authenticated`.

### Pitfall 2: set_config Scope Leaking Between Requests

**What goes wrong:** Using `set_config('app.current_tenant', '5', false)` (session scope) means the tenant ID persists across transactions on the same connection. If connection is returned to pool and reused by another request, wrong tenant.
**Why it happens:** Confusion between `true` (local to transaction) and `false` (session scope).
**How to avoid:** ALWAYS use `true` as the third parameter. Value resets when transaction ends.
**Warning signs:** Intermittent data leakage in production under load (hard to reproduce in dev).

### Pitfall 3: Supabase Custom Access Token Hook Not Configured

**What goes wrong:** JWT tokens don't contain `client_id` in `app_metadata`, so RLS policies checking JWT claims fail. All authenticated requests return empty results.
**Why it happens:** Hook requires manual configuration in Supabase Dashboard. Not deployable via Alembic.
**How to avoid:** Document hook setup as a manual prerequisite. Create function via SQL editor. Configure in Dashboard > Auth > Hooks.
**Warning signs:** `app_metadata.client_id` is null in JWT payload when decoded.

### Pitfall 4: Celery Task Missing client_id Guard

**What goes wrong:** A new task queries all clients' data without filtering, potentially mixing results.
**Why it happens:** Developer follows "check all" pattern without per-client isolation.
**How to avoid:** Code review rule: every Celery task that touches tenant data MUST either (a) receive `client_id` as a parameter, or (b) loop over clients with per-client try/except. D-10 adds `assert client_id` guard.
**Warning signs:** Task function signature doesn't include `client_id` but queries tables with `client_id` column.

### Pitfall 5: Race Condition During Client Signup

**What goes wrong:** Supabase Auth user is created but `client_users` and `clients` records are not created atomically. If backend fails after Supabase Auth signup, user exists in Supabase but has no tenant.
**Why it happens:** Two separate systems (Supabase Auth + application DB) need to stay in sync.
**How to avoid:** Signup flow: (1) Create `clients` row + `client_users` row in application DB first. (2) Then call Supabase Auth admin API `create_user` with `app_metadata: {client_id: X}`. (3) If Supabase call fails, rollback DB. Orphan DB rows are easier to clean up than orphan Supabase Auth users.
**Warning signs:** Users reporting "account created but can't log in" or "no data in dashboard."

### Pitfall 6: Missing Composite Index on High-Volume Tables

**What goes wrong:** RLS policy `USING (client_id = ...)` performs sequential scan on `monitor_results` or `access_logs`.
**Why it happens:** RLS adds an implicit WHERE clause. Without proper index, full table scan per query.
**How to avoid:** Verify composite indexes exist. `access_logs` already has `(client_id, logged_at)` and `(client_id, source_ip)`. `monitor_results` needs `(client_id, checked_at)` composite.
**Warning signs:** Dashboard queries taking 5+ seconds after 1 month of data.

### Pitfall 7: CORS Missing Authorization Header

**What goes wrong:** Frontend sends `Authorization: Bearer <token>` but CORS blocks it because `Authorization` is not in `allow_headers`.
**Why it happens:** Existing CORS config only allows `Content-Type`, `Accept`, `Cookie`.
**How to avoid:** Add `"Authorization"` to `allow_headers` in FastAPI CORS middleware in `main.py`.
**Warning signs:** Browser console shows CORS preflight error on client API endpoints.

### Pitfall 8: Supabase Site URL Not Configured

**What goes wrong:** Email verification and password reset links redirect to `localhost:3000` instead of production URL.
**Why it happens:** Supabase default Site URL is `localhost:3000`. Must be changed in Dashboard.
**How to avoid:** Configure Site URL in Supabase Dashboard > Auth > URL Configuration to production domain. Register all redirect URLs (email confirm, password reset).
**Warning signs:** Users clicking email links get redirected to localhost.

### Pitfall 9: CF Access Blocking Client Requests in Production

**What goes wrong:** Client API calls fail with 403 "Missing CF Access token" in production.
**Why it happens:** CloudflareAccessMiddleware validates ALL requests. Client users don't have CF Access tokens.
**How to avoid:** Modify `EXEMPT_PREFIXES` in cf_access.py to include `/api/client/`. Test in production-like environment before deploy.
**Warning signs:** All client API calls return 403 in production but work locally (where CF_AUD_TAG is empty).

## Index Inventory

Tables with `client_id` and their current index status:

| Table | Single Index | Composite Index | Action Needed |
|-------|-------------|-----------------|---------------|
| alerts | `ix_alerts_client_id` (mig 002) | None | OK for now (<50 clients) |
| monitor_results | `ix_monitor_results_client_id` (mig 003) | None | ADD `(client_id, checked_at)` |
| access_logs | `ix_access_logs_client_id` (mig 004) | `(client_id, logged_at)`, `(client_id, source_ip)` (model) | Already good |
| log_detections | `ix_log_detections_client_id` (mig 004) | None | OK for now |
| technologies | `ix_technologies_client_id` (mig 004) | None | OK for now |
| cve_findings | `ix_cve_findings_client_id` (mig 004) | None | OK for now |
| ai_summaries | `ix_ai_summaries_client_id` (mig 004) | None | OK for now |
| reports | `ix_reports_client_id` (mig 005) | None | OK for now |
| security_scores | `ix_security_scores_client_id` (mig 005) | None | OK for now |
| domains | Via FK (no explicit index) | None | OK (small table) |
| endpoints | Via FK (no explicit index) | None | OK (small table) |
| cloudflare_snapshots | Via FK (no explicit index) | None | OK for now |
| monitor_configs | `unique=True` on client_id | N/A (one row per client) | OK |
| email_logs | Via FK (no explicit index) | None | ADD `(client_id, sent_at)` if high volume |

**Priority additions (migration 013):** `monitor_results(client_id, checked_at)` -- this is the highest volume table.

## Code Examples

### Example 1: Config Extensions

```python
# backend/app/config.py (additions)
class Settings(BaseSettings):
    # ... existing settings ...
    
    # Supabase Auth (Phase 9)
    SUPABASE_URL: str = ""
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_SERVICE_KEY: str = ""  # For admin operations (create_user) -- NEVER expose
    SUPABASE_JWT_SECRET: str = ""   # For local JWT validation
```

Add to `_validate_production_config()`:
```python
if not settings.SUPABASE_JWT_SECRET:
    print("FATAL: SUPABASE_JWT_SECRET is not set.", file=sys.stderr)
    sys.exit(1)
if not settings.SUPABASE_URL:
    print("FATAL: SUPABASE_URL is not set.", file=sys.stderr)
    sys.exit(1)
```

### Example 2: Signup Service (Atomic Operation -- D-02)

```python
# backend/app/services/supabase_service.py
from supabase import create_client

class SupabaseAdminService:
    def __init__(self):
        self.client = create_client(
            settings.SUPABASE_URL,
            settings.SUPABASE_SERVICE_KEY,  # service_role key for admin ops
        )
    
    async def create_client_user(
        self, email: str, password: str, name: str, db: AsyncSession
    ) -> tuple[Client, ClientUser]:
        """Atomic signup: DB records first, then Supabase Auth.
        Rollback DB if Supabase fails."""
        
        # Step 1: Create Client (tenant) in application DB
        client = Client(name=name, email=email, setup_status="pending")
        db.add(client)
        await db.flush()  # Get client.id without committing
        
        # Step 2: Create Supabase Auth user with app_metadata
        try:
            auth_response = self.client.auth.admin.create_user({
                "email": email,
                "password": password,
                "email_confirm": False,  # User must verify email
                "app_metadata": {"client_id": client.id},
            })
        except Exception as e:
            await db.rollback()
            raise ValueError(f"Failed to create auth user: {e}")
        
        supabase_uid = auth_response.user.id
        
        # Step 3: Create ClientUser bridge record
        client_user = ClientUser(
            supabase_uid=supabase_uid,
            client_id=client.id,
            email=email,
            name=name,
            role=ClientUserRole.OWNER,
        )
        db.add(client_user)
        await db.commit()
        
        return client, client_user
```

### Example 3: CORS Update

```python
# backend/app/main.py (modification)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Accept", "Cookie", "Authorization"],  # Added Authorization
)
```

### Example 4: Client API Router Registration

```python
# backend/app/main.py (additions)
from app.api.client_api import router as client_api_router

# After existing router registrations
app.include_router(client_api_router)  # prefix="/api/client" defined in router
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| get_user() for JWT validation | Local JWT decode with PyJWT | 2024+ | Eliminates ~50-600ms network round-trip per request |
| Manual token refresh | supabase-js autoRefreshToken | supabase-js v2.x | Automatic, handles race conditions |
| Schema-per-tenant | Shared DB + RLS | Industry standard | Simpler ops, easier migrations, well-supported by Supabase |
| Application-only filtering | RLS as defense-in-depth | Supabase default | Database-level enforcement prevents application bugs from leaking data |

**Deprecated/outdated:**
- `supabase-py` v1.x: Replaced by `supabase` v2.x Python package
- `@supabase/supabase-js` v1.x: v2.x has different API (no more `.session()`)
- `python-jose` for JWT: PyJWT is simpler and already in the project

## Open Questions

1. **Cloudflare Access for client routes**
   - What we know: CF Access currently protects all routes. Client users can't use CF Access.
   - What's unclear: Should the Cloudflare Access Application be reconfigured to only protect `/admin/*` paths? Or is the middleware-level exemption sufficient?
   - Recommendation: Middleware-level exemption is sufficient for now. CF Access Application can remain on the full domain -- the middleware handles path-level decisions. Document this for Phase 13 security audit.

2. **Supabase custom access token hook timing**
   - What we know: Hook must be configured manually in Supabase Dashboard. The SQL function must exist before enabling.
   - What's unclear: Does the hook work correctly when `client_users` table is initially empty?
   - Recommendation: Create the function early (migration-adjacent SQL). Enable in Dashboard after first `client_users` row exists. Test with a manual signup.

3. **Email template customization**
   - What we know: Supabase provides default email templates for verification and password reset.
   - What's unclear: How to customize email templates to match Cyphron branding.
   - Recommendation: Use Supabase Dashboard > Auth > Email Templates for basic customization. Full branding customization can wait until Phase 11 (onboarding).

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python | Backend | Yes | 3.14.3 | -- |
| PyJWT | JWT validation | Yes | 2.12.1 | -- |
| FastAPI | API framework | Yes | 0.135.1 | -- |
| SQLAlchemy | ORM | Yes | 2.0.48 | -- |
| Alembic | Migrations | Yes | 1.18.4 | -- |
| Celery | Background tasks | Yes | 5.6.2 | -- |
| Node.js/npm | Frontend build | Yes | (available) | -- |
| supabase (Python) | Admin API calls | No (not installed) | -- | Install: `pip install supabase>=2.28.0` |
| @supabase/supabase-js | Frontend auth | No (not installed) | -- | Install: `npm install @supabase/supabase-js` |
| Supabase project | Auth + DB | Yes (configured) | -- | Already in use since Phase 6 |
| Redis | Celery broker | Yes (Docker container) | -- | -- |

**Missing dependencies with no fallback:**
- None blocking. Both `supabase` (Python) and `@supabase/supabase-js` are simple installs.

**Missing dependencies with fallback:**
- None. All required dependencies are installable.

**Manual prerequisites (Dashboard config -- not automatable):**
1. Supabase Dashboard > Auth > URL Configuration > Site URL = production domain
2. Supabase Dashboard > Auth > URL Configuration > Redirect URLs = add confirm + reset URLs
3. Supabase Dashboard > Auth > Hooks > Custom Access Token = enable + select function
4. Get `SUPABASE_JWT_SECRET` from Supabase Dashboard > Settings > API > JWT Secret

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest 8.3.5 + pytest-asyncio 0.26.0 |
| Config file | `backend/pyproject.toml` [tool.pytest.ini_options] |
| Quick run command | `cd backend && python -m pytest tests/ -x --timeout=30` |
| Full suite command | `cd backend && python -m pytest tests/ --timeout=30 -v` |

### Phase Requirements -> Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| TENANT-01 | RLS blocks cross-tenant SELECT/INSERT/UPDATE/DELETE | integration | `pytest tests/test_rls_isolation.py -x` | Wave 0 |
| TENANT-02 | Client endpoint returns 403/empty for wrong tenant | integration | `pytest tests/test_tenant_api.py -x` | Wave 0 |
| TENANT-03 | Celery task with wrong client_id does not contaminate | unit | `pytest tests/test_celery_tenant.py -x` | Wave 0 |
| TENANT-04 | Indexes exist on high-volume tables | migration test | `pytest tests/test_tenant_indexes.py -x` | Wave 0 |
| AUTH-01 | Client signup creates Supabase user + DB records | unit (mocked Supabase) | `pytest tests/test_client_signup.py -x` | Wave 0 |
| AUTH-02 | Unverified email gets 403 on protected endpoint | unit | `pytest tests/test_client_auth.py::test_unverified_email -x` | Wave 0 |
| AUTH-03 | Password reset flow (mocked Supabase) | unit | `pytest tests/test_client_auth.py::test_password_reset -x` | Wave 0 |
| AUTH-04 | JWT with valid session returns user data | unit | `pytest tests/test_client_auth.py::test_jwt_session -x` | Wave 0 |
| AUTH-05 | Operator cookie on client endpoint = 401, JWT on operator endpoint = 401 | integration | `pytest tests/test_dual_auth.py -x` | Wave 0 |

### Sampling Rate

- **Per task commit:** `cd backend && python -m pytest tests/ -x --timeout=30`
- **Per wave merge:** `cd backend && python -m pytest tests/ --timeout=30 -v`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps

- [ ] `tests/test_rls_isolation.py` -- tests RLS policies with SET ROLE authenticated (TENANT-01)
- [ ] `tests/test_tenant_api.py` -- tests client API endpoint tenant scoping (TENANT-02)
- [ ] `tests/test_celery_tenant.py` -- tests Celery task isolation (TENANT-03)
- [ ] `tests/test_client_signup.py` -- tests atomic signup flow with mocked Supabase (AUTH-01)
- [ ] `tests/test_client_auth.py` -- tests JWT validation, email verification check, password reset (AUTH-02, AUTH-03, AUTH-04)
- [ ] `tests/test_dual_auth.py` -- tests auth separation: operator cookies vs client JWT (AUTH-05)

**Note:** RLS tests are challenging because the test suite uses SQLite in-memory (see `conftest.py`). RLS tests require PostgreSQL. Options: (a) separate test file that connects to a test Supabase/PostgreSQL instance, (b) test RLS via SQL assertions rather than HTTP endpoints, (c) skip RLS unit tests and rely on manual/e2e testing. Recommended: option (b) -- SQL-level assertions in a dedicated test that runs against PostgreSQL.

## Sources

### Primary (HIGH confidence)
- [Supabase Custom Access Token Hook docs](https://supabase.com/docs/guides/auth/auth-hooks/custom-access-token-hook) - Hook SQL function structure, input/output format, grant permissions
- [Supabase Row Level Security docs](https://supabase.com/docs/guides/database/postgres/row-level-security) - Policy syntax, auth.uid(), auth.jwt(), performance optimization (wrap in SELECT, specify roles, add indexes)
- [Supabase Password-based Auth docs](https://supabase.com/docs/guides/auth/passwords) - signUp, signInWithPassword, resetPasswordForEmail, email confirmation config
- [Supabase User Sessions docs](https://supabase.com/docs/guides/auth/sessions) - Token structure (access_token + refresh_token), auto-refresh, persistence
- Existing codebase analysis: `backend/app/models/`, `backend/app/api/deps.py`, `backend/app/middleware/cf_access.py`, `backend/alembic/versions/010_enable_rls_all_tables.py`

### Secondary (MEDIUM confidence)
- [Supabase + FastAPI JWT validation](https://dev.to/zwx00/validating-a-supabase-jwt-locally-with-python-and-fastapi-59jf) - PyJWT decode pattern: audience="authenticated", algorithms=["HS256"]
- [Crunchy Data: RLS for Tenants](https://www.crunchydata.com/blog/row-level-security-for-tenants-in-postgres) - current_setting pattern for multi-tenant RLS
- [Supabase API Keys docs](https://supabase.com/docs/guides/api/api-keys) - service_role key bypasses RLS, postgres role has bypassrls attribute

### Tertiary (LOW confidence)
- None -- all critical claims verified with official docs.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - Versions verified via npm/pip, official SDKs
- Architecture: HIGH - Patterns verified against official Supabase docs and existing codebase analysis
- RLS implementation: HIGH - Verified against Supabase official docs + PostgreSQL documentation
- Auth flow: HIGH - Supabase official docs for signUp/signIn/resetPassword
- CF Access modification: MEDIUM - Logical extrapolation from existing middleware; needs production testing
- Pitfalls: HIGH - Multiple sources confirm each pitfall (official docs + community reports)

**Research date:** 2026-04-06
**Valid until:** 2026-05-06 (30 days -- Supabase Auth stable, RLS is PostgreSQL core feature)
