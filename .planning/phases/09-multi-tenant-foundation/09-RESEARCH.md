# Phase 9: Multi-Tenant Foundation - Research

**Researched:** 2026-04-06
**Domain:** Multi-tenancy (RLS), Dual Authentication (Supabase Auth + Cookie Sessions), Celery Tenant Isolation
**Confidence:** HIGH

## Summary

Phase 9 transforms Cyphron from a single-operator tool into a multi-tenant SaaS platform. The core challenge is threefold: (1) enforce data isolation at the database level using PostgreSQL Row-Level Security with Supabase, (2) add a second authentication system (Supabase Auth for client users) alongside the existing operator cookie auth, and (3) ensure background Celery tasks never leak data between tenants.

The critical architectural insight is that the backend connects to Supabase as the `postgres` role (via session mode pooler on port 5432), which has `bypassrls` privilege. This means RLS alone does NOT protect against bugs in application code -- the backend must implement a dual strategy: (a) application-level tenant scoping on every query via SQLAlchemy (defense in depth), and (b) RLS policies that protect against Supabase REST API access and serve as a second enforcement layer. For client-facing endpoints authenticated via Supabase Auth JWT, the backend can SET ROLE to `authenticated` and set JWT claims to activate RLS. For operator endpoints (existing cookie auth), the backend continues as `postgres` role with application-level filtering.

**Primary recommendation:** Use a hybrid approach -- application-level `client_id` filtering (already partially exists in all queries) as the primary enforcement layer, supplemented by RLS policies with `FORCE ROW LEVEL SECURITY` for defense-in-depth. Do NOT rely solely on RLS because the `postgres` role bypasses it. For Supabase Auth, use `@supabase/supabase-js` on the frontend for signup/login/reset flows, and PyJWT on the backend to validate JWTs from the `Authorization: Bearer` header.

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| TENANT-01 | All tables apply RLS restricting access to authenticated tenant | RLS policies using `app.current_tenant` session variable + `FORCE ROW LEVEL SECURITY` on all tables (migration 010 already enables RLS). Custom access token hook adds `client_id` to JWT `app_metadata`. |
| TENANT-02 | Every API endpoint validates resource belongs to authenticated tenant | SQLAlchemy-level `get_db_tenant` dependency that adds `.where(Model.client_id == current_tenant_id)` to all queries. Dual dependency: `get_current_client_user` for client endpoints, `get_current_user` (existing) for operator endpoints. |
| TENANT-03 | Celery tasks process data scoped per tenant without cross-contamination | Explicit `client_id` parameter on every task invocation. `get_sync_db_for_tenant(client_id)` wrapper that sets session variable before queries. Never use global "process all clients" without per-client error isolation. |
| TENANT-04 | Indexes on `tenant_id` (client_id) for high-volume tables | Composite indexes on `(client_id, checked_at)` for `monitor_results`, `(client_id, logged_at)` for `access_logs`. Some already exist -- verify and add missing ones. |
| AUTH-01 | User signup with email/password | `@supabase/supabase-js` `auth.signUp()` on frontend. Backend creates corresponding `client_users` record linking Supabase Auth UUID to `client_id`. |
| AUTH-02 | Email verification after signup | Supabase Auth handles email verification natively (Confirm Email enabled by default). No custom code needed -- session is null until email confirmed. |
| AUTH-03 | Password reset via email link | `supabase.auth.resetPasswordForEmail()` on frontend + `supabase.auth.updateUser({password})` after redirect. Redirect URL configured in Supabase dashboard. |
| AUTH-04 | Session persists after browser refresh | `@supabase/supabase-js` stores tokens in localStorage by default. `onAuthStateChange` listener re-establishes session on page load. Access token auto-refreshes via refresh token. |
| AUTH-05 | Operator (admin) and client auth separated with distinct roles | Operators use existing cookie-based sessions (`/api/auth/*`). Clients use Supabase Auth JWT via `Authorization: Bearer` header on `/api/client/*` routes. Different FastAPI dependency functions for each auth path. |
</phase_requirements>

## Standard Stack

### Core (Backend - New Dependencies)

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| PyJWT | 2.12.1 | Decode/validate Supabase Auth JWTs on backend | Already installed. Lightweight, no need for full supabase-py SDK for JWT validation only. |
| supabase (Python) | 2.28.3 | Server-side Supabase client for admin operations (create_user, set app_metadata) | Official Python SDK. Needed for custom access token hook setup and admin user management. |

### Core (Frontend - New Dependencies)

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| @supabase/supabase-js | 2.101.1 | Client-side Supabase Auth (signup, login, password reset, session management) | Official JS client. Handles PKCE flow, token refresh, localStorage persistence. |

### Existing (No Changes Needed)

| Library | Version | Purpose | Status |
|---------|---------|---------|--------|
| SQLAlchemy | 2.0.48 | ORM + async database access | Already installed. Use event listeners for RLS session variables. |
| FastAPI | 0.135.1 | API framework | Already installed. Add new dependency functions for client auth. |
| Celery | 5.5.3+ | Background task processing | Already installed. Add tenant_id parameter pattern. |
| Alembic | 1.15.2+ | Database migrations | Already installed. New migrations for RLS policies and indexes. |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| PyJWT for backend validation | supabase-py auth.get_user() | get_user() makes HTTP call to Supabase on every request. PyJWT validates locally with just the JWT secret -- faster, no network dependency. Use PyJWT. |
| @supabase/supabase-js for frontend | Custom fetch to Supabase GoTrue API | supabase-js handles PKCE, token refresh, session persistence, auth state changes. Hand-rolling would be error-prone. Use supabase-js. |
| @supabase/ssr | @supabase/supabase-js | @supabase/ssr is for server-rendered frameworks (Next.js, SvelteKit) using cookies. Cyphron is a React SPA -- use supabase-js with localStorage. |

**Installation:**
```bash
# Backend
pip install supabase>=2.28.0

# Frontend
npm install @supabase/supabase-js@^2.101.0
```

## Architecture Patterns

### Recommended Project Structure (New/Modified Files)

```
backend/
  app/
    api/
      deps.py              # MODIFY: add get_current_client_user, get_db_tenant
      client_api/          # NEW: client-facing API routes (separate from operator routes)
        __init__.py
        auth.py            # signup proxy, session validation
        dashboard.py       # client dashboard data (Phase 10 placeholder)
    middleware/
      tenant_context.py    # NEW: extract tenant from JWT, set in request state
    models/
      client_user.py       # NEW: links Supabase Auth UUID to client_id
    services/
      supabase_service.py  # NEW: server-side Supabase client wrapper
    config.py              # MODIFY: add SUPABASE_URL, SUPABASE_SERVICE_KEY, SUPABASE_JWT_SECRET
  alembic/versions/
    011_rls_policies.py        # NEW: RLS policies per table
    012_client_users_table.py  # NEW: client_users table
    013_tenant_indexes.py      # NEW: composite indexes on high-volume tables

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
```

### Pattern 1: Dual Auth Dependencies (FastAPI)

**What:** Two separate FastAPI dependency functions for operator vs client authentication.
**When to use:** Every protected endpoint must use one or the other, never both.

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
    
    # Lookup ClientUser by Supabase UUID
    client_user = await session.execute(
        select(ClientUser).where(ClientUser.supabase_uid == supabase_uid)
    )
    client_user = client_user.scalar_one_or_none()
    if not client_user:
        raise HTTPException(status_code=401, detail="User not found")
    
    # Attach client_id to request state for downstream use
    request.state.tenant_id = client_user.client_id
    return client_user
```

### Pattern 2: Tenant-Scoped Database Session

**What:** A dependency that wraps the DB session to set a PostgreSQL session variable for RLS.
**When to use:** For client-facing endpoints where RLS should be active as defense-in-depth.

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
    
    # Set session variables for RLS (defense-in-depth)
    await session.execute(
        text("SELECT set_config('app.current_tenant', :tid, true)"),
        {"tid": str(tenant_id)},
    )
    return session
```

**Note on `set_config` third parameter:** `true` = local to current transaction (reverts on commit/rollback). This is safe with connection pooling because each request gets a fresh transaction.

### Pattern 3: Client Users Table (Linking Supabase Auth to Tenant)

**What:** A bridge table that maps Supabase Auth user UUIDs to the existing `clients.id` (tenant boundary).
**Why:** Supabase Auth manages user credentials. The application needs to know which tenant each user belongs to.

```python
# backend/app/models/client_user.py
from sqlalchemy import String, ForeignKey, Enum as SqlEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .base import Base, TimestampMixin
import enum

class ClientUserRole(str, enum.Enum):
    OWNER = "owner"      # Created the account, full access
    MEMBER = "member"    # Future: invited team members (v3.x MULTI-01)

class ClientUser(Base, TimestampMixin):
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

**What:** PostgreSQL function in Supabase that adds `client_id` to JWT `app_metadata` on token issuance.
**Why:** Allows RLS policies to access tenant ID directly from JWT without extra DB lookups.
**When:** Configured in Supabase Dashboard > Authentication > Hooks.

```sql
-- Run in Supabase SQL editor (not via Alembic -- this is Supabase Auth infrastructure)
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
        
        -- Add client_id to app_metadata
        claims := jsonb_set(claims, '{app_metadata, client_id}', to_jsonb(tenant_id));
        
        -- Write back
        event := jsonb_set(event, '{claims}', claims);
    END IF;
    
    RETURN event;
END;
$$;

-- Grant permissions to supabase_auth_admin (required)
GRANT ALL ON TABLE public.client_users TO supabase_auth_admin;
REVOKE ALL ON TABLE public.client_users FROM authenticated, anon, public;
GRANT EXECUTE ON FUNCTION public.custom_access_token_hook TO supabase_auth_admin;
REVOKE EXECUTE ON FUNCTION public.custom_access_token_hook FROM authenticated, anon, public;
```

**Dashboard configuration:** Navigate to Authentication > Hooks (Beta) > Custom Access Token > Select `custom_access_token_hook` from dropdown.

### Pattern 5: RLS Policies for Tenant Isolation

**What:** PostgreSQL RLS policies that use either JWT claims or session variables to restrict row access.
**Strategy:** Two policy approaches depending on access path:

```sql
-- For tables with client_id column (most tables)
-- Policy uses app.current_tenant session variable (set by backend)
CREATE POLICY tenant_isolation ON monitor_results
    FOR ALL
    TO authenticated
    USING (client_id = current_setting('app.current_tenant', true)::int);

-- Alternative: use JWT claims directly (for Supabase API access)
CREATE POLICY tenant_isolation_jwt ON monitor_results
    FOR ALL
    TO authenticated
    USING (
        client_id = ((current_setting('request.jwt.claims', true)::jsonb)
            -> 'app_metadata' ->> 'client_id')::int
    );
```

**Important:** The `postgres` role (used by backend) BYPASSES these policies. They protect against:
1. Direct Supabase REST API access (PostgREST uses `authenticated` role)
2. Defense-in-depth when backend does `SET LOCAL ROLE authenticated`

### Pattern 6: Celery Tenant-Scoped Task

**What:** Every Celery task that processes tenant data receives `client_id` as an explicit parameter.
**Why:** Celery workers have no request context -- tenant must be passed explicitly.

```python
# Existing pattern (already used) -- this is GOOD:
@celery_app.task(name="app.monitors.uptime.check_client_endpoints")
def check_client_endpoints(client_id: int):
    with get_sync_db() as db:
        client = get_client_with_relations(db, client_id)
        # ... processes only this client's data ...

# For "check all" tasks -- iterate with per-client isolation:
@celery_app.task(name="app.monitors.uptime.check_all_endpoints")
def check_all_endpoints():
    with get_sync_db() as db:
        clients = get_all_clients_with_relations(db)
        for client in clients:
            try:
                # Each client processed in isolation
                _check_single_client(db, client)
            except Exception as e:
                logger.error("Tenant %d failed: %s", client.id, e)
                # Error does NOT stop processing other tenants
```

### Pattern 7: Frontend Supabase Auth Setup (React SPA)

**What:** Initialize Supabase client for auth operations in the frontend.
**When:** Used for client (non-operator) signup, login, password reset.

```typescript
// frontend/src/lib/supabase.ts
import { createClient } from '@supabase/supabase-js'

const supabaseUrl = import.meta.env.VITE_SUPABASE_URL
const supabaseAnonKey = import.meta.env.VITE_SUPABASE_ANON_KEY

export const supabase = createClient(supabaseUrl, supabaseAnonKey)
```

```typescript
// frontend/src/hooks/useClientAuth.ts
import { useEffect } from 'react'
import { supabase } from '@/lib/supabase'
import { useClientAuthStore } from '@/stores/clientAuthStore'

export function useClientAuth() {
  const { setSession, setLoading } = useClientAuthStore()

  useEffect(() => {
    // Get initial session
    supabase.auth.getSession().then(({ data: { session } }) => {
      setSession(session)
    })

    // Listen for auth changes (login, logout, token refresh)
    const { data: { subscription } } = supabase.auth.onAuthStateChange(
      (_event, session) => {
        setSession(session)
      }
    )

    return () => subscription.unsubscribe()
  }, [])
}
```

### Anti-Patterns to Avoid

- **Shared auth dependency for both user types:** NEVER create a single dependency that tries to detect "is this a cookie or JWT?" and handle both. Use separate dependency functions on separate route groups.
- **Trusting client_id from JWT without backend validation:** Always verify the `client_id` from JWT `app_metadata` matches the `client_users` table. The JWT claim is a cache -- the source of truth is the database.
- **Global Celery tasks without per-client try/except:** If one tenant's data causes an error, all subsequent tenants in the loop get skipped. Always isolate per tenant.
- **Using `set_config('app.current_tenant', ..., false)` (session scope):** Use `true` (local/transaction scope) so the setting resets automatically when the transaction ends. Session scope could leak tenant context across pooled connections.
- **Forgetting to add RLS policy to new tables:** Every new table with `client_id` must have an RLS policy in the same migration that creates the table.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| User signup flow | Custom email verification, password hashing, token generation | Supabase Auth (`auth.signUp()`) | Email templates, rate limiting, PKCE flow, token rotation all built-in. Hundreds of edge cases. |
| Password reset | Custom reset token generation, email sending, token validation | Supabase Auth (`auth.resetPasswordForEmail()`) | Secure token generation, expiry, single-use tokens, redirect handling. |
| JWT validation | Custom JWT parsing, signature verification, claim extraction | PyJWT (`jwt.decode()`) | Already in requirements.txt. Handles HS256, audience validation, expiry checking. |
| Session persistence (client) | Custom localStorage token management, refresh logic | `@supabase/supabase-js` `onAuthStateChange` | Auto-refreshes tokens, handles tab focus, race conditions with concurrent refreshes. |
| RLS policies | Application-only filtering without database enforcement | PostgreSQL `CREATE POLICY` + `FORCE ROW LEVEL SECURITY` | Database-level enforcement cannot be bypassed by application bugs (defense-in-depth). |
| Custom claims in JWT | Backend-side claim injection, custom JWT signing | Supabase Custom Access Token Hook (PostgreSQL function) | Runs inside Supabase Auth pipeline, no extra network call, claims always fresh on token issuance. |

**Key insight:** Supabase Auth provides the entire client authentication lifecycle (signup, verification, login, session, password reset) as a managed service. The backend only needs to (a) validate JWTs, (b) maintain the `client_users` bridge table, and (c) enforce tenant scoping on queries.

## Common Pitfalls

### Pitfall 1: Backend Postgres Role Bypasses RLS

**What goes wrong:** Developer writes RLS policies and assumes all queries are filtered. Backend connects as `postgres` role which has `bypassrls` -- no filtering happens.
**Why it happens:** Supabase's `postgres` role (used in connection strings) has superuser-like privileges including RLS bypass.
**How to avoid:** Application-level filtering is the PRIMARY defense. RLS is defense-in-depth. Every query in client-facing endpoints MUST include `.where(Model.client_id == tenant_id)`.
**Warning signs:** Tests pass with RLS disabled (they connect as postgres too). Must test RLS separately with `SET ROLE authenticated` and explicit claims.

### Pitfall 2: set_config Scope Leaking Between Requests

**What goes wrong:** Using `set_config('app.current_tenant', '5', false)` (session scope) means the tenant ID persists across transactions on the same connection. If connection is returned to pool and reused by another request, wrong tenant.
**Why it happens:** Confusion between `true` (local to transaction) and `false` (session scope).
**How to avoid:** ALWAYS use `true` as the third parameter: `set_config('app.current_tenant', :tid, true)`. The value resets when the transaction ends.
**Warning signs:** Intermittent data leakage in production under load (hard to reproduce in dev).

### Pitfall 3: Supabase Custom Access Token Hook Not Configured

**What goes wrong:** JWT tokens don't contain `client_id` in `app_metadata`, so RLS policies that check JWT claims fail. All authenticated requests return empty results.
**Why it happens:** The hook requires manual configuration in the Supabase Dashboard. It's not deployable via Alembic or code.
**How to avoid:** Document the hook setup as a manual prerequisite. Create the PostgreSQL function via Supabase SQL editor. Configure in Dashboard > Authentication > Hooks.
**Warning signs:** `auth.jwt()->'app_metadata'->>'client_id'` returns NULL in RLS policy debugging.

### Pitfall 4: Celery Task Missing client_id Parameter

**What goes wrong:** A new Celery task queries all clients' data without filtering, potentially mixing results or sending reports to the wrong tenant.
**Why it happens:** Developer follows "check all" pattern without per-client isolation.
**How to avoid:** Code review rule: every Celery task that touches tenant data MUST either (a) receive `client_id` as a parameter, or (b) loop over clients with per-client try/except.
**Warning signs:** Celery task function signature doesn't include `client_id` but queries tables with `client_id` column.

### Pitfall 5: Race Condition During Client Signup

**What goes wrong:** Supabase Auth user is created but `client_users` record and `clients` record are not created atomically. If the backend call fails after Supabase Auth signup, user exists in Supabase but has no tenant.
**Why it happens:** Two separate systems (Supabase Auth + application DB) need to stay in sync.
**How to avoid:** Signup flow: (1) Create `clients` row and `client_users` row in application DB first. (2) Then call Supabase Auth admin API `create_user` with `app_metadata: {client_id: X}`. (3) If Supabase call fails, rollback DB. This order is safer because orphan DB rows are easier to clean up than orphan Supabase Auth users.
**Warning signs:** Users reporting "account created but can't log in" or "no data in dashboard."

### Pitfall 6: Missing Index on client_id for High-Volume Tables

**What goes wrong:** RLS policy `USING (client_id = ...)` performs sequential scan on `monitor_results` (millions of rows) and `access_logs` (tens of millions).
**Why it happens:** RLS adds an implicit WHERE clause. Without an index, this is a full table scan per query.
**How to avoid:** Migration 013 must add composite indexes: `(client_id, checked_at)` on `monitor_results`, `(client_id, logged_at)` on `access_logs`, `(client_id)` on any table missing it.
**Warning signs:** Dashboard queries taking 5+ seconds after 1 month of data.

### Pitfall 7: CORS and Auth Header Configuration

**What goes wrong:** Frontend sends `Authorization: Bearer <token>` but CORS blocks it because `Authorization` is not in `allow_headers`.
**Why it happens:** Existing CORS config only allows `Content-Type`, `Accept`, `Cookie`.
**How to avoid:** Add `Authorization` to `allow_headers` in FastAPI CORS middleware.
**Warning signs:** Browser console shows CORS preflight error for client endpoints.

## Code Examples

### Example 1: Config Extensions

```python
# backend/app/config.py (additions)
class Settings(BaseSettings):
    # ... existing settings ...
    
    # Supabase Auth (NEW for Phase 9)
    SUPABASE_URL: str = ""
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_SERVICE_KEY: str = ""  # For admin operations only
    SUPABASE_JWT_SECRET: str = ""   # For local JWT validation
```

### Example 2: RLS Migration

```python
# backend/alembic/versions/011_rls_policies.py
"""Add RLS policies for tenant isolation.

Migration 010 already enabled RLS on all tables.
This migration adds actual policies that enforce tenant scoping.
"""

TABLES_WITH_CLIENT_ID = [
    "domains", "endpoints", "alerts", "monitor_results", "monitor_configs",
    "access_logs", "log_detections", "technologies", "cve_findings",
    "cloudflare_snapshots", "ai_summaries", "reports", "security_scores",
    "email_logs",
]

def upgrade() -> None:
    for table in TABLES_WITH_CLIENT_ID:
        # Policy for authenticated role (Supabase API + SET ROLE)
        op.execute(f"""
            CREATE POLICY tenant_isolation_{table} ON {table}
            FOR ALL
            TO authenticated
            USING (client_id = current_setting('app.current_tenant', true)::int)
            WITH CHECK (client_id = current_setting('app.current_tenant', true)::int)
        """)
    
    # Special policy for client_users table (uses supabase_uid)
    op.execute("""
        CREATE POLICY tenant_isolation_client_users ON client_users
        FOR ALL
        TO authenticated
        USING (supabase_uid = current_setting('request.jwt.claim.sub', true))
    """)
    
    # Clients table: accessible only to the tenant's own users
    op.execute("""
        CREATE POLICY tenant_isolation_clients ON clients
        FOR SELECT
        TO authenticated
        USING (id = current_setting('app.current_tenant', true)::int)
    """)

def downgrade() -> None:
    for table in TABLES_WITH_CLIENT_ID:
        op.execute(f"DROP POLICY IF EXISTS tenant_isolation_{table} ON {table}")
    op.execute("DROP POLICY IF EXISTS tenant_isolation_client_users ON client_users")
    op.execute("DROP POLICY IF EXISTS tenant_isolation_clients ON clients")
```

### Example 3: Supabase Service Wrapper

```python
# backend/app/services/supabase_service.py
from supabase import create_client, Client
from app.config import settings

_client: Client | None = None

def get_supabase_admin() -> Client:
    """Get Supabase client with service role key for admin operations."""
    global _client
    if _client is None:
        _client = create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_KEY)
    return _client

async def create_auth_user(email: str, password: str, client_id: int) -> str:
    """Create Supabase Auth user with client_id in app_metadata.
    Returns the Supabase user UUID."""
    client = get_supabase_admin()
    response = client.auth.admin.create_user({
        "email": email,
        "password": password,
        "email_confirm": False,  # Let email verification flow happen
        "app_metadata": {"client_id": client_id},
    })
    return response.user.id
```

### Example 4: Frontend API Client with Auth Header

```typescript
// frontend/src/lib/client-api.ts
import { supabase } from './supabase'

export async function clientApiClient<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const { data: { session } } = await supabase.auth.getSession()
  
  if (!session) {
    throw new Error('Not authenticated')
  }
  
  const API_BASE = import.meta.env.VITE_API_URL || ''
  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${session.access_token}`,
      ...options.headers,
    },
  })
  
  if (response.status === 401) {
    // Token might be expired, try refreshing
    const { data: { session: newSession } } = await supabase.auth.refreshSession()
    if (!newSession) throw new Error('Session expired')
    
    // Retry with new token
    return clientApiClient(path, options)
  }
  
  if (!response.ok) {
    const body = await response.json().catch(() => ({ detail: 'Unknown error' }))
    throw new Error(body.detail || 'Request failed')
  }
  
  if (response.status === 204) return undefined as T
  return response.json()
}
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Schema-per-tenant | Shared DB + RLS | Standard since Postgres 9.5+ (2016), Supabase default | Lower operational complexity, no connection pool per tenant |
| JWT secret (symmetric HS256) | JWKS (asymmetric RS256) | Supabase added JWKS support 2024-2025 | More secure but HS256 still supported and simpler for single-project use |
| supabase-py sync only | supabase-py async support | supabase-py 2.x (2024) | Can use async client, but sync is fine for admin operations |
| Custom email verification | Supabase Auth built-in verification | Always available in Supabase | No custom code needed for email verification flow |

**Deprecated/outdated:**
- `gotrue-py` (replaced by `supabase-auth` package, bundled in `supabase` 2.x)
- `python-jose` for JWT validation (PyJWT is simpler and already in this project)
- `@supabase/gotrue-js` standalone (use `@supabase/supabase-js` which bundles it)

## Open Questions

1. **Supabase Custom Access Token Hook: Dashboard Configuration**
   - What we know: The PostgreSQL function must be created in Supabase SQL editor. The hook is enabled in Dashboard > Authentication > Hooks.
   - What's unclear: Whether this persists across project restarts/migrations, and whether it can be configured via Supabase CLI/config.toml for reproducibility.
   - Recommendation: Document as manual setup step. Create a `scripts/supabase-setup.sql` file with the function definition for reproducibility. Note in blocker: this MUST be done before testing client auth.

2. **JWKS vs JWT Secret for Token Validation**
   - What we know: Supabase supports both HS256 (symmetric JWT secret) and RS256 (asymmetric JWKS). The JWT secret is available in Project Settings.
   - What's unclear: Whether Supabase will deprecate HS256 in favor of JWKS-only.
   - Recommendation: Use HS256 with JWT secret for simplicity. It's a single project, no key distribution concern. Document migration path to JWKS if needed later.

3. **Supabase Pooler Connection Mode**
   - What we know: Backend connects via port 5432 (session mode). `SET LOCAL ROLE` and `set_config(..., true)` work in session mode within transactions.
   - What's unclear: If the project later switches to port 6543 (transaction mode), `SET ROLE` behavior changes.
   - Recommendation: Keep session mode (port 5432). Document that switching to transaction mode would require architecture changes.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python | Backend | Yes | 3.14.3 | -- |
| Node.js | Frontend | Yes | 24.14.0 | -- |
| npm | Frontend deps | Yes | 11.11.1 | -- |
| PyJWT | JWT validation | Yes | 2.12.1 | -- |
| SQLAlchemy | DB access | Yes | 2.0.48 | -- |
| FastAPI | API framework | Yes | 0.135.1 | -- |
| pytest | Testing | Yes | 9.0.2 | -- |
| supabase (Python) | Admin API | No (not installed) | -- | `pip install supabase>=2.28.0` |
| @supabase/supabase-js | Frontend auth | No (not installed) | -- | `npm install @supabase/supabase-js` |
| Redis CLI | Celery broker check | No (not local) | -- | Celery connects via REDIS_URL env var |
| Supabase project | Auth + DB | Yes (remote) | -- | Connection string already configured in .env |

**Missing dependencies with no fallback:**
- None (all missing items can be installed)

**Missing dependencies with fallback:**
- `supabase` Python package: Install via pip (Wave 0 task)
- `@supabase/supabase-js`: Install via npm (Wave 0 task)

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest 9.0.2 + pytest-asyncio 0.26.0 |
| Config file | `backend/pyproject.toml` (`[tool.pytest.ini_options]`) |
| Quick run command | `cd backend && python -m pytest tests/ -x -q --timeout=30` |
| Full suite command | `cd backend && python -m pytest tests/ -v --timeout=30` |

### Phase Requirements to Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| TENANT-01 | RLS restricts queries to authenticated tenant | integration | `python -m pytest tests/test_rls_isolation.py -x` | No -- Wave 0 |
| TENANT-02 | API validates resource ownership | integration | `python -m pytest tests/test_tenant_api.py -x` | No -- Wave 0 |
| TENANT-03 | Celery tasks scoped per tenant | unit | `python -m pytest tests/test_celery_tenant.py -x` | No -- Wave 0 |
| TENANT-04 | Indexes on client_id high-volume tables | migration | `python -m pytest tests/test_tenant_indexes.py -x` | No -- Wave 0 |
| AUTH-01 | Client signup with email/password | integration | `python -m pytest tests/test_client_auth.py::test_signup -x` | No -- Wave 0 |
| AUTH-02 | Email verification after signup | integration (mock) | `python -m pytest tests/test_client_auth.py::test_email_verification -x` | No -- Wave 0 |
| AUTH-03 | Password reset via email | integration (mock) | `python -m pytest tests/test_client_auth.py::test_password_reset -x` | No -- Wave 0 |
| AUTH-04 | Session persists after refresh | unit (frontend) | Manual -- browser test | No -- manual |
| AUTH-05 | Operator/client auth separated | integration | `python -m pytest tests/test_dual_auth.py -x` | No -- Wave 0 |

### Sampling Rate

- **Per task commit:** `cd backend && python -m pytest tests/ -x -q --timeout=30`
- **Per wave merge:** `cd backend && python -m pytest tests/ -v --timeout=30`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps

- [ ] `tests/test_rls_isolation.py` -- covers TENANT-01 (requires PostgreSQL, cannot use SQLite)
- [ ] `tests/test_tenant_api.py` -- covers TENANT-02 (test client endpoints return 403 for wrong tenant)
- [ ] `tests/test_celery_tenant.py` -- covers TENANT-03 (mock Celery tasks with tenant scoping)
- [ ] `tests/test_tenant_indexes.py` -- covers TENANT-04 (verify index existence via introspection)
- [ ] `tests/test_client_auth.py` -- covers AUTH-01, AUTH-02, AUTH-03 (mock Supabase Auth)
- [ ] `tests/test_dual_auth.py` -- covers AUTH-05 (operator cookie vs client JWT separation)
- [ ] `tests/conftest.py` update -- add `client_user` fixture, JWT mock helper

**Note on test limitations:** Existing tests use SQLite in-memory (no RLS support). RLS tests (TENANT-01) require either a real PostgreSQL instance or must verify that the correct SQL is generated/executed. Recommendation: test RLS policy SQL separately with a dedicated script against a Supabase staging project, and test application-level filtering with SQLite mocks.

## Sources

### Primary (HIGH confidence)

- [Supabase Row Level Security Docs](https://supabase.com/docs/guides/database/postgres/row-level-security) - RLS policies, auth.uid(), auth.jwt(), role-based access
- [Supabase Custom Access Token Hook](https://supabase.com/docs/guides/auth/auth-hooks/custom-access-token-hook) - Hook SQL, event format, permission grants
- [Supabase Postgres Roles](https://supabase.com/docs/guides/database/postgres/roles) - Default roles, bypassrls behavior, authenticated/anon/service_role
- [Supabase JWT Claims Reference](https://supabase.com/docs/guides/auth/jwt-fields) - Standard and optional JWT claims, app_metadata structure
- [Supabase Python Auth API](https://supabase.com/docs/reference/python/auth-signup) - sign_up, reset_password_for_email, update_user
- [Supabase Custom Claims & RBAC](https://supabase.com/docs/guides/database/postgres/custom-claims-and-role-based-access-control-rbac) - app_metadata usage in RLS, get_my_claim pattern
- [GitHub Discussion #30124](https://github.com/orgs/supabase/discussions/30124) - SET ROLE + set_config for direct connections with RLS
- [GitHub Discussion #11056](https://github.com/orgs/supabase/discussions/11056) - RLS with direct database connections pattern

### Secondary (MEDIUM confidence)

- [DEV.to: Validating Supabase JWT with FastAPI](https://dev.to/zwx00/validating-a-supabase-jwt-locally-with-python-and-fastapi-59jf) - PyJWT decode pattern with HS256 and audience validation
- [Atlas Guide: RLS with SQLAlchemy](https://atlasgo.io/guides/orms/sqlalchemy/row-level-security) - set_config pattern with SQLAlchemy sessions
- [Blog: Tenant Isolation with PG RLS and SQLAlchemy](https://personal-web-9c834.web.app/blog/pg-tenant-isolation/) - before_cursor_execute event listener pattern
- [Supabase Connection Pooler Deprecation Discussion #32755](https://github.com/orgs/supabase/discussions/32755) - Port 5432 = session mode, port 6543 = transaction mode

### Tertiary (LOW confidence)

- [WebSearch: Celery tenant isolation patterns](https://agnitestudio.com/blog/preventing-cross-tenant-leakage/) - General multi-tenant SaaS patterns, not Celery-specific code

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - All libraries are official (Supabase SDKs) or already installed (PyJWT). Versions verified against PyPI/npm.
- Architecture: HIGH - Dual auth pattern is well-documented. RLS + application-level filtering is the standard approach when backend connects as superuser role. Custom access token hook is official Supabase feature.
- Pitfalls: HIGH - Based on official docs (postgres bypassrls), GitHub discussions (set_config scope), and Supabase known issues (hook configuration). The `set_config(true)` vs `set_config(false)` pitfall is documented in multiple sources.
- Celery tenant isolation: MEDIUM - Pattern is straightforward (explicit client_id parameter) but no Celery-specific multi-tenant library exists. Relies on application discipline.

**Research date:** 2026-04-06
**Valid until:** 2026-05-06 (30 days -- Supabase Auth is stable, RLS patterns are PostgreSQL fundamentals)
