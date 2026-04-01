# Architecture Research: Multi-Tenant SaaS Transformation

**Domain:** SaaS multi-tenant cybersecurity monitoring platform
**Researched:** 2026-04-01
**Confidence:** HIGH (patterns well-established, verified against multiple sources and existing codebase)

## Multi-Tenancy Strategy Decision

### Recommendation: Shared Database with `tenant_id` Column + PostgreSQL RLS

**Why this over schema-per-tenant or DB-per-tenant:**

| Criteria | Shared DB + tenant_id | Schema-per-tenant | DB-per-tenant |
|----------|----------------------|-------------------|---------------|
| Complexity | LOW -- add column, write policies | MEDIUM -- schema routing, migrations per schema | HIGH -- connection management, cross-tenant queries impossible |
| Cyphron fit (1-50 tenants) | Ideal | Overkill | Absurd |
| Alembic migrations | Single migration run | Must iterate schemas | Must iterate databases |
| Celery workers | No changes to connection logic | Schema-switching per task | Connection-switching per task |
| Supabase compatibility | Native -- RLS is Supabase's core pattern | Possible but fights Supabase conventions | Not supported on Supabase |
| Cross-tenant admin queries | Simple `WHERE` clause without tenant filter | `UNION ALL` across schemas | Not feasible |
| Cost | Zero additional infra | Zero additional infra but operational overhead | N databases = N costs |

**Decision rationale:** Cyphron already uses Supabase (which is built around RLS), already has `client_id` on every data table (which maps directly to `tenant_id`), and already has an RLS migration (010). Schema-per-tenant fights Supabase's design and adds migration complexity for zero benefit at this scale. DB-per-tenant is not supported by Supabase at all.

The existing `client_id` FK on data tables IS the tenant_id. The current `Client` model becomes the tenant entity.

## System Overview

### Current Architecture (Single-Operator)

```
                           Cloudflare Tunnel
                                  |
                    +-------------+-------------+
                    |                           |
              React SPA                   FastAPI API
           (operator only)            (cookie-based auth)
              Port 5173                   Port 8080
                    |                       |
                    +---------+-------------+
                              |
                    +---------+----------+
                    |   Supabase PG      |
                    |   (no RLS active)  |
                    |   All data visible |
                    +--------------------+
                              |
                    +---------+----------+
                    | Celery Worker/Beat |
                    | (direct DB access) |
                    +--------------------+
                              |
                         Redis Broker
```

### Target Architecture (Multi-Tenant SaaS)

```
+-----------------------------------------------------------------------+
|                        Cloudflare (DNS + Tunnel)                       |
|                         cyphron.com.br/*                               |
+---+-------------------+-------------------+---------------------------+
    |                   |                   |
    v                   v                   v
+--------+      +-----------+      +----------------+
| React  |      | React     |      | React          |
| Public |      | Client    |      | Admin          |
| (mktg) |      | Dashboard |      | Dashboard      |
| /      |      | /app/*    |      | /admin/*       |
+--------+      +-----------+      +----------------+
    |                   |                   |
    +-------------------+-------------------+
                        |
                        v
            +-----------------------+
            |      FastAPI API      |
            |   (single backend)    |
            +-----------+-----------+
            | Auth      | Tenant    |
            | Layer     | Middleware|
            | (2 modes) | (RLS)    |
            +-----------+-----------+
            | Public    | Client   | Admin  |
            | Routes    | Routes   | Routes |
            | /api/pub  | /api/v1  | /api/a |
            +-----------+----------+--------+
                        |
          +-------------+-------------+
          |                           |
+---------+----------+    +-----------+---------+
|   Supabase PG      |    | Celery Worker/Beat |
|   RLS ENABLED      |    | (tenant_id in task |
|   tenant policies  |    |  args, no RLS)     |
+--------------------+    +--------------------+
                                    |
                               Redis Broker
                                    |
                          Stripe Webhooks (billing)
```

### Component Responsibilities

| Component | Responsibility | Integration Points |
|-----------|---------------|-------------------|
| **React Public** | Marketing pages, signup form, pricing | Calls `/api/pub/signup`, `/api/pub/plans` |
| **React Client Dashboard** | Tenant self-service: view scores, alerts, reports, AI summaries | Calls `/api/v1/*` with session cookie |
| **React Admin Dashboard** | Platform owner: tenant management, plan management, platform metrics | Calls `/api/admin/*` with admin session cookie |
| **FastAPI Auth Layer** | Two auth modes: client auth (tenant users) + admin auth (platform owner) | Issues JWTs/cookies, validates sessions |
| **Tenant Middleware** | Sets `app.current_tenant_id` on DB session for RLS enforcement | Runs after auth, before route handler |
| **Public Routes** | Signup, plan listing, password reset | No auth required |
| **Client Routes** | All data endpoints scoped to tenant | Requires client auth + tenant context |
| **Admin Routes** | Platform metrics, tenant CRUD, plan management | Requires admin auth, bypasses RLS |
| **Celery Workers** | Scheduled monitoring, report generation | Receives `client_id` in task args, queries without RLS |
| **Supabase PG + RLS** | Data storage with row-level security policies | All client-facing queries filtered by RLS |
| **Stripe** | Subscription billing, plan enforcement | Webhooks update tenant plan status |

## Existing Code Integration Analysis

### Key Insight: `client_id` Already Exists Everywhere

The current schema uses `client_id` as FK on ALL data tables. In the SaaS model, the `Client` table becomes the `Tenant` table. The existing `client_id` IS the `tenant_id`.

**Tables with `client_id` (become tenant-scoped via RLS):**

| Table | Has `client_id` | RLS Action |
|-------|----------------|------------|
| `clients` | IS the tenant (`id`) | Policy: `id = current_setting('app.current_tenant_id')::int` |
| `domains` | Yes | Policy: `client_id = current_setting(...)` |
| `endpoints` | Yes | Policy: `client_id = current_setting(...)` |
| `alerts` | Yes | Policy: `client_id = current_setting(...)` |
| `monitor_results` | Yes | Policy: `client_id = current_setting(...)` |
| `monitor_configs` | Yes | Policy: `client_id = current_setting(...)` |
| `access_logs` | Yes | Policy: `client_id = current_setting(...)` |
| `log_detections` | Yes | Policy: `client_id = current_setting(...)` |
| `technologies` | Yes | Policy: `client_id = current_setting(...)` |
| `cve_findings` | Yes | Policy: `client_id = current_setting(...)` |
| `cloudflare_snapshots` | Yes | Policy: `client_id = current_setting(...)` |
| `ai_summaries` | Yes | Policy: `client_id = current_setting(...)` |
| `reports` | Yes | Policy: `client_id = current_setting(...)` |
| `security_scores` | Yes | Policy: `client_id = current_setting(...)` |
| `email_logs` | Yes | Policy: `client_id = current_setting(...)` |

**Tables WITHOUT `client_id` (platform-level, different RLS strategy):**

| Table | Current Purpose | SaaS Role | RLS Strategy |
|-------|----------------|-----------|-------------|
| `users` | Operator login only | Expands: tenant users + admin users | Policy on `tenant_id` (new column) or separate `tenant_users` table |
| `sessions` | Operator sessions | Expands: all user sessions | Policy on user's tenant_id via JOIN |
| `operator_settings` | Operator preferences | Becomes per-tenant settings | Add `client_id`, rename to `tenant_settings` |
| `audit_logs` | Platform audit trail | Keep platform-wide, admin-only | No RLS (admin access only) |

### Models That Need Modification

**1. `User` model -- Major change**

Current: Single `users` table with `email`, `name`, `password_hash`, `is_active`.

Target: Must support two user types (tenant user and platform admin) and associate tenant users with a tenant.

```python
# Option A (recommended): Add role + tenant_id to User
class User(TimestampMixin, Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(255))
    password_hash: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(default=True)
    role: Mapped[str] = mapped_column(String(20), default="client")  # "admin" | "client"
    tenant_id: Mapped[int | None] = mapped_column(
        ForeignKey("clients.id", ondelete="CASCADE"), nullable=True, index=True
    )  # NULL for admin users, set for tenant users
```

Why Option A over separate tables: The existing auth flow (session cookie, `get_current_user` dependency) keeps working with minimal changes. Adding `role` and `tenant_id` to the existing `User` is simpler than managing two user tables with two auth flows.

**2. `Client` model -- Moderate change**

Add tenant-specific fields:

```python
# New fields on Client (tenant entity)
plan: Mapped[str] = mapped_column(String(50), default="free")  # "free" | "basic" | "pro"
stripe_customer_id: Mapped[str | None] = mapped_column(String(255), nullable=True, unique=True)
stripe_subscription_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
subscription_status: Mapped[str] = mapped_column(String(20), default="trialing")
max_domains: Mapped[int] = mapped_column(default=1)
max_endpoints: Mapped[int] = mapped_column(default=3)
onboarding_completed: Mapped[bool] = mapped_column(default=False)
```

**3. `OperatorSettings` model -- Rename + scope**

Current: Global settings for the single operator.
Target: Per-tenant settings (notification preferences, timezone, etc.).
Action: Rename to `TenantSettings`, ensure `client_id` FK exists (already has it).

### Routes That Need Modification

**Existing routes -- integration impact analysis:**

| Route Module | Current | SaaS Change | Effort |
|-------------|---------|-------------|--------|
| `api/auth.py` | Operator-only login | Add signup, distinguish client vs admin login, add tenant context | HIGH |
| `api/deps.py` | `get_current_user` returns User | Add `get_current_tenant`, `require_admin`, `require_client` dependencies | MEDIUM |
| `api/dashboard.py` | Shows ALL clients | Client: show only own data. Admin: platform metrics | HIGH |
| `api/clients.py` | CRUD all clients | Client: read-only own tenant. Admin: CRUD tenants | MEDIUM |
| `api/alerts.py` | All alerts | Client: own alerts only (RLS handles). Admin: platform alerts | LOW (RLS does the work) |
| `api/reports.py` | All reports | Client: own reports (RLS). Admin: none (no security data access) | LOW |
| `api/monitors.py` | Trigger monitors | Admin/system only -- clients cannot trigger manually | LOW |
| `api/scores.py` | All scores | Client: own scores (RLS handles) | LOW |
| `api/settings.py` | Operator settings | Per-tenant settings | MEDIUM |
| `api/log_ingest.py` | Ingest logs by API key | Unchanged -- already scoped by client API key | NONE |

### New Route Modules Needed

| Module | Purpose | Auth |
|--------|---------|------|
| `api/signup.py` | Self-service registration, email verification | Public |
| `api/billing.py` | Plan selection, Stripe checkout session, portal link | Client auth |
| `api/onboarding.py` | Guided setup after signup (add domain, configure) | Client auth |
| `api/admin/tenants.py` | Tenant CRUD, plan overrides, status management | Admin auth |
| `api/admin/metrics.py` | Platform metrics (MRR, active tenants, churn) | Admin auth |
| `api/admin/plans.py` | Plan definitions, feature limits | Admin auth |
| `api/webhooks/stripe.py` | Stripe webhook handler (no auth, signature verification) | Stripe signature |

## Architectural Patterns

### Pattern 1: Dual-Auth Dependency Chain

**What:** Two parallel auth paths (client and admin) sharing the same `User` model, resolved via FastAPI dependencies.

**When to use:** Every protected route.

**Trade-offs:** Simpler than separate user tables, but requires discipline to use the correct dependency on each route.

```python
# backend/app/api/deps.py -- extended

async def get_current_user(request: Request, session: AsyncSession = Depends(get_db)) -> User:
    """Base auth: validates session cookie, returns User."""
    token = request.cookies.get("session_token")
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    # ... existing validation logic ...
    return user

async def get_current_client_user(user: User = Depends(get_current_user)) -> User:
    """Client auth: ensures user is a tenant user with tenant_id."""
    if user.role != "client" or user.tenant_id is None:
        raise HTTPException(status_code=403, detail="Client access required")
    return user

async def get_current_admin(user: User = Depends(get_current_user)) -> User:
    """Admin auth: ensures user is platform admin."""
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return user

async def get_tenant_session(
    user: User = Depends(get_current_client_user),
    session: AsyncSession = Depends(get_db),
) -> AsyncSession:
    """Sets RLS context on the database session for tenant isolation."""
    await session.execute(
        text("SELECT set_config('app.current_tenant_id', :tid, true)"),
        {"tid": str(user.tenant_id)}
    )
    return session
```

### Pattern 2: RLS Policy Layer (Defense in Depth)

**What:** PostgreSQL Row-Level Security policies that enforce tenant isolation at the database level, independent of application code.

**When to use:** All tables with `client_id`.

**Trade-offs:** Adds a safety net (even buggy code cannot leak data), but requires `SET LOCAL` on every transaction and careful handling in Celery workers (which bypass RLS).

```sql
-- Alembic migration: RLS policies for tenant isolation
-- Policy pattern for all client_id tables:

CREATE POLICY tenant_isolation_select ON monitor_results
    FOR SELECT
    USING (client_id = current_setting('app.current_tenant_id', true)::int);

CREATE POLICY tenant_isolation_insert ON monitor_results
    FOR INSERT
    WITH CHECK (client_id = current_setting('app.current_tenant_id', true)::int);

CREATE POLICY tenant_isolation_update ON monitor_results
    FOR UPDATE
    USING (client_id = current_setting('app.current_tenant_id', true)::int);

CREATE POLICY tenant_isolation_delete ON monitor_results
    FOR DELETE
    USING (client_id = current_setting('app.current_tenant_id', true)::int);

-- For the clients table itself:
CREATE POLICY tenant_self ON clients
    FOR SELECT
    USING (id = current_setting('app.current_tenant_id', true)::int);
```

**Critical detail:** The `true` parameter in `current_setting('app.current_tenant_id', true)` returns NULL instead of erroring when the setting is not set. This means admin/Celery connections (which do not set the tenant context) will get zero rows, not errors. Admin routes must use a separate DB role or bypass RLS explicitly.

### Pattern 3: Celery Tenant Context via Task Arguments

**What:** Celery workers run outside the HTTP request cycle and cannot use middleware. Tenant context is passed explicitly in task arguments.

**When to use:** All scheduled monitoring tasks.

**Trade-offs:** No RLS in workers (they use the `postgres` role which bypasses RLS). Tenant isolation is enforced by the explicit `client_id` in queries, which is the current pattern and continues to work.

```python
# Current pattern (already works for multi-tenant):
@celery_app.task
def check_client_endpoints(client_id: int):
    """Already receives client_id as argument -- no change needed."""
    # Queries already filter by client_id
    results = session.execute(
        select(Endpoint).where(Endpoint.client_id == client_id)
    )

# Scheduled "check all" tasks iterate clients:
@celery_app.task
def check_all_endpoints():
    """Iterates all active clients -- add plan-based filtering."""
    clients = session.execute(
        select(Client).where(
            Client.subscription_status.in_(["active", "trialing"])
        )
    )
    for client in clients:
        check_client_endpoints.delay(client.id)
```

**Key change:** Add `subscription_status` filter to `check_all_*` tasks so only paying/trialing tenants get monitored.

### Pattern 4: Single SPA with Route-Based Code Splitting

**What:** Single React app with three route groups (public, client dashboard, admin panel) loaded via lazy imports.

**When to use:** Instead of three separate React apps.

**Trade-offs:** Simpler deployment and shared component library vs. slightly larger initial bundle (mitigated by code splitting).

```typescript
// App.tsx -- extended with route groups
const ClientDashboard = lazy(() => import("@/pages/client/ClientDashboard"));
const AdminPanel = lazy(() => import("@/pages/admin/AdminPanel"));

function App() {
  return (
    <Routes>
      {/* Public routes */}
      <Route path="/" element={<LandingPage />} />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/signup" element={<SignupPage />} />

      {/* Client dashboard (tenant users) */}
      <Route path="/app" element={<ClientShell />}>
        <Route index element={<ClientDashboard />} />
        <Route path="alerts" element={<ClientAlerts />} />
        <Route path="reports" element={<ClientReports />} />
        <Route path="settings" element={<ClientSettings />} />
        <Route path="billing" element={<ClientBilling />} />
      </Route>

      {/* Admin panel (platform owner) */}
      <Route path="/admin" element={<AdminShell />}>
        <Route index element={<AdminDashboard />} />
        <Route path="tenants" element={<AdminTenants />} />
        <Route path="plans" element={<AdminPlans />} />
        <Route path="metrics" element={<AdminMetrics />} />
      </Route>
    </Routes>
  );
}
```

## Data Flow

### Client Authentication Flow

```
[Signup Form] --> POST /api/pub/signup
    --> Create Client (tenant) record
    --> Create User record (role=client, tenant_id=client.id)
    --> Create Stripe Customer
    --> Send verification email
    --> Return success

[Login Form] --> POST /api/auth/login
    --> Validate credentials
    --> Check user.is_active and tenant subscription_status
    --> Create Session record
    --> Set session_token cookie
    --> Return user + tenant info (plan, role)

[Client API Request] --> GET /api/v1/alerts
    --> Middleware: extract session_token cookie
    --> Dependency: get_current_user --> User (role=client, tenant_id=5)
    --> Dependency: get_tenant_session --> SET app.current_tenant_id = 5
    --> Handler: SELECT * FROM alerts (no WHERE needed -- RLS filters)
    --> Response: only tenant 5 alerts
```

### Admin Authentication Flow

```
[Admin Login] --> POST /api/auth/login
    --> Same auth flow, but user.role = "admin"
    --> No tenant context set (admin sees platform data)

[Admin API Request] --> GET /api/admin/tenants
    --> Dependency: get_current_admin --> User (role=admin)
    --> Handler: uses separate DB session WITHOUT RLS context
    --> SELECT clients.*, count(domains.id) ... (cross-tenant aggregation)
    --> Response: all tenant summaries (no security data, just metadata)
```

### Monitoring Data Flow (Celery -- unchanged)

```
[Celery Beat] --> schedule: check_all_endpoints every 3 min
    --> Task: iterate clients WHERE subscription_status IN ('active', 'trialing')
    --> For each client: check_client_endpoints.delay(client_id=N)
    --> Worker: query endpoints WHERE client_id = N
    --> Worker: perform HTTP checks
    --> Worker: INSERT monitor_results with client_id = N
    --> (No RLS involved -- worker uses postgres role)
```

### Billing Flow

```
[Client Dashboard] --> Click "Upgrade Plan"
    --> POST /api/billing/checkout-session { plan: "pro" }
    --> Backend creates Stripe Checkout Session
    --> Redirect to Stripe-hosted checkout page
    --> Stripe processes payment

[Stripe Webhook] --> POST /api/webhooks/stripe
    --> Verify Stripe signature
    --> Event: checkout.session.completed
    --> Update Client: plan="pro", subscription_status="active"
    --> Update Client: max_domains=10, max_endpoints=30
    --> Log in audit_logs

[Stripe Webhook] --> Event: invoice.payment_failed
    --> Update Client: subscription_status="past_due"
    --> Send alert email to tenant user

[Stripe Webhook] --> Event: customer.subscription.deleted
    --> Update Client: subscription_status="cancelled"
    --> Monitoring tasks skip this tenant
```

## Recommended Project Structure Changes

### Backend (new/modified files)

```
backend/app/
+-- api/
|   +-- auth.py              # MODIFY: add signup, dual-role login
|   +-- deps.py              # MODIFY: add get_current_client_user, get_current_admin,
|   |                        #         get_tenant_session
|   +-- clients.py           # MODIFY: scope to tenant for client role
|   +-- dashboard.py         # MODIFY: client dashboard vs admin dashboard
|   +-- alerts.py            # MINOR: RLS handles scoping automatically
|   +-- reports.py           # MINOR: RLS handles scoping
|   +-- scores.py            # MINOR: RLS handles scoping
|   +-- settings.py          # MODIFY: per-tenant settings
|   +-- signup.py            # NEW: self-service registration
|   +-- billing.py           # NEW: Stripe checkout, portal, plan info
|   +-- onboarding.py        # NEW: guided first-time setup
|   +-- admin/               # NEW: admin route group
|   |   +-- __init__.py
|   |   +-- tenants.py       # Tenant CRUD, status management
|   |   +-- metrics.py       # Platform MRR, churn, active tenants
|   |   +-- plans.py         # Plan definitions, feature limits
|   +-- webhooks/            # NEW: external service webhooks
|       +-- __init__.py
|       +-- stripe.py        # Stripe event handler
+-- middleware/
|   +-- cf_access.py         # MODIFY: exempt public routes
|   +-- security_headers.py  # NO CHANGE
|   +-- tenant_context.py    # NEW: sets RLS context per request
+-- models/
|   +-- user.py              # MODIFY: add role, tenant_id
|   +-- client.py            # MODIFY: add plan, stripe fields
|   +-- plan.py              # NEW: plan definitions with feature limits
|   +-- ...                  # Other models: NO CHANGE (already have client_id)
+-- services/
|   +-- auth_service.py      # MODIFY: signup flow, role-aware login
|   +-- billing_service.py   # NEW: Stripe integration
|   +-- onboarding_service.py # NEW: setup wizard logic
|   +-- plan_service.py      # NEW: plan enforcement (limit checks)
|   +-- ...                  # Other services: MINOR (add plan limit checks)
+-- schemas/
    +-- auth.py              # MODIFY: add SignupRequest, role in responses
    +-- billing.py           # NEW: plan, checkout schemas
    +-- admin.py             # NEW: admin-specific response schemas
    +-- ...                  # Other schemas: MINOR adjustments
```

### Frontend (new/modified)

```
frontend/src/
+-- pages/
|   +-- public/              # NEW: marketing/auth pages
|   |   +-- LandingPage.tsx
|   |   +-- PricingPage.tsx
|   |   +-- SignupPage.tsx
|   |   +-- LoginPage.tsx    # MOVE from root, add role detection
|   +-- client/              # NEW: tenant dashboard
|   |   +-- ClientDashboard.tsx   # Simplified version of current dashboard
|   |   +-- ClientAlerts.tsx      # Read-only alerts view
|   |   +-- ClientReports.tsx     # Download reports, view scores
|   |   +-- ClientSettings.tsx    # Notification preferences
|   |   +-- ClientBilling.tsx     # Plan management, invoices
|   |   +-- ClientOnboarding.tsx  # First-time setup wizard
|   +-- admin/               # NEW: platform admin
|   |   +-- AdminDashboard.tsx    # MRR, active tenants, churn
|   |   +-- AdminTenants.tsx      # Tenant list, status management
|   |   +-- AdminPlans.tsx        # Plan editor
|   |   +-- AdminMetrics.tsx      # Platform health metrics
|   +-- [existing pages]     # DEPRECATE or repurpose
+-- components/
|   +-- layout/
|   |   +-- AppShell.tsx     # KEEP for operator (backward compat)
|   |   +-- ClientShell.tsx  # NEW: client dashboard layout
|   |   +-- AdminShell.tsx   # NEW: admin panel layout
|   +-- features/            # MODIFY: extract reusable components
+-- stores/
|   +-- authStore.ts         # MODIFY: add role, tenantId, plan
|   +-- tenantStore.ts       # NEW: tenant-specific state
+-- api/
    +-- auth.ts              # MODIFY: add signup
    +-- billing.ts           # NEW: Stripe/plan endpoints
    +-- admin.ts             # NEW: admin API calls
    +-- ...                  # MODIFY: adjust base URLs for v1 prefix
```

## Auth Strategy: Keep Custom Auth, Not Supabase Auth

**Decision: Continue with the existing custom cookie-based auth system.**

Reasons:
1. **Already built and working** -- session table, password hashing, cookie management all exist
2. **Supabase Auth fights FastAPI patterns** -- requires REST API calls instead of dependency injection, adds boilerplate for JWT verification on every request
3. **Full control over signup flow** -- custom onboarding, plan selection during signup, email verification logic
4. **Cloudflare Access already handles perimeter** -- CF Access JWT + custom session cookie = two auth layers
5. **RLS without Supabase Auth** -- use `SET LOCAL app.current_tenant_id` in the DB session (standard PostgreSQL pattern), not Supabase's `auth.uid()` function

The only change: expand `User` model with `role` and `tenant_id`, and update `get_current_user` to return the full user context.

## RLS Implementation Strategy

### Two DB Roles

```sql
-- Role 1: Application role (used by FastAPI for client requests)
-- RLS IS enforced -- must SET app.current_tenant_id before queries
CREATE ROLE cyphron_app LOGIN PASSWORD '...';
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO cyphron_app;

-- Role 2: Service role (used by Celery workers and admin routes)
-- RLS is BYPASSED -- queries all data freely
-- This is the existing postgres/service_role from Supabase
```

### Connection Strategy

```python
# For client-facing routes: use cyphron_app role connection
# The tenant middleware sets the RLS context
app_engine = create_async_engine(settings.DATABASE_URL_APP)  # cyphron_app role

# For admin routes and Celery: use service role connection (existing)
service_engine = create_async_engine(settings.DATABASE_URL)  # postgres/service_role

async def get_tenant_db(user: User = Depends(get_current_client_user)):
    """DB session with RLS enforcement for client routes."""
    async with AsyncSessionLocal(bind=app_engine) as session:
        await session.execute(
            text("SELECT set_config('app.current_tenant_id', :tid, true)"),
            {"tid": str(user.tenant_id)}
        )
        yield session

async def get_admin_db():
    """DB session WITHOUT RLS for admin routes and internal services."""
    async with AsyncSessionLocal(bind=service_engine) as session:
        yield session
```

**Simpler alternative (recommended for v3.0 launch):** Use a single DB connection (existing `postgres` role which bypasses RLS) and enforce tenant scoping purely at the application layer via the `get_current_client_user` dependency. Add RLS as a defense-in-depth layer later. This avoids managing two DB roles at launch.

Rationale: The current codebase already filters by `client_id` everywhere. Adding RLS on top is defense-in-depth, not the primary isolation mechanism. Ship with app-layer enforcement first, add DB-role-based RLS enforcement in a hardening phase.

## Scaling Considerations

| Scale | Architecture Adjustments |
|-------|--------------------------|
| 1-10 tenants (launch) | Single FastAPI process, single Celery worker, current Supabase plan. No changes needed. |
| 10-50 tenants | Increase Celery concurrency (`--concurrency=4`). Add connection pooling via PgBouncer (Supabase provides this). Monitor query performance on tenant-heavy tables. |
| 50-200 tenants | Partition `monitor_results` by `client_id` (most data-heavy table). Consider Supabase Pro plan for more connections. Add Redis caching for dashboard data. |
| 200+ tenants | Consider Celery queue-per-plan (priority monitoring for enterprise tenants). Read replicas for dashboard queries. This scale likely requires dedicated infra review. |

### First Bottleneck: `monitor_results` Table

This table grows fastest (uptime checks every 3 minutes per endpoint). At 50 tenants with 5 endpoints each = 250 endpoints x 480 checks/day = 120,000 rows/day. The existing `purge_old_monitor_results` task handles retention, but indexing on `(client_id, monitor_type, checked_at)` becomes critical.

### Second Bottleneck: Celery Worker Throughput

At 50+ tenants, the 3-minute uptime cycle may not complete before the next cycle starts. Solution: increase worker concurrency and use Celery's `chord` for parallel per-tenant checks.

## Anti-Patterns

### Anti-Pattern 1: Trusting Frontend for Tenant Isolation

**What people do:** Filter data by tenant_id in the frontend JavaScript, or pass tenant_id from the frontend as a query parameter.
**Why it's wrong:** Any authenticated user can change the tenant_id in their browser and access other tenants' data.
**Do this instead:** Always derive tenant_id from the authenticated user's `user.tenant_id` server-side. Never accept tenant_id from request parameters for data scoping.

### Anti-Pattern 2: Separate Database per Tenant on Supabase

**What people do:** Create a new Supabase project per tenant for "maximum isolation."
**Why it's wrong:** Supabase charges per project, Alembic migrations must run N times, cross-tenant admin queries are impossible, connection management becomes a nightmare.
**Do this instead:** Use shared database with RLS. Supabase is designed for this pattern.

### Anti-Pattern 3: Using Supabase Auth When You Already Have Custom Auth

**What people do:** Rip out working custom auth and replace with Supabase Auth for "integration."
**Why it's wrong:** Supabase Auth's `auth.uid()` RLS pattern requires all auth to go through Supabase, which conflicts with FastAPI's dependency injection. The migration effort is high and the benefit is marginal when you already have session management working.
**Do this instead:** Keep custom auth. Use PostgreSQL session variables (`SET LOCAL app.current_tenant_id`) for RLS context instead of `auth.uid()`.

### Anti-Pattern 4: Admin Accessing Tenant Security Data

**What people do:** Give the admin panel access to view clients' security findings, vulnerabilities, and reports.
**Why it's wrong:** The PROJECT.md explicitly states "SEM acesso a dados de seguranca dos clientes." This is also a LGPD liability -- the platform owner should not need to see client security data.
**Do this instead:** Admin panel shows only metadata: tenant name, plan, subscription status, MRR contribution, domain count. Never security scores, alerts, or report contents.

### Anti-Pattern 5: Forgetting Tenant Context in New Queries

**What people do:** Write a new query without the `client_id` filter because "RLS will handle it."
**Why it's wrong:** RLS is defense-in-depth, not the primary filter. If RLS is misconfigured or the session variable is not set (common in tests), all data leaks.
**Do this instead:** Always filter by `client_id` explicitly in queries AND rely on RLS as a safety net. Belt and suspenders.

## Integration Points

### External Services

| Service | Integration Pattern | Notes |
|---------|---------------------|-------|
| **Stripe** | Webhook + API calls via `stripe` Python library | Use webhook for all state changes (never trust client-side confirmation). Verify webhook signatures. Store `stripe_customer_id` and `stripe_subscription_id` on Client. |
| **Supabase** | Direct PostgreSQL connection via SQLAlchemy async | Continue existing pattern. Add RLS policies via Alembic. No Supabase client library needed. |
| **Cloudflare Tunnel** | Zero-trust perimeter | Must configure to allow public routes (`/`, `/login`, `/signup`, `/api/pub/*`, `/api/webhooks/*`) without CF Access auth. Client and admin routes stay behind CF Access OR use custom auth only. |
| **OpenRouter (AI)** | Existing integration | No tenant-specific changes. AI summaries already scoped by `client_id`. Add plan-based rate limits (basic: 1 summary/day, pro: 5/day). |
| **Telegram** | Existing bot integration | Per-tenant notification channel. Store Telegram chat ID on tenant settings. |
| **SMTP (Email)** | Existing email service | Add transactional emails: signup verification, password reset, billing alerts. Already have email templates. |

### Internal Boundaries

| Boundary | Communication | Notes |
|----------|---------------|-------|
| Public Routes <-> Auth Service | Direct function call | Signup creates User+Client in single transaction |
| Client Routes <-> DB | Tenant-scoped session | `get_tenant_session` dependency injects scoped session |
| Admin Routes <-> DB | Unscoped session | `get_admin_db` for cross-tenant queries |
| API Routes <-> Celery | Redis message broker | Pass `client_id` in task args (existing pattern) |
| Billing Service <-> Stripe | HTTP (stripe library) | Stripe library handles retries. Webhook is the source of truth for subscription state. |
| Billing Webhook <-> DB | Direct write | Update Client plan/status. No tenant context needed (webhook identifies by stripe_customer_id). |

## Build Order (Dependency-Aware)

The following order respects technical dependencies:

```
Phase 1: Foundation (must come first -- everything depends on this)
  1. Add role + tenant_id to User model (Alembic migration)
  2. Add plan + stripe fields to Client model (Alembic migration)
  3. Implement dual-auth dependencies (get_current_client_user, get_current_admin)
  4. Create tenant context middleware (set_config for RLS)
  5. Write RLS policies (Alembic migration -- extend existing 010)

Phase 2: Client Auth (depends on Phase 1)
  6. Signup endpoint + email verification
  7. Login updates (role-aware, tenant context)
  8. Password reset for client users

Phase 3: Client Dashboard (depends on Phase 2)
  9. Client dashboard (simplified -- own data only)
  10. Client alerts view
  11. Client reports view
  12. Client settings (notification preferences)

Phase 4: Admin Panel (depends on Phase 1, parallel with Phase 3)
  13. Admin dashboard (MRR, tenant count, churn)
  14. Admin tenant management (list, activate, deactivate)
  15. Admin plan management

Phase 5: Billing (depends on Phase 1 + Phase 2)
  16. Stripe integration (checkout session, customer portal)
  17. Webhook handler (subscription lifecycle events)
  18. Plan enforcement in monitoring tasks

Phase 6: Onboarding (depends on Phase 2 + Phase 3)
  19. Onboarding wizard (add domain, endpoints, guided setup)
  20. Welcome email sequence
```

## Sources

- [FastAPI Multi-Tenant Architecture Patterns (Apr 2025)](https://medium.com/@koushiksathish3/multi-tenant-architecture-with-fastapi-design-patterns-and-pitfalls-aa3f9e75bf8c)
- [FastAPI + SQLAlchemy + PostgreSQL RLS Multi-Tenancy](https://adityamattos.com/multi-tenancy-in-python-fastapi-and-sqlalchemy-using-postgres-row-level-security)
- [Multi-Tenant Design with FastAPI (Mar 2026)](https://blog.greeden.me/en/2026/03/10/introduction-to-multi-tenant-design-with-fastapi-practical-patterns-for-tenant-isolation-authorization-database-strategy-and-audit-logs/)
- [Supabase Row Level Security Docs](https://supabase.com/docs/guides/database/postgres/row-level-security)
- [Supabase RLS Best Practices for Multi-Tenant Apps](https://makerkit.dev/blog/tutorials/supabase-rls-best-practices)
- [Supabase Custom Claims and RBAC](https://supabase.com/docs/guides/database/postgres/custom-claims-and-role-based-access-control-rbac)
- [Multi-Tenant RLS on Supabase (AntStack)](https://www.antstack.com/blog/multi-tenant-applications-with-rls-on-supabase-postgress/)
- [Multi-Tenant DB Architecture Patterns (Bytebase)](https://www.bytebase.com/blog/multi-tenant-database-architecture-patterns-explained/)
- [Designing Postgres for Multi-Tenancy (Crunchy Data)](https://www.crunchydata.com/blog/designing-your-postgres-database-for-multi-tenancy)
- [RLS Security Caveats -- CVE-2024-10976 / CVE-2025-8713](https://medium.com/@instatunnel/multi-tenant-leakage-when-row-level-security-fails-in-saas-da25f40c788c)
- [FastAPI Stripe Integration Guide (2025)](https://www.fast-saas.com/blog/fastapi-stripe-integration/)
- [Stripe SaaS Subscription Docs](https://docs.stripe.com/get-started/use-cases/saas-subscriptions)
- [Stripe Webhook Subscription Events](https://docs.stripe.com/billing/subscriptions/webhooks)
- [Top Auth Solutions for FastAPI (2026)](https://workos.com/blog/top-authentication-solutions-fastapi-2026)

---
*Architecture research for: Cyphron SaaS Multi-Tenant Transformation*
*Researched: 2026-04-01*
