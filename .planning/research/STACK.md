# Stack Research: v3.0 SaaS Multi-Tenant Self-Service

**Domain:** SaaS multi-tenant self-service (security monitoring platform)
**Researched:** 2026-04-01
**Confidence:** HIGH (existing stack established, additions verified against PyPI and official docs)

**Scope:** This document covers ONLY new libraries/changes needed for v3.0 multi-tenancy, self-service auth, billing, client dashboard, and admin panel. The existing stack (FastAPI, SQLAlchemy async, Celery, React 19, Vite 8, shadcn/ui, Supabase PostgreSQL) is validated. v2.0 hardening additions (PyJWT, Secweb, structlog, Cloudflare Tunnel) are assumed to be in place.

---

## Existing Stack (DO NOT RE-ADD)

Already installed and working -- no changes needed:

| Library | Version | Used For | Status |
|---------|---------|----------|--------|
| FastAPI | >=0.115.12 | API framework | Working |
| SQLAlchemy async | >=2.0.40 | ORM + async DB access | Working |
| Alembic | >=1.15.2 | Database migrations | Working |
| asyncpg | >=0.30.0 | PostgreSQL async driver | Working |
| Celery + Redis | >=5.5.3 | Background tasks, scheduling | Working |
| Pydantic | >=2.11.3 | Validation, schemas | Working |
| PyJWT | >=2.12.1 | JWT token handling (operator auth, CF Access) | Working |
| pwdlib[bcrypt] | >=0.2.1 | Password hashing | Working |
| slowapi | >=0.1.9 | Rate limiting | Working |
| fastapi-mail | >=1.4.2 | Transactional email | Working |
| httpx | >=0.28.1 | Async HTTP client | Working |
| React | ^19.2.4 | Frontend framework | Working |
| React Router | ^7.13.1 | Client-side routing | Working |
| TanStack Query | ^5.91.2 | Server state management | Working |
| Zustand | ^5.0.12 | Client state management | Working |
| shadcn/ui + Radix | ^4.1.0 / ^1.4.3 | UI components | Working |
| Tailwind CSS | ^4.2.2 | Styling | Working |
| Recharts | ^3.8.0 | Charts/graphs | Working |
| Vite | ^8.0.1 | Build tool | Working |

---

## New Dependencies for v3.0

### 1. Multi-Tenancy: PostgreSQL RLS via SQLAlchemy Events (NO new library)

**No package to install.** Multi-tenancy is implemented using PostgreSQL's native Row-Level Security with SQLAlchemy's built-in event system.

| What | How | Why |
|------|-----|-----|
| `tenant_id` column on data tables | Alembic migration | Every row belongs to a tenant (client organization) |
| RLS policies | Alembic migration (SQL) | Database-level isolation -- a missed WHERE clause cannot leak data |
| `SET LOCAL app.current_tenant` | SQLAlchemy `after_begin` event | Sets tenant context per-transaction, automatically applied by RLS |
| `contextvars.ContextVar` | Python stdlib | Thread-safe tenant context propagation from FastAPI dependency to SQLAlchemy event |

**Why NOT a library (sqlalchemy-tenants, etc.):** The pattern is ~40 lines of code. Adding a dependency for this introduces a coupling point on a young, low-adoption library. The pattern is well-documented by Crunchy Data, AWS, and Supabase.

**Why NOT application-level filtering (`WHERE tenant_id = :id`):** One missed filter = cross-tenant data leak. RLS enforces at the database layer. Even if application code has a bug, the database blocks unauthorized access. For a security product, this is non-negotiable.

**Why NOT schema-per-tenant:** One PostgreSQL schema per tenant means managing N schemas for N tenants, complex migrations, connection pooling headaches. For 1-50 tenants, shared-schema with RLS is the standard approach.

**Implementation: database.py modification**

```python
from contextvars import ContextVar
from sqlalchemy import event, text

_current_tenant: ContextVar[int | None] = ContextVar("current_tenant", default=None)

@event.listens_for(AsyncSessionLocal, "after_begin")
def set_tenant_on_session(session, transaction, connection):
    tenant_id = _current_tenant.get(None)
    if tenant_id is not None:
        connection.execute(text("SET LOCAL app.current_tenant = :tid"), {"tid": str(tenant_id)})
```

**RLS policy (Alembic migration):**

```sql
-- On each tenant-scoped table (clients, domains, endpoints, alerts, etc.)
ALTER TABLE clients ENABLE ROW LEVEL SECURITY;
ALTER TABLE clients FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_isolation ON clients
    USING (id = current_setting('app.current_tenant', true)::integer);

-- For child tables (domains, endpoints, alerts, monitor_results, etc.)
CREATE POLICY tenant_isolation ON domains
    USING (client_id = current_setting('app.current_tenant', true)::integer);
```

**Note:** Migration 010 already enables RLS on all tables with `FORCE ROW LEVEL SECURITY` but has no policies. v3.0 adds the actual policies with tenant_id filtering.

**Confidence:** HIGH -- native PostgreSQL feature, migration 010 already prepared, pattern verified by multiple authoritative sources.

---

### 2. Client Self-Service Auth: Supabase Auth

| Library | Version | Purpose | Why Recommended |
|---------|---------|---------|-----------------|
| `supabase` (Python SDK) | >=2.28.3 | Server-side Supabase Auth admin operations | Create auth users, set app_metadata (tenant_id, role), manage accounts. Free with existing Supabase project. |
| `@supabase/supabase-js` | ^2.49 | Frontend auth SDK | Pre-built signup/login flows, session management, automatic token refresh. Pairs with PyJWT backend verification. |

**Critical architecture decision: DUAL AUTH SYSTEM**

| Aspect | Operator Auth (existing) | Client Auth (new) |
|--------|--------------------------|-------------------|
| Who | Henrique (admin) | PME clients (self-service) |
| Method | Cookie-based sessions | Supabase Auth JWT |
| Storage | `sessions` table in DB | Supabase Auth (managed) |
| Password | pwdlib/bcrypt, `users` table | Supabase Auth (managed) |
| Verification | `get_current_user()` dependency | New `get_current_client()` dependency |
| Signup | Manual (no public signup) | Self-service via Supabase Auth |
| Features needed | Login, logout, password change | Signup, email verification, OAuth, password reset, magic links |

**Why keep existing operator auth instead of migrating everything to Supabase Auth:**
1. Operator auth is internal, proven, and simple. Rewriting it gains nothing and risks regression.
2. Operator and client are fundamentally different roles with different access patterns. Mixing them in one auth system creates complexity.
3. Supabase Auth excels at self-service (signup, email verification, OAuth) -- exactly what clients need but operators do not.

**Why Supabase Auth for clients instead of building custom signup:**
1. Already using Supabase for DB -- Auth is free, no additional cost.
2. Email verification, password reset, magic links, and OAuth are built-in. Building these from scratch is weeks of work.
3. JWT with custom claims (`tenant_id`, `role`) feeds directly into RLS policies via `app_metadata`.
4. Frontend SDK handles token refresh, session persistence, and auth state automatically.

**Backend JWT verification (uses existing PyJWT, no new library):**

```python
# New dependency: get_current_client()
import jwt
from app.config import settings

async def get_current_client(request: Request) -> ClientContext:
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Not authenticated")

    token = auth_header.split(" ", 1)[1]
    try:
        payload = jwt.decode(
            token,
            settings.SUPABASE_JWT_SECRET,
            algorithms=["HS256"],
            audience="authenticated",
        )
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

    tenant_id = payload.get("app_metadata", {}).get("tenant_id")
    role = payload.get("app_metadata", {}).get("role", "member")

    # Set tenant context for RLS
    _current_tenant.set(tenant_id)

    return ClientContext(
        supabase_user_id=payload["sub"],
        tenant_id=tenant_id,
        role=UserRole(role),
        email=payload.get("email"),
    )
```

**Supabase Auth Hook for custom claims (configured in Supabase dashboard):**

The `custom_access_token` hook injects `tenant_id` and `role` into every JWT:

```sql
-- Supabase Auth Hook (PostgreSQL function)
CREATE OR REPLACE FUNCTION public.custom_access_token_hook(event jsonb)
RETURNS jsonb LANGUAGE plpgsql AS $$
DECLARE
    claims jsonb;
    tenant_record RECORD;
BEGIN
    claims := event->'claims';

    SELECT t.id, tm.role INTO tenant_record
    FROM tenant_members tm
    JOIN tenants t ON t.id = tm.tenant_id
    WHERE tm.auth_user_id = (event->>'user_id')::uuid
    LIMIT 1;

    IF tenant_record IS NOT NULL THEN
        claims := jsonb_set(claims, '{app_metadata,tenant_id}', to_jsonb(tenant_record.id));
        claims := jsonb_set(claims, '{app_metadata,role}', to_jsonb(tenant_record.role));
    END IF;

    event := jsonb_set(event, '{claims}', claims);
    RETURN event;
END;
$$;
```

**Confidence:** HIGH -- Supabase Auth is mature, supabase-py v2.28.3 verified on PyPI, PyJWT already installed, custom access token hooks are documented officially.

---

### 3. Billing: Stripe Subscriptions

| Library | Version | Purpose | Why Recommended |
|---------|---------|---------|-----------------|
| `stripe` (Python SDK) | >=15.0.0 | Subscription billing, payment processing, webhooks | Industry standard SaaS billing. Supports BRL, PIX (via EBANX), Boleto, credit cards. Customer Portal eliminates billing UI work. |
| `@stripe/stripe-js` | ^7.0 | Frontend Checkout/Portal redirects | Lightweight -- only redirects to Stripe-hosted pages. No payment form UI to build or maintain. |

**Why Stripe:**
1. **PIX support for Brazil** -- Stripe supports PIX via EBANX partnership since 2025. PIX Automatico enables recurring subscription payments. This is critical for Brazilian PMEs.
2. **Customer Portal** -- Stripe provides a fully hosted portal where clients manage subscriptions, update payment methods, download invoices. Zero billing UI to build.
3. **Webhook-driven** -- fits FastAPI perfectly. Stripe sends events (`invoice.paid`, `customer.subscription.updated`, etc.), backend updates subscription status. Idempotent by design.
4. **Checkout Sessions** -- Stripe-hosted checkout page. No PCI compliance burden. Client clicks "Assinar" -> redirects to Stripe -> pays -> webhook confirms -> access granted.
5. **Future scalability** -- PROJECT.md notes potential US market expansion. Stripe supports this natively without platform migration.

**Why NOT Brazilian-only gateways (Asaas, Vindi, AbacatePay, Pagar.me):**
- Asaas and Vindi lack a self-service Customer Portal -- you would need to build subscription management UI.
- AbacatePay has a Python SDK but is very young, limited subscription lifecycle features, and uncertain longevity.
- Pagar.me has better subscription support but still requires more custom UI than Stripe.
- None offer the international payment flexibility for potential US expansion.
- Stripe's transaction fee (3.49% + R$0.39 for PIX, ~4.99% for cards) on R$600/month plans is ~R$21-30/month -- acceptable for the operational simplicity gained.

**Integration architecture:**

```
Client clicks "Assinar Plano" on frontend
    -> Frontend calls POST /api/billing/checkout
    -> Backend creates stripe.checkout.Session(mode="subscription")
    -> Frontend redirects to Stripe-hosted checkout
    -> Client pays (PIX, card, boleto)
    -> Stripe sends webhook to POST /api/webhooks/stripe
    -> Backend verifies signature, updates tenant subscription status
    -> Client gains access to dashboard
```

**Webhook events to handle:**

| Event | Action |
|-------|--------|
| `checkout.session.completed` | Create tenant, link Stripe customer_id |
| `customer.subscription.created` | Activate tenant subscription |
| `customer.subscription.updated` | Update plan tier |
| `customer.subscription.deleted` | Deactivate tenant (grace period) |
| `invoice.paid` | Confirm payment, extend access |
| `invoice.payment_failed` | Flag tenant, send warning |

**Data model additions:**

```python
class Tenant(Base):
    __tablename__ = "tenants"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    stripe_customer_id: Mapped[str | None] = mapped_column(String(255), unique=True)
    stripe_subscription_id: Mapped[str | None] = mapped_column(String(255))
    plan: Mapped[str] = mapped_column(String(50), default="trial")  # trial, basic, enterprise
    subscription_status: Mapped[str] = mapped_column(String(50), default="trialing")
    trial_ends_at: Mapped[datetime | None]
    # ...
```

**v15.0.0 breaking change note:** All `decimal_string` fields changed from `str` to `Decimal`. Use `from decimal import Decimal` when reading/writing price-related fields.

**Confidence:** HIGH -- Stripe v15.0.0 verified on PyPI, PIX support verified via Stripe docs, Customer Portal well-documented.

---

### 4. Role-Based Access Control: Custom FastAPI Dependencies (NO new library)

**No package to install.** RBAC is implemented with Python enums and FastAPI's dependency injection.

| What | How | Why |
|------|-----|-----|
| Role definitions | `enum.Enum` (stdlib) | Type-safe, simple: `ADMIN`, `OWNER`, `MEMBER` |
| Permission enforcement | `Depends()` chains | `get_current_client -> require_role(Role.OWNER)` |
| Route grouping | FastAPI `APIRouter(dependencies=[...])` | Apply auth + role check to entire router |

**Why NOT external RBAC services (Auth0 FGA, Permit.io, WorkOS):**
- 3 roles total. External services are designed for 10+ roles with complex hierarchies.
- Adds external API call on every request (latency).
- Budget constraint -- these are paid services.
- The complexity does not justify the cost at 1-5 tenants.

**Role model:**

```python
from enum import Enum

class UserRole(str, Enum):
    ADMIN = "admin"      # Henrique -- platform metrics, plan management
    OWNER = "owner"      # PME owner who created the tenant
    MEMBER = "member"    # Additional users added to tenant

# Permission dependency
def require_role(*roles: UserRole):
    async def checker(client: ClientContext = Depends(get_current_client)):
        if client.role not in roles:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return client
    return checker

# Usage on routes
@router.get("/settings", dependencies=[Depends(require_role(UserRole.OWNER))])
async def tenant_settings(): ...
```

**Route segmentation in App.tsx (frontend):**

```
/login                    -> Public (Supabase Auth)
/signup                   -> Public (Supabase Auth)
/dashboard/*              -> Client routes (JWT auth, any role)
/dashboard/settings       -> Client routes (owner only)
/admin/*                  -> Admin routes (cookie auth, Henrique only)
```

**Confidence:** HIGH -- standard FastAPI pattern, no dependencies needed.

---

### 5. Frontend: New Libraries for Self-Service Features

| Library | Version | Purpose | Why Recommended |
|---------|---------|---------|-----------------|
| `@supabase/supabase-js` | ^2.49 | Client auth (signup, login, session, token refresh) | Official Supabase frontend SDK. Handles email verification flow, password reset, OAuth, automatic token refresh. |
| `@stripe/stripe-js` | ^7.0 | Stripe Checkout and Customer Portal redirects | Lightweight. Only used for `loadStripe()` -> `redirectToCheckout()`. No payment form UI to build. |
| `react-hook-form` | ^7.56 | Form management | Uncontrolled forms with validation. Essential for signup, onboarding, tenant settings, domain CRUD. Performance advantage over controlled forms. |
| `@hookform/resolvers` | ^5.0 | Zod resolver for react-hook-form | Connects zod schemas to form validation. |
| `zod` | ^3.25 | Runtime schema validation | Type-safe validation that mirrors backend Pydantic schemas. Used in forms and API response validation. |

**Why these and not alternatives:**

| Recommended | Alternative | Why Not Alternative |
|-------------|-------------|---------------------|
| `react-hook-form` | Formik | Formik uses controlled inputs (re-renders on every keystroke). react-hook-form uses uncontrolled inputs (better performance). react-hook-form has larger community in 2026. |
| `zod` | yup, joi | zod is TypeScript-first, smaller bundle, better inference. yup is runtime-only. zod pairs naturally with TypeScript and Pydantic. |
| `@supabase/supabase-js` | Custom fetch + token management | Supabase SDK handles token refresh, session persistence, auth state listeners. Building this from scratch is error-prone. |
| `@stripe/stripe-js` | Direct Stripe API calls | Stripe.js is required for PCI compliance when redirecting to Checkout. |

**What NOT to add on frontend:**

| Avoid | Why | Already Covered By |
|-------|-----|-------------------|
| Additional state management (Redux, Jotai, MobX) | Zustand + TanStack Query cover all needs | Zustand (client state) + TanStack Query (server state) |
| UI component library (MUI, Ant Design, Mantine) | Would conflict with shadcn/ui | shadcn/ui + Radix (already installed) |
| Router replacement (TanStack Router) | React Router v7 is established, supports role-based layouts | React Router ^7.13.1 |
| CSS framework change | Tailwind v4 is established | Tailwind CSS ^4.2.2 |
| Chart library change | Recharts is working | Recharts ^3.8.0 |
| i18n library | Not needed yet. All PT-BR. Add only when US expansion is actual. | Hardcoded PT-BR strings |

**Confidence:** HIGH -- all libraries verified compatible with React 19, standard ecosystem choices.

---

### 6. Backend: New Libraries Summary

| Library | Version | Purpose | Why |
|---------|---------|---------|-----|
| `stripe` | >=15.0.0 | Subscriptions, billing, webhooks | Industry standard, PIX support, Customer Portal |
| `supabase` | >=2.28.3 | Auth admin operations only | Create users, set app_metadata (tenant_id, role). NOT for DB queries. |

**What NOT to add on backend:**

| Avoid | Why | Use Instead |
|-------|-----|-------------|
| `supabase` for database queries | Adds REST API layer on top of SQLAlchemy. Double abstraction, loses async benefits, breaks RLS context. | SQLAlchemy async (already in stack) |
| `fastapi-users` | Opinionated user model, conflicts with dual-auth architecture, would need heavy customization | Custom `get_current_client()` + `get_current_operator()` dependencies |
| `authlib` / `python-jose` | PyJWT already installed, handles all JWT needs. python-jose is abandoned. | PyJWT >=2.12.1 (in requirements) |
| `casbin` / `permit-python` | Overkill for 3-role RBAC. External dependency on every request. | Python enum + FastAPI Depends |
| New task queue (Dramatiq, Huey, ARQ) | Celery + Redis established and working. No reason to switch. | Celery (already in stack) |
| ORM replacement (Tortoise, Prisma Python) | SQLAlchemy async is mature, well-integrated. Migration would be massive. | SQLAlchemy >=2.0.40 |

**Confidence:** HIGH -- minimal additions, maximum reuse of existing stack.

---

## Complete Installation Commands

### Backend (requirements.txt additions)

```
# v3.0 SaaS additions
stripe>=15.0.0
supabase>=2.28.3
```

### Frontend (npm install)

```bash
# Auth
npm install @supabase/supabase-js

# Billing
npm install @stripe/stripe-js

# Forms + Validation
npm install react-hook-form @hookform/resolvers zod
```

---

## New Environment Variables

### Backend (.env additions)

```env
# Supabase Auth (new for v3.0)
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_ANON_KEY=eyJ...
SUPABASE_SERVICE_ROLE_KEY=eyJ...  # Admin-only, never expose to frontend
SUPABASE_JWT_SECRET=your-jwt-secret  # From Supabase dashboard > Settings > API > JWT Secret

# Stripe (new for v3.0)
STRIPE_SECRET_KEY=sk_live_...
STRIPE_PUBLISHABLE_KEY=pk_live_...
STRIPE_WEBHOOK_SECRET=whsec_...
STRIPE_PRICE_ID_BASIC=price_...       # R$600/month plan
STRIPE_PRICE_ID_ENTERPRISE=price_...  # Custom enterprise plan
```

### Frontend (.env additions)

```env
# Supabase Auth (new for v3.0)
VITE_SUPABASE_URL=https://your-project.supabase.co
VITE_SUPABASE_ANON_KEY=eyJ...

# Stripe (new for v3.0)
VITE_STRIPE_PUBLISHABLE_KEY=pk_live_...
```

---

## New Data Models (Schema Additions)

### Tenant Model (replaces current `Client` as org-level entity)

The current `Client` model represents a monitored client. For multi-tenancy, introduce a `Tenant` model that represents the organization (PME company) that owns the subscription and has users.

```python
class Tenant(TimestampMixin, Base):
    __tablename__ = "tenants"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255))            # Company name
    slug: Mapped[str] = mapped_column(String(100), unique=True)  # URL-friendly identifier
    stripe_customer_id: Mapped[str | None] = mapped_column(String(255), unique=True)
    stripe_subscription_id: Mapped[str | None] = mapped_column(String(255))
    plan: Mapped[str] = mapped_column(String(50), default="trial")
    subscription_status: Mapped[str] = mapped_column(String(50), default="trialing")
    trial_ends_at: Mapped[datetime | None]
    max_domains: Mapped[int] = mapped_column(default=3)       # Plan-based limit
```

### TenantMember Model (links Supabase Auth users to tenants)

```python
class TenantMember(TimestampMixin, Base):
    __tablename__ = "tenant_members"
    id: Mapped[int] = mapped_column(primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"))
    auth_user_id: Mapped[str] = mapped_column(String(36), unique=True)  # Supabase Auth UUID
    email: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20), default="owner")  # owner, member
```

### Existing Client model modification

Add `tenant_id` column to `clients` table to link monitored clients to their tenant:

```python
# Add to Client model
tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"))
```

**Confidence:** HIGH -- follows standard multi-tenant SaaS patterns.

---

## Version Compatibility Matrix

| Package A | Compatible With | Notes |
|-----------|-----------------|-------|
| `stripe>=15.0.0` | Python >=3.9 | **Breaking:** `decimal_string` fields changed from `str` to `Decimal`. Use `from decimal import Decimal`. |
| `supabase>=2.28.3` | Python >=3.9 | Async client: `from supabase import acreate_client`. Use async for FastAPI. |
| `PyJWT>=2.12.1` | Supabase JWT | Verify with `algorithms=["HS256"]`, `audience="authenticated"`. Use SUPABASE_JWT_SECRET. |
| `@supabase/supabase-js ^2.49` | React 19 | Works with React 19. `createClient()` with project URL and anon key. |
| `@stripe/stripe-js ^7.0` | React 19 | Lightweight -- only for `redirectToCheckout()` and portal redirects. |
| `react-hook-form ^7.56` | React 19 | Full React 19 support since v7.54. |
| `zod ^3.25` | `@hookform/resolvers ^5.0` | Pair for type-safe form validation. |
| React Router ^7.13.1 | Role-based layouts | Nested `<Route element={<Layout />}>` with `<Outlet />`. Already using this pattern in `App.tsx`. |
| SQLAlchemy `after_begin` event | asyncpg, Supabase | Works with async sessions. `SET LOCAL` scoped to transaction. |
| PostgreSQL RLS | Supabase PostgreSQL | Native feature, `current_setting()` reads `SET LOCAL` values. |

---

## Stack Patterns by Variant

### Client-facing routes (self-service dashboard)

```
Auth:    Supabase Auth JWT -> PyJWT verification -> get_current_client() -> sets _current_tenant ContextVar
Data:    SQLAlchemy queries with RLS tenant isolation via SET LOCAL
Billing: Stripe Checkout + Customer Portal (Stripe-hosted)
State:   TanStack Query (server state) + Zustand (UI state)
Forms:   react-hook-form + zod
```

### Operator/admin routes (Henrique's platform panel)

```
Auth:    Cookie-based session -> get_current_operator() (existing)
Data:    SQLAlchemy queries WITHOUT tenant filter -- admin sees platform metrics only
State:   TanStack Query + Zustand (same as client)
Note:    Admin panel shows aggregate metrics (MRR, active tenants, churn), NOT client security data
```

### Webhook routes (Stripe)

```
Auth:    Stripe webhook signature verification (stripe.Webhook.construct_event)
Data:    Direct DB update to tenant subscription status
Async:   Optionally queue Celery task for heavy processing (emails, access changes)
```

### Public routes (marketing/signup)

```
Auth:    None (public pages)
Auth:    Supabase Auth (signup/login forms)
Data:    None (static content + auth SDK calls)
```

---

## Sources

- [supabase-py on PyPI](https://pypi.org/project/supabase/) -- v2.28.3, March 2026 (HIGH confidence)
- [Supabase Auth Architecture](https://supabase.com/docs/guides/auth/architecture) -- JWT-based, GoTrue fork (HIGH confidence)
- [Supabase Custom Claims RBAC](https://supabase.com/docs/guides/database/postgres/custom-claims-and-role-based-access-control-rbac) -- tenant_id in JWT via Auth Hooks (HIGH confidence)
- [Supabase Custom Access Token Hook](https://supabase.com/docs/guides/auth/auth-hooks/custom-access-token-hook) -- inject tenant_id into JWT (HIGH confidence)
- [Supabase RLS documentation](https://supabase.com/docs/guides/database/postgres/row-level-security) -- native PostgreSQL feature (HIGH confidence)
- [stripe-python on PyPI](https://pypi.org/project/stripe/) -- v15.0.0, March 2026 (HIGH confidence)
- [Stripe PIX support](https://stripe.com/en-br/resources/more/pix-replacing-cards-cash-brazil) -- via EBANX, PIX Automatico for subscriptions (HIGH confidence)
- [Stripe Customer Portal docs](https://docs.stripe.com/customer-management) -- self-service subscription management (HIGH confidence)
- [Stripe Subscription Webhooks](https://docs.stripe.com/billing/subscriptions/webhooks) -- event-driven subscription lifecycle (HIGH confidence)
- [Stripe Checkout integration](https://docs.stripe.com/billing/subscriptions/build-subscriptions) -- subscription checkout flow (HIGH confidence)
- [PyJWT on PyPI](https://pypi.org/project/PyJWT/) -- v2.12.1, already in requirements.txt (HIGH confidence)
- [Tenant Isolation with PG RLS and SQLAlchemy](https://personal-web-9c834.web.app/blog/pg-tenant-isolation/) -- set_config + before_cursor_execute pattern (MEDIUM confidence, verified by Crunchy Data, AWS)
- [SQLAlchemy RLS Guide (AtlasGo)](https://atlasgo.io/guides/orms/sqlalchemy/row-level-security) -- RLS with SQLAlchemy ORM (MEDIUM confidence)
- [FastAPI + Supabase Auth](https://dev.to/j0/integrating-fastapi-with-supabase-auth-780) -- JWT verification pattern (MEDIUM confidence)
- [FastAPI RBAC patterns](https://app-generator.dev/docs/technologies/fastapi/rbac.html) -- dependency-based permission enforcement (MEDIUM confidence)
- [React Router v7 Protected Routes](https://blog.logrocket.com/authentication-react-router-v7/) -- role-based layouts with Outlet (MEDIUM confidence)
- [react-hook-form docs](https://react-hook-form.com/) -- React 19 support confirmed (HIGH confidence)

---
*Stack research for: Cyphron v3.0 SaaS Multi-Tenant Self-Service*
*Researched: 2026-04-01*
