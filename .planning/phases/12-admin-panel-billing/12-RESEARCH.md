# Phase 12: Admin Panel & Billing - Research

**Researched:** 2026-04-09
**Domain:** Stripe billing integration + admin panel for FastAPI/React SaaS
**Confidence:** HIGH

## Summary

Phase 12 adds two major subsystems: (1) an admin panel at `/admin/*` for platform metrics, client overview, plan management, and system health, and (2) Stripe Checkout integration for subscription billing with PIX + credit card support. The admin panel follows established patterns from existing operator endpoints (`admin_invitations.py`, `dashboard.py`) with `get_current_user` dependency injection. Stripe integration uses `stripe` Python SDK v15.0.1 for backend (Checkout Sessions, Customer Portal Sessions, webhook verification) and redirect-based flow on the frontend (no Stripe.js embed needed for Checkout mode).

**Critical PIX finding:** Standard PIX in Stripe Checkout only supports one-time payments (`mode='payment'`). For subscription mode (`mode='subscription'`), PIX requires "Pix Automatico" which is currently invite-only for Brazilian Stripe accounts. The practical architecture must use credit card as the primary recurring payment method via Checkout subscription mode, with PIX as a secondary option either via Pix Automatico (if the Stripe Brazil account is approved) or via `send_invoice` collection method where each invoice generates a PIX payment link for manual payment each billing cycle.

**Primary recommendation:** Build subscription flow with `stripe.checkout.Session.create(mode='subscription')` using credit card as the default. Add PIX support as a configuration flag that can be enabled once Pix Automatico access is verified. Design the webhook handler to be idempotent using `stripe_event_id` stored in a dedicated table. Use `stripe.billing_portal.Session.create()` for all self-service payment management (updating cards, viewing invoices, canceling).

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** Admin em rotas proprias /admin/* com login dedicado /admin/login. Seguranca maxima, zero interferencia na landing page e experiencia do cliente. Cloudflare Access protege /admin/* a nivel de rede.
- **D-02:** 4 secoes no admin: metricas de negocio (MRR, total clientes, distribuicao planos, signups recentes), saude do sistema (Celery tasks, status monitors, erros), overview de clientes (nome, plano, status -- SEM dados de seguranca), gestao de planos (CRUD de tiers).
- **D-03:** Refresh manual (dados carregam no page load + botao refresh). Sem polling ou WebSocket. Suficiente para operador solo <50 clientes.
- **D-04:** Mesmo dominio com paths -- `cyphron.com.br/` (landing), `/login` (cliente), `/admin/login` (operador). Deploy unico, landing limpa sem botao login (invite-only, Phase 11), Cloudflare Access protege /admin. Path na URL nao e falha de seguranca -- protecao e server-side (CF Access + auth + rate limit).
- **D-05:** Modelo de Plan flexivel no banco que suporta N planos com limites configuraveis (dominios, endpoints, frequencia, features). Estrutura pronta para multiplos tiers futuros.
- **D-06:** Comeca com 1 plano "Completo" (R$4.500 setup + R$600/mes). Acesso total a todas as features. [accelerator program] definira pricing e tiers adicionais depois -- banco ja suporta.
- **D-07:** Admin pode criar, editar limites e desativar planos via CRUD no painel (ADMIN-02).
- **D-08:** Stripe Checkout integrado ao fluxo: cliente ativa conta via convite -> ve dashboard com dados reais (wow moment) -> e redirecionado para Stripe Checkout para assinar. Pagamento apos ativacao, nao antes.
- **D-09:** Metodos de pagamento: PIX + cartao de credito. Ambos habilitados no Stripe Checkout como flags de configuracao.
- **D-10:** Desenvolvimento usa Stripe em modo teste (test API keys). Conta Stripe Brasil + CNPJ (MEI minimo) sao pre-requisitos para go-live, nao para desenvolvimento.
- **D-11:** Webhooks Stripe para lifecycle de subscription: `customer.subscription.created`, `customer.subscription.updated`, `customer.subscription.deleted`, `invoice.paid`, `invoice.payment_failed`. Atualizam status do cliente no banco automaticamente.
- **D-12:** Quando subscription falha (payment_failed), cliente tem 7 dias de grace period. Durante o grace, monitors continuam rodando e Stripe envia lembretes automaticos. Apos 7 dias, acesso ao dashboard e bloqueado -- cliente ve pagina "Sua assinatura esta inativa" com botao para Stripe Customer Portal.
- **D-13:** Cliente ve "Meu Plano" na pagina de configuracoes: nome do plano, proxima cobranca, botao para Stripe Customer Portal (gerenciar pagamento/cartao). Atende BILL-03.
- **D-14:** Feature gating simples por enquanto: plano unico = acesso total. Estrutura no banco permite limites por plano (max_domains, max_endpoints, monitor_interval_minutes, etc.) para enforcement futuro quando tiver multiplos tiers.

### Claude's Discretion
- Layout visual das paginas admin (cards, tabelas, graficos de metricas)
- Schema das tabelas Plan e Subscription no banco (campos, constraints, indexes)
- Endpoints admin: /api/admin/metrics, /api/admin/clients, /api/admin/plans, /api/admin/system-health
- Endpoints billing: /api/client/billing/checkout-session, /api/client/billing/portal-session, /api/webhooks/stripe
- Stripe Customer Portal configuration (quais acoes o cliente pode fazer)
- Logica de calculo de MRR e distribuicao de planos
- Pagina de bloqueio por inadimplencia (design e copy)
- Enforcement de feature limits no middleware/dependency injection

### Deferred Ideas (OUT OF SCOPE)
- Criacao de CNPJ/MEI -- Pre-requisito de go-live, [accelerator program] orienta estrutura juridica
- Verificacao PIX Automatico -- Depende de conta Stripe Brasil verificada
- Multiplos tiers de plano -- Banco suporta, [accelerator program] define pricing e limites por tier
- Precos na landing page -- Quando tiver tiers definidos (pode ser post-Phase 12)
- Self-service troca de plano -- Out of scope (REQUIREMENTS.md), admin altera manualmente para <50 clientes
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| ADMIN-01 | Admin pode ver metricas da plataforma (total clientes, MRR estimado, distribuicao de planos, signups recentes) | Admin metrics endpoint pattern with SQLAlchemy aggregate queries; Recharts for frontend visualization |
| ADMIN-02 | Admin pode gerenciar planos/tiers (criar, editar, desativar) | Plan CRUD endpoints with Pydantic schemas; shadcn table + dialog components |
| ADMIN-03 | Admin pode ver overview de clientes (nome, plano, status) SEM acessar dados de seguranca | Client overview query joining Client+Subscription excluding security tables; explicit LGPD Art. 46 enforcement |
| ADMIN-04 | Admin pode ver saude do sistema (tasks Celery, status de monitoramento) | Celery inspect API for worker/task status; Redis ping; beat schedule from celery_app.py |
| BILL-01 | Banco suporta modelo de planos/tiers com limites de features (dominios, endpoints, frequencia) | Plan model with JSON/column-based limits; flexible schema supporting N tiers |
| BILL-02 | Plano do cliente determina limites de acesso a features | Feature gating middleware/dependency checking client.plan limits |
| BILL-03 | Cliente pode ver seu plano atual e uso | "Meu Plano" section in Settings page with Stripe Customer Portal redirect |
| BILL-04 | Integracao Stripe permite processamento de pagamento automatizado | stripe Python SDK v15.0.1; Checkout Sessions + webhooks + Customer Portal |
| BILL-05 | Cliente pode assinar e pagar via Stripe Checkout (suporte a PIX) | Checkout Session with mode='subscription'; PIX via config flag (Pix Automatico when available) |
</phase_requirements>

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| stripe | 15.0.1 | Stripe API integration (Checkout, Portal, Webhooks) | Official Python SDK, active maintenance, type hints since v5+ [VERIFIED: pip index versions stripe] |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| Recharts | 3.8.0 | MRR trend charts, plan distribution pie charts | Already in frontend package.json for dashboard graphs [VERIFIED: package.json] |
| shadcn/ui | 4.1.0 | Admin panel cards, tables, dialogs, badges | Already in frontend stack, use Card/Table/Dialog/Badge [VERIFIED: package.json] |
| date-fns | 4.1.0 | Date formatting for next billing date, signups timeline | Already in frontend dependencies [VERIFIED: package.json] |
| lucide-react | 0.577.0 | Icons for admin panel and billing UI | Already in frontend dependencies [VERIFIED: package.json] |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Stripe Checkout (hosted) | Stripe Elements (embedded) | Elements requires more frontend code, PCI scope increases; Checkout is simpler and handles PIX/card toggle [CITED: docs.stripe.com/payments/checkout] |
| stripe.billing_portal.Session | Custom billing management UI | Portal is Stripe-hosted, zero frontend work for card updates, cancellation, invoice history [CITED: docs.stripe.com/customer-management] |
| Custom admin charts | Flower (Celery monitoring) | Flower is separate service, overkill for <50 clients; simple Celery inspect API call suffices [ASSUMED] |

**Installation:**
```bash
pip install stripe>=15.0.0
```

**Version verification:** stripe 15.0.1 released 2026-04-01, pins API version 2026-03-25.dahlia [VERIFIED: pip index versions stripe, PyPI]

## Architecture Patterns

### Recommended Project Structure
```
backend/app/
  api/
    admin_metrics.py       # /api/admin/metrics — MRR, clients, plan distribution, signups
    admin_plans.py         # /api/admin/plans — CRUD for plans
    admin_clients.py       # /api/admin/clients — Client overview (no security data)
    admin_system.py        # /api/admin/system-health — Celery workers, beat schedule, Redis
    client_billing.py      # /api/client/billing/* — Checkout session, portal session, plan info
    stripe_webhooks.py     # /api/webhooks/stripe — Signature verification + event dispatch
  models/
    plan.py                # Plan model with limits
    subscription.py        # Subscription model tracking Stripe state
    stripe_event.py        # Idempotency table for processed webhook events
  services/
    billing_service.py     # Stripe Checkout + Portal session creation, subscription management
    plan_service.py        # Plan CRUD business logic
    feature_gate.py        # Feature limit enforcement dependency
  repositories/
    plan_repo.py           # Plan queries
    subscription_repo.py   # Subscription queries

frontend/src/
  pages/admin/
    AdminMetrics.tsx       # Platform metrics dashboard
    AdminClients.tsx       # Client overview table
    AdminPlans.tsx         # Plan CRUD management
    AdminSystemHealth.tsx  # System health dashboard
  pages/dashboard/
    SettingsPage.tsx        # Existing — add "Meu Plano" section
  pages/
    SubscriptionInactive.tsx  # Blocked page for overdue clients
  api/
    admin.ts               # Admin API calls (operator cookie auth)
    billing.ts             # Client billing API calls (Supabase JWT auth)
  layouts/
    AdminLayout.tsx        # Admin shell with sidebar navigation
```

### Pattern 1: Stripe Checkout Session Flow (Backend)
**What:** Create a Stripe Checkout session and return the URL for client redirect
**When to use:** When client clicks "Assinar" after activation and dashboard preview
**Example:**
```python
# Source: stripe-samples/checkout-single-subscription + Stripe API docs
import stripe
from fastapi import APIRouter, Depends, HTTPException
from app.config import settings
from app.api.deps import get_current_client_user, get_db_tenant
from app.models.client_user import ClientUser

router = APIRouter(prefix="/api/client/billing", tags=["client-billing"])

stripe.api_key = settings.STRIPE_SECRET_KEY

@router.post("/checkout-session")
async def create_checkout_session(
    client_user: ClientUser = Depends(get_current_client_user),
    session = Depends(get_db_tenant),
):
    """Create Stripe Checkout session for subscription."""
    # Ensure client has a Stripe customer ID (create if not)
    stripe_customer_id = await _ensure_stripe_customer(client_user, session)

    checkout_session = stripe.checkout.Session.create(
        customer=stripe_customer_id,
        mode="subscription",
        line_items=[{
            "price": settings.STRIPE_PRICE_ID,  # Pre-created in Stripe Dashboard
            "quantity": 1,
        }],
        success_url=f"{settings.FRONTEND_URL}/dashboard?checkout=success",
        cancel_url=f"{settings.FRONTEND_URL}/dashboard?checkout=cancelled",
        metadata={
            "client_id": str(client_user.client_id),
        },
    )
    return {"checkout_url": checkout_session.url}
```

### Pattern 2: Webhook Handler with Idempotency (Backend)
**What:** Receive Stripe webhooks, verify signature, process idempotently
**When to use:** For all Stripe lifecycle events
**Example:**
```python
# Source: stripe/stripe-python examples/webhooks.py + FastAPI adaptation
import stripe
from fastapi import APIRouter, Request, HTTPException
from stripe import SignatureVerificationError
from sqlalchemy import select
from app.config import settings
from app.database import get_db
from app.models.stripe_event import StripeEvent

router = APIRouter(tags=["stripe-webhooks"])

@router.post("/api/webhooks/stripe")
async def stripe_webhook(request: Request):
    """Handle Stripe webhook events with signature verification and idempotency."""
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")

    try:
        event = stripe.Webhook.construct_event(
            payload=payload,
            sig_header=sig_header,
            secret=settings.STRIPE_WEBHOOK_SECRET,
        )
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid payload")
    except SignatureVerificationError:
        raise HTTPException(status_code=400, detail="Invalid signature")

    # Idempotency check — skip already-processed events
    async for session in get_db():
        existing = await session.execute(
            select(StripeEvent).where(StripeEvent.event_id == event["id"])
        )
        if existing.scalar_one_or_none():
            return {"status": "already_processed"}

        # Record event BEFORE processing (prevents duplicates on retry)
        stripe_event = StripeEvent(
            event_id=event["id"],
            event_type=event["type"],
        )
        session.add(stripe_event)
        await session.flush()

        # Dispatch to handler
        await _handle_event(event, session)
        await session.commit()

    return {"status": "ok"}
```

### Pattern 3: Customer Portal Session (Backend)
**What:** Create a Stripe Customer Portal session for self-service management
**When to use:** When client clicks "Gerenciar Pagamento" in settings
**Example:**
```python
# Source: docs.stripe.com/customer-management/integrate-customer-portal
@router.post("/portal-session")
async def create_portal_session(
    client_user: ClientUser = Depends(get_current_client_user),
    session = Depends(get_db_tenant),
):
    """Create Stripe Customer Portal session for self-service management."""
    subscription = await _get_active_subscription(client_user.client_id, session)
    if not subscription or not subscription.stripe_customer_id:
        raise HTTPException(status_code=400, detail="No active subscription")

    portal_session = stripe.billing_portal.Session.create(
        customer=subscription.stripe_customer_id,
        return_url=f"{settings.FRONTEND_URL}/dashboard/configuracoes",
    )
    return {"portal_url": portal_session.url}
```

### Pattern 4: Feature Gate Dependency (Backend)
**What:** FastAPI dependency that checks client's plan limits before endpoint execution
**When to use:** On any client endpoint that should be restricted by plan
**Example:**
```python
# Feature gating as FastAPI dependency
from fastapi import Depends, HTTPException
from app.models.client_user import ClientUser
from app.api.deps import get_current_client_user, get_db_tenant

async def require_active_subscription(
    client_user: ClientUser = Depends(get_current_client_user),
    session = Depends(get_db_tenant),
):
    """Block access if subscription is inactive (past grace period)."""
    subscription = await _get_subscription(client_user.client_id, session)
    if not subscription:
        raise HTTPException(status_code=402, detail="subscription_required")
    if subscription.status == "past_due" and subscription.grace_expires_at < datetime.utcnow():
        raise HTTPException(status_code=402, detail="subscription_inactive")
    return client_user
```

### Pattern 5: Admin Metrics Computation (Backend)
**What:** Aggregate queries for platform metrics
**When to use:** Admin dashboard metrics endpoint
**Example:**
```python
# Source: Adapted from existing dashboard.py pattern
from sqlalchemy import select, func
from app.models.client import Client
from app.models.subscription import Subscription

async def compute_platform_metrics(session):
    """Compute admin-visible platform metrics (no security data)."""
    total_clients = await session.scalar(select(func.count(Client.id)))

    # MRR = sum of active subscriptions' monthly amounts
    mrr = await session.scalar(
        select(func.sum(Subscription.monthly_amount_cents))
        .where(Subscription.status.in_(["active", "trialing", "past_due"]))
    ) or 0

    # Plan distribution
    plan_dist = await session.execute(
        select(
            Subscription.plan_id,
            func.count(Subscription.id)
        )
        .where(Subscription.status != "canceled")
        .group_by(Subscription.plan_id)
    )

    # Recent signups (last 30 days)
    thirty_days_ago = datetime.utcnow() - timedelta(days=30)
    recent_signups = await session.scalar(
        select(func.count(Client.id))
        .where(Client.created_at >= thirty_days_ago)
    )

    return {
        "total_clients": total_clients,
        "mrr_cents": mrr,
        "mrr_display": f"R$ {mrr / 100:,.2f}",
        "plan_distribution": [
            {"plan_id": row[0], "count": row[1]}
            for row in plan_dist.all()
        ],
        "recent_signups": recent_signups,
    }
```

### Pattern 6: Admin Layout (Frontend)
**What:** Dedicated admin layout with sidebar navigation (separate from client DashboardLayout)
**When to use:** All /admin/* pages except /admin/login
**Example:**
```tsx
// Follow existing DashboardLayout pattern but for admin
// Uses apiClient (cookie auth) NOT clientApiClient (JWT auth)
import { apiClient } from "@/lib/api-client"

// Admin API calls use operator cookie auth
export function getAdminMetrics() {
  return apiClient<AdminMetricsResponse>("/api/admin/metrics")
}

export function getAdminClients() {
  return apiClient<AdminClientsResponse>("/api/admin/clients")
}
```

### Anti-Patterns to Avoid
- **Exposing Stripe Secret Key to frontend:** Never send STRIPE_SECRET_KEY to client. Only STRIPE_PUBLISHABLE_KEY goes to frontend, and even that is only needed for Stripe Elements (not for redirect-based Checkout). [CITED: docs.stripe.com/keys]
- **Processing webhook body as JSON before signature verification:** Must use raw bytes (`await request.body()`) not parsed JSON for `construct_event`. Parsing modifies whitespace and breaks signature. [VERIFIED: stripe-python examples/webhooks.py]
- **Trusting Stripe event data without verification:** Always verify signature. Never skip `construct_event` even in development. [CITED: docs.stripe.com/webhooks/signature]
- **Admin endpoint returning security data:** Admin endpoints MUST NOT join or return data from alerts, monitor_results, cve_findings, access_logs, or any security-related tables. LGPD Art. 46 compliance is a selling point. [LOCKED: D-02, D-04 from Phase 9 CONTEXT]
- **Building custom billing UI:** The Customer Portal handles card updates, cancellation, invoice viewing. Do NOT build custom forms for these. [LOCKED: D-08]

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Subscription billing UI | Custom payment form, card input, PIX QR code display | Stripe Checkout (hosted page) | PCI compliance, handles 3DS, multiple payment methods, localization [CITED: docs.stripe.com/payments/checkout] |
| Payment method management | Custom card update form | Stripe Customer Portal | Stripe-hosted, zero PCI scope, handles cancellation, invoice history [CITED: docs.stripe.com/customer-management] |
| Webhook signature verification | Custom HMAC validation | `stripe.Webhook.construct_event()` | Handles timestamp tolerance, multiple signatures, key rotation [VERIFIED: stripe-python SDK] |
| Payment retry logic | Custom cron to retry charges | Stripe Smart Retries | AI-optimized retry timing, configurable in Dashboard (recommended: 8 retries within 2 weeks) [CITED: docs.stripe.com/billing/revenue-recovery/smart-retries] |
| PIX QR code generation | Custom PIX integration | Stripe Checkout with PIX method | Stripe handles EBANX partnership, QR generation, payment confirmation [CITED: docs.stripe.com/payments/pix] |
| Dunning/reminder emails | Custom overdue email system | Stripe Dunning emails | Configurable in Dashboard, auto-sends reminders before subscription cancellation [CITED: docs.stripe.com/billing/revenue-recovery] |
| Idempotent event processing | Custom locking mechanism | Stripe event.id + DB unique constraint | Simple, reliable, Stripe guarantees unique event IDs [VERIFIED: Stripe docs + community consensus] |

**Key insight:** Stripe Checkout + Customer Portal eliminate ~80% of billing UI work. The backend only creates sessions (2 endpoints) and processes webhooks (1 endpoint). All payment UI, card management, invoice viewing, and cancellation flows are handled by Stripe's hosted pages.

## Common Pitfalls

### Pitfall 1: PIX Not Supported in Subscription Mode Without Pix Automatico
**What goes wrong:** Developer adds `payment_method_types: ['card', 'pix']` to a `mode='subscription'` Checkout session and it fails or PIX is silently ignored
**Why it happens:** Standard PIX in Stripe only supports one-time payments. Subscription mode requires Pix Automatico which is invite-only for Brazilian accounts. [VERIFIED: docs.stripe.com/payments/pix — "For Checkout in subscription mode, use Pix Automatico"]
**How to avoid:** Default to `mode='subscription'` with card. Make PIX a config flag (`STRIPE_PIX_ENABLED=false`). When Pix Automatico access is granted, enable it. Alternative: use `collection_method='send_invoice'` on the subscription so each invoice can be paid via PIX one-time payment.
**Warning signs:** Stripe API errors when creating session with PIX + subscription mode; PIX option not appearing in Checkout

### Pitfall 2: Webhook Body Parsing Before Signature Verification
**What goes wrong:** FastAPI auto-parses JSON body, breaking Stripe signature verification
**Why it happens:** If endpoint declares `body: dict` parameter, FastAPI consumes and re-serializes the body, changing whitespace
**How to avoid:** Use `request: Request` and `await request.body()` to get raw bytes. Do NOT declare Pydantic body parameter on webhook endpoint. [VERIFIED: stripe-python examples + FastAPI community patterns]
**Warning signs:** `SignatureVerificationError` on every webhook despite correct secret

### Pitfall 3: Duplicate Webhook Processing
**What goes wrong:** Same event processed twice causing double email, double status update, or data corruption
**Why it happens:** Stripe retries webhooks for up to 3 days if response is not 2xx. Network timeouts can cause retries even if first attempt processed successfully. [CITED: docs.stripe.com/webhooks]
**How to avoid:** Store `event.id` in `stripe_events` table with unique constraint BEFORE processing. Check existence at start of handler. Return 200 immediately for already-processed events.
**Warning signs:** Duplicate subscription status changes, duplicate notification emails

### Pitfall 4: Not Handling subscription.updated Status Transitions
**What goes wrong:** Client subscription goes to `past_due` or `unpaid` but app still shows "active"
**Why it happens:** Only listening to `invoice.payment_failed` but not `customer.subscription.updated` which carries the actual status transition
**How to avoid:** Handle ALL five webhook events per D-11. On `customer.subscription.updated`, update local subscription status field. Grace period logic checks both status AND `grace_expires_at` timestamp. [CITED: docs.stripe.com/billing/subscriptions/webhooks]
**Warning signs:** Subscription shows active in app but Stripe Dashboard shows past_due

### Pitfall 5: Admin Accidentally Exposing Security Data
**What goes wrong:** Admin client overview endpoint joins security tables, violating LGPD Art. 46 commitment
**Why it happens:** Developer adds alert count or security score to admin client list for "useful" context
**How to avoid:** Admin client endpoints ONLY query: `clients.name`, `clients.email`, `clients.created_at`, `clients.setup_status`, and subscription status from `subscriptions` table. NEVER join alerts, monitor_results, cve_findings, security_scores, or any security table. This is a locked architectural decision. [LOCKED: D-02, Phase 9 D-04]
**Warning signs:** Admin response contains `security_score`, `alert_count`, or any monitoring data

### Pitfall 6: Celery Inspect Blocking the Event Loop
**What goes wrong:** `celery_app.control.inspect()` is synchronous and blocks FastAPI's async event loop
**Why it happens:** Celery inspect API uses synchronous Redis/AMQP calls
**How to avoid:** Run Celery inspect calls in `asyncio.to_thread()` or a thread pool executor. Cache results briefly (30-60 seconds) since admin refreshes manually anyway. [ASSUMED]
**Warning signs:** Admin system health endpoint takes 5+ seconds, blocks other requests

### Pitfall 7: Missing Stripe Environment Variables in Production Check
**What goes wrong:** App starts in production without Stripe keys configured, billing endpoints fail silently
**Why it happens:** Stripe keys are only needed from Phase 12, but `_validate_production_config()` in config.py doesn't check for them
**How to avoid:** Add `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET` to production validation. Make them optional in dev (test mode) but required when `BACKEND_URL` is not localhost. [VERIFIED: config.py pattern]
**Warning signs:** 500 errors on billing endpoints in production

## Code Examples

### Database Schema: Plan Model
```python
# Source: Architecture decision D-05 + established model patterns from models/base.py
from sqlalchemy import String, Integer, Boolean, JSON, func
from sqlalchemy.orm import Mapped, mapped_column
from .base import Base, TimestampMixin

class Plan(TimestampMixin, Base):
    __tablename__ = "plans"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    stripe_price_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    setup_fee_cents: Mapped[int] = mapped_column(Integer, default=0)  # R$4500 = 450000
    monthly_price_cents: Mapped[int] = mapped_column(Integer, default=0)  # R$600 = 60000
    max_domains: Mapped[int] = mapped_column(Integer, default=5)
    max_endpoints: Mapped[int] = mapped_column(Integer, default=10)
    monitor_interval_minutes: Mapped[int] = mapped_column(Integer, default=3)
    features: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # Future extensibility
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    display_order: Mapped[int] = mapped_column(Integer, default=0)
```

### Database Schema: Subscription Model
```python
# Source: Stripe subscription lifecycle + D-11/D-12 decisions
from sqlalchemy import String, Integer, DateTime, ForeignKey, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .base import Base, TimestampMixin

class Subscription(TimestampMixin, Base):
    __tablename__ = "subscriptions"

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(
        ForeignKey("clients.id", ondelete="CASCADE"), unique=True, index=True
    )
    plan_id: Mapped[int] = mapped_column(
        ForeignKey("plans.id"), index=True
    )
    stripe_customer_id: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    stripe_subscription_id: Mapped[str | None] = mapped_column(
        String(255), unique=True, nullable=True, index=True
    )
    status: Mapped[str] = mapped_column(
        String(20), default="pending",
        server_default="pending"
    )  # pending | active | past_due | unpaid | canceled | trialing
    current_period_end: Mapped[datetime.datetime | None] = mapped_column(
        DateTime, nullable=True
    )
    grace_expires_at: Mapped[datetime.datetime | None] = mapped_column(
        DateTime, nullable=True
    )  # D-12: current_period_end + 7 days on payment failure
    canceled_at: Mapped[datetime.datetime | None] = mapped_column(
        DateTime, nullable=True
    )

    client: Mapped["Client"] = relationship()
    plan: Mapped["Plan"] = relationship()
```

### Database Schema: StripeEvent (Idempotency)
```python
# Source: Stripe webhook idempotency best practices
from sqlalchemy import String, func
from sqlalchemy.orm import Mapped, mapped_column
from .base import Base

class StripeEvent(Base):
    __tablename__ = "stripe_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    event_id: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    event_type: Mapped[str] = mapped_column(String(100))
    processed_at: Mapped[datetime.datetime] = mapped_column(server_default=func.now())
```

### Webhook Event Dispatch Map
```python
# Source: D-11 locked decisions + Stripe subscription webhook docs
EVENT_HANDLERS = {
    "customer.subscription.created": handle_subscription_created,
    "customer.subscription.updated": handle_subscription_updated,
    "customer.subscription.deleted": handle_subscription_deleted,
    "invoice.paid": handle_invoice_paid,
    "invoice.payment_failed": handle_payment_failed,
}

async def handle_subscription_updated(event, session):
    """Update local subscription status from Stripe."""
    stripe_sub = event["data"]["object"]
    sub = await get_subscription_by_stripe_id(stripe_sub["id"], session)
    if not sub:
        return
    sub.status = stripe_sub["status"]
    sub.current_period_end = datetime.fromtimestamp(stripe_sub["current_period_end"])
    if stripe_sub["status"] == "past_due":
        # D-12: 7-day grace period
        sub.grace_expires_at = sub.current_period_end + timedelta(days=7)
    await session.flush()

async def handle_payment_failed(event, session):
    """Handle failed payment — update status, grace period begins."""
    invoice = event["data"]["object"]
    stripe_sub_id = invoice.get("subscription")
    if not stripe_sub_id:
        return
    sub = await get_subscription_by_stripe_id(stripe_sub_id, session)
    if not sub:
        return
    # Grace period: 7 days from now
    sub.grace_expires_at = datetime.utcnow() + timedelta(days=7)
    await session.flush()
```

### Frontend: Billing Section in Client Settings
```tsx
// Source: Existing SettingsPage.tsx pattern + D-13
function BillingSection() {
  const { data: billing, isLoading } = useQuery({
    queryKey: ["client-billing"],
    queryFn: () => clientApiClient<BillingInfo>("/api/client/billing/info"),
    staleTime: 10 * 60 * 1000,
  })

  async function openPortal() {
    const res = await clientApiClient<{ portal_url: string }>(
      "/api/client/billing/portal-session",
      { method: "POST" }
    )
    window.location.href = res.portal_url
  }

  return (
    <Card className="bg-[#0D1117] border-white/5">
      <CardHeader>
        <CardTitle className="flex items-center gap-2 text-white">
          <CreditCard className="size-5 text-[#00C853]" />
          Meu Plano
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="flex justify-between">
          <span className="text-gray-400">Plano</span>
          <span className="text-white font-medium">{billing?.plan_name}</span>
        </div>
        <div className="flex justify-between">
          <span className="text-gray-400">Proxima cobranca</span>
          <span className="text-white">{billing?.next_billing_date}</span>
        </div>
        <Button onClick={openPortal} variant="outline" className="w-full">
          Gerenciar Pagamento
        </Button>
      </CardContent>
    </Card>
  )
}
```

### Celery System Health Check
```python
# Source: Celery monitoring docs + asyncio adaptation
import asyncio
from celery import Celery

async def get_system_health(celery_app: Celery) -> dict:
    """Get Celery worker status without blocking event loop."""
    def _inspect():
        inspector = celery_app.control.inspect(timeout=5)
        active = inspector.active() or {}
        stats = inspector.stats() or {}
        registered = inspector.registered() or {}
        return {
            "workers": list(stats.keys()),
            "worker_count": len(stats),
            "active_tasks": sum(len(v) for v in active.values()),
            "registered_tasks": list(set(
                task for tasks in registered.values() for task in tasks
            )),
        }

    celery_status = await asyncio.to_thread(_inspect)

    # Redis health check
    import redis
    try:
        r = redis.from_url(settings.REDIS_URL)
        redis_ok = r.ping()
    except Exception:
        redis_ok = False

    return {
        "celery": celery_status,
        "redis": {"connected": redis_ok},
        "beat_schedule": list(celery_app.conf.beat_schedule.keys()),
    }
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| stripe-python < 5.0 (dict-based) | stripe-python >= 5.0 (typed objects) | Nov 2023 | Type hints, better IDE support, `StripeObject` attributes [VERIFIED: PyPI changelog] |
| Stripe API 2020-08-27 | Stripe API 2026-03-25.dahlia | March 2026 | Breaking changes in v15.0.0; use SDK defaults, not pinned old API version [VERIFIED: PyPI] |
| Custom PCI-compliant forms | Stripe Checkout hosted page | Stable since 2019 | Zero PCI scope, handles 3DS automatically [CITED: docs.stripe.com/payments/checkout] |
| Build invoice/payment UI | Stripe Customer Portal | GA since 2020 | Self-service subscription management without building UI [CITED: docs.stripe.com/customer-management] |
| PIX one-time only | PIX Automatico for recurring | Central Bank 2025 | Enables recurring PIX but Stripe access is invite-only for Brazil [VERIFIED: docs.stripe.com/payments/pix] |
| Smart Retries (old dunning) | AI-optimized Smart Retries | 2024+ | Recommended 8 retries within 2 weeks [CITED: docs.stripe.com/billing/revenue-recovery/smart-retries] |

**Deprecated/outdated:**
- stripe-python < 15.0.0: Old API versions; v15 pins 2026-03-25 API
- `stripe.api_version = "2020-08-27"`: Do not pin old API versions; let SDK default handle it
- Custom webhook HMAC verification: Always use `stripe.Webhook.construct_event()`

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Celery inspect API is synchronous and needs `asyncio.to_thread()` wrapping in FastAPI | Pitfall 6, Code Examples | If async, simpler code; if sync but not wrapped, blocks event loop |
| A2 | stripe 15.0.1 works with Python version in this project without compatibility issues | Standard Stack | Would need to pin older stripe version |
| A3 | Stripe Customer Portal can be configured to allow only payment method updates and invoice viewing (not plan changes) since self-service plan changes are out of scope | Architecture Patterns | If portal allows plan switching by default, admin loses control |
| A4 | Stripe test mode supports the full Checkout + webhook flow including PIX test payment method | Architecture Patterns | Would need to mock PIX in dev and only test card payments |
| A5 | 30-60 second caching of Celery inspect results is acceptable for admin panel refresh | Code Examples | If admin needs real-time Celery data, caching adds staleness |

## Open Questions

1. **PIX Automatico Access Timeline**
   - What we know: PIX in Stripe Checkout subscription mode requires Pix Automatico, which is invite-only for Brazilian accounts
   - What's unclear: When Henrique's Stripe Brazil account will be approved for Pix Automatico
   - Recommendation: Build with card as primary. Add `STRIPE_PIX_ENABLED` config flag. When access is granted, enable it. Alternatively, use `send_invoice` collection method as a PIX fallback where each invoice generates a PIX payment link.

2. **Stripe Price ID Management**
   - What we know: Checkout sessions reference a Stripe Price ID which must be created in Stripe Dashboard (or via API)
   - What's unclear: Whether to create Price via API during Plan CRUD or pre-create in Dashboard
   - Recommendation: For the initial single plan, pre-create Price in Stripe Dashboard. Store `stripe_price_id` in Plan table. When admin creates new plans, use `stripe.Price.create()` in the backend to sync.

3. **Setup Fee Handling**
   - What we know: R$4.500 setup fee + R$600/month recurring
   - What's unclear: Whether setup fee should be a separate one-time charge or included as a Checkout line item
   - Recommendation: Add setup fee as a one-time Price in the Checkout session alongside the recurring subscription Price. Stripe Checkout supports mixing one-time and recurring line items in subscription mode.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| stripe (Python) | Billing integration | Needs install | 15.0.1 (PyPI) | -- (required) |
| Redis | Celery health check | Yes (via Docker) | -- | -- |
| Celery | System health endpoint | Yes (existing) | 5.5.3+ | -- |
| Stripe CLI (stripe listen) | Local webhook testing | Needs install | -- | Use ngrok or Stripe Dashboard webhook forwarding |

**Missing dependencies with no fallback:**
- `stripe` Python package must be added to requirements.txt

**Missing dependencies with fallback:**
- Stripe CLI for local webhook testing: can use Stripe Dashboard webhook forwarding to ngrok URL, or test webhook handler with manually crafted payloads during development

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 8.3.5 + pytest-asyncio 0.26.0 |
| Config file | `backend/tests/conftest.py` (in-memory SQLite + httpx AsyncClient) |
| Quick run command | `cd backend && python -m pytest tests/test_<module>.py -x -q` |
| Full suite command | `cd backend && python -m pytest tests/ -x -q --timeout=30` |

### Phase Requirements -> Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| ADMIN-01 | Admin metrics returns total clients, MRR, plan distribution | unit | `pytest tests/test_admin_metrics.py -x` | -- Wave 0 |
| ADMIN-02 | Plan CRUD operations (create, update, deactivate) | unit | `pytest tests/test_admin_plans.py -x` | -- Wave 0 |
| ADMIN-03 | Client overview excludes security data | unit | `pytest tests/test_admin_clients.py -x` | -- Wave 0 |
| ADMIN-04 | System health returns Celery/Redis status | unit | `pytest tests/test_admin_system.py -x` | -- Wave 0 |
| BILL-01 | Plan model supports feature limits | unit | `pytest tests/test_plan_model.py -x` | -- Wave 0 |
| BILL-02 | Feature gate blocks access when subscription inactive | unit | `pytest tests/test_feature_gate.py -x` | -- Wave 0 |
| BILL-03 | Client billing info returns plan name and next billing date | unit | `pytest tests/test_client_billing.py -x` | -- Wave 0 |
| BILL-04 | Stripe checkout session creation and portal session creation | unit (mocked) | `pytest tests/test_stripe_integration.py -x` | -- Wave 0 |
| BILL-05 | Webhook handler processes subscription events idempotently | unit | `pytest tests/test_stripe_webhooks.py -x` | -- Wave 0 |

### Sampling Rate
- **Per task commit:** `cd backend && python -m pytest tests/test_<changed_module>.py -x -q`
- **Per wave merge:** `cd backend && python -m pytest tests/ -x -q --timeout=30`
- **Phase gate:** Full suite green before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `tests/test_admin_metrics.py` -- covers ADMIN-01
- [ ] `tests/test_admin_plans.py` -- covers ADMIN-02
- [ ] `tests/test_admin_clients.py` -- covers ADMIN-03 (verify no security data in response)
- [ ] `tests/test_admin_system.py` -- covers ADMIN-04
- [ ] `tests/test_client_billing.py` -- covers BILL-03
- [ ] `tests/test_stripe_integration.py` -- covers BILL-04 (mock stripe SDK)
- [ ] `tests/test_stripe_webhooks.py` -- covers BILL-05 (mock webhook payload + signature)
- [ ] `tests/test_feature_gate.py` -- covers BILL-02 (subscription status checks)
- [ ] `stripe` package added to `requirements.txt`

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | Yes | Existing dual auth: operator cookie + client Supabase JWT. Webhook endpoint uses Stripe signature (no user auth). |
| V3 Session Management | No | No new session types introduced |
| V4 Access Control | Yes | Admin endpoints: `get_current_user` (operator only). Client billing: `get_current_client_user` + `get_db_tenant` (tenant scoped). Admin NEVER accesses security data. |
| V5 Input Validation | Yes | Pydantic schemas for Plan CRUD, webhook payload validated by `construct_event` |
| V6 Cryptography | No | Stripe handles payment encryption. No custom crypto needed. |

### Known Threat Patterns for Stripe + FastAPI

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Webhook spoofing | Spoofing | `stripe.Webhook.construct_event()` signature verification [CITED: Stripe docs] |
| Webhook replay | Replay/Tampering | Timestamp validation (built into construct_event, default 5min tolerance) + idempotency table |
| IDOR on billing endpoints | Elevation | Client billing endpoints use `get_current_client_user` which scopes to authenticated client's tenant_id |
| Admin accessing security data | Information Disclosure | Admin endpoints explicitly query only non-security tables; test coverage verifies no security data leaks (ADMIN-03 test) |
| Stripe key exposure | Information Disclosure | Keys in env vars only, never in responses. `STRIPE_PUBLISHABLE_KEY` is safe for frontend; `STRIPE_SECRET_KEY` backend-only. Production validation in config.py |
| Privilege escalation (client -> admin) | Elevation | Different auth mechanisms (JWT vs cookie); Cloudflare Access protects /admin/* at network level |

## Sources

### Primary (HIGH confidence)
- [Stripe Pix Payments docs](https://docs.stripe.com/payments/pix) -- PIX integration types, limitations, Pix Automatico requirement for subscriptions
- [Stripe Checkout Subscriptions](https://docs.stripe.com/payments/checkout/build-subscriptions) -- Checkout session creation for subscription mode
- [Stripe Customer Portal Integration](https://docs.stripe.com/customer-management/integrate-customer-portal) -- Portal session creation, configuration options
- [Stripe Webhook Subscription Events](https://docs.stripe.com/billing/subscriptions/webhooks) -- Complete event list, status transitions, grace period behavior
- [stripe-python SDK](https://github.com/stripe/stripe-python) -- Official examples for webhook signature verification
- [stripe-samples/checkout-single-subscription](https://github.com/stripe-samples/checkout-single-subscription) -- Reference implementation for Checkout + Portal + Webhooks
- [PyPI stripe 15.0.1](https://pypi.org/project/stripe/) -- Current version verified via pip index
- Existing codebase: `admin_invitations.py`, `deps.py`, `config.py`, `celery_app.py`, `client.py`, `main.py`, `App.tsx`, `SettingsPage.tsx` -- Established patterns

### Secondary (MEDIUM confidence)
- [Stripe Smart Retries](https://docs.stripe.com/billing/revenue-recovery/smart-retries) -- Retry configuration recommendations
- [Stripe Payment Method Support](https://docs.stripe.com/payments/payment-methods/payment-method-support) -- PIX availability matrix
- [Celery Monitoring and Management Guide](https://docs.celeryq.dev/en/main/userguide/monitoring.html) -- inspect API for worker/task status

### Tertiary (LOW confidence)
- [FastAPI Stripe Webhook Template (blog.frank-mich.com)](https://blog.frank-mich.com/fastapi-stripe-webhook-template/) -- FastAPI-specific patterns, community blog
- [Webhook Idempotency (hookdeck.com)](https://hookdeck.com/webhooks/guides/implement-webhook-idempotency) -- Idempotency patterns, general guidance

## Metadata

**Confidence breakdown:**
- Standard Stack: HIGH -- stripe 15.0.1 verified via PyPI, all other libs already in project
- Architecture: HIGH -- patterns derived from existing codebase + Stripe official samples
- Pitfalls: HIGH -- PIX limitation verified via official docs, webhook patterns well-documented
- Admin Panel: HIGH -- follows existing endpoint patterns (admin_invitations.py, dashboard.py)
- PIX Specifics: MEDIUM -- Pix Automatico invite-only status may change; timing uncertain

**Research date:** 2026-04-09
**Valid until:** 2026-05-09 (30 days -- Stripe API stable, PIX Automatico status may change sooner)
