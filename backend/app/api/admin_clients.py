"""Admin client overview endpoint (ADMIN-03, D-02).

Returns client list with business/billing info only. NEVER includes security data.

SECURITY / LGPD Art. 46: This endpoint explicitly selects ONLY business-relevant
fields from the clients table (id, name, email, created_at, setup_status) joined
with subscription status and plan name. It NEVER joins or returns any client
security data (scores, alerts, monitors, CVEs, logs). This separation is a core
LGPD compliance measure -- the admin panel manages the business, not the security
posture of individual clients.
"""

import datetime
import logging
import secrets

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.api.deps import require_admin_aal2
from app.limiter import limiter
from app.models.client import Client
from app.models.plan import Plan
from app.models.subscription import Subscription

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/admin/clients", tags=["admin-clients"])


@router.get("/")
@limiter.limit("30/minute")
async def get_admin_clients(
    request: Request,
    session: AsyncSession = Depends(get_db),
    admin_payload: dict = Depends(require_admin_aal2),
):
    """Return client list with business info only.

    Per ADMIN-03 and D-02: name, email, plan, subscription status, setup_status.
    LGPD Art. 46: NEVER includes client security data (scores, alerts, monitors).
    Per D-03: Data loads on request, no polling.
    """
    # Query clients with optional subscription/plan join
    # SECURITY: Only select business fields -- NO security tables joined
    result = await session.execute(
        select(Client)
        .order_by(Client.name)
    )
    clients = list(result.scalars().all())

    # Get subscriptions separately to handle clients without subscriptions
    sub_result = await session.execute(
        select(Subscription)
        .options(selectinload(Subscription.plan))
    )
    subscriptions_by_client = {
        sub.client_id: sub
        for sub in sub_result.scalars().all()
    }

    client_list = []
    for client in clients:
        sub = subscriptions_by_client.get(client.id)
        # Discriminate manual Pix subs from Stripe-backed ones so the UI
        # can show "Renovar +30d" only for the manual flow.
        subscription_source = None
        if sub:
            cust_id = sub.stripe_customer_id or ""
            subscription_source = "manual" if cust_id.startswith("manual_pix_") else "stripe"
        client_list.append({
            "id": client.id,
            "name": client.name,
            "email": client.email,
            "plan_name": sub.plan.name if sub and sub.plan else None,
            "subscription_status": sub.status if sub else None,
            "subscription_source": subscription_source,
            "current_period_end": (
                sub.current_period_end.isoformat()
                if sub and sub.current_period_end else None
            ),
            "created_at": client.created_at.isoformat() if client.created_at else None,
            "setup_status": client.setup_status,
        })

    return {"clients": client_list}


@router.post("/{client_id}/activate-manual/")
@limiter.limit("5/minute")
async def activate_manual(
    client_id: int,
    request: Request,
    session: AsyncSession = Depends(get_db),
    admin_payload: dict = Depends(require_admin_aal2),
):
    """Activate a client without going through Stripe checkout.

    Use case: Pix manual payments (CNPJ under registration, can't use
    Stripe's Pix rails yet). Operator collects payment out-of-band and
    then calls this endpoint to mirror the side effects of
    checkout.session.completed:

      1. Upsert a Subscription row with status='active' so the client
         dashboard's billing gate (ClientProtectedRoute) lets the user
         through.
      2. Dispatch invitation_service.create_invitation, which creates
         the Supabase Auth user, the client_users bridge row, and sends
         the activation email. Idempotent across retries.

    stripe_customer_id is set to a synthetic "manual_pix_{client_id}"
    value so the column's UNIQUE + NOT NULL constraints hold without
    reserving a real Stripe customer. If the operator later migrates
    this client to Stripe, BillingService.ensure_stripe_customer must
    detect the synthetic prefix and create a real Stripe customer.
    """
    from app.services import invitation_service

    client = await session.get(Client, client_id)
    if client is None:
        raise HTTPException(status_code=404, detail="Cliente não encontrado")

    # Pick the default active plan (lowest display_order, active).
    plan_result = await session.execute(
        select(Plan)
        .where(Plan.is_active.is_(True))
        .order_by(Plan.display_order, Plan.id)
        .limit(1)
    )
    plan = plan_result.scalar_one_or_none()
    if plan is None:
        raise HTTPException(
            status_code=500,
            detail="Nenhum plano ativo configurado — crie um plano em /admin/planos antes de ativar manualmente.",
        )

    # Upsert subscription
    sub_result = await session.execute(
        select(Subscription).where(Subscription.client_id == client_id)
    )
    subscription = sub_result.scalar_one_or_none()
    now = datetime.datetime.utcnow()
    period_end = now + datetime.timedelta(days=30)

    synthetic_customer = f"manual_pix_{client_id}_{secrets.token_hex(4)}"
    if subscription is None:
        subscription = Subscription(
            client_id=client_id,
            plan_id=plan.id,
            stripe_customer_id=synthetic_customer,
            stripe_subscription_id=None,
            status="active",
            current_period_end=period_end,
        )
        session.add(subscription)
    else:
        # Force Pix-manual state: overwrite any prior Stripe identifiers so
        # the row is correctly classified as "manual" after the call. If the
        # client previously had a real Stripe subscription, the operator is
        # expected to cancel it in the Stripe Dashboard — we log a warning
        # so nothing silently keeps billing the customer twice.
        prior_cust = subscription.stripe_customer_id or ""
        prior_sub = subscription.stripe_subscription_id
        if prior_sub and not prior_cust.startswith("manual_pix_"):
            logger.warning(
                "Manual activation on client %d overwrote active Stripe "
                "subscription %s (customer %s). Operator must cancel it in "
                "the Stripe Dashboard to avoid double billing.",
                client_id, prior_sub, prior_cust,
            )
        subscription.stripe_customer_id = synthetic_customer
        subscription.stripe_subscription_id = None
        subscription.status = "active"
        subscription.plan_id = plan.id
        subscription.current_period_end = period_end
        subscription.canceled_at = None
        subscription.grace_expires_at = None

    await session.flush()

    # Create invitation (idempotent on Supabase user + client_users + email).
    # Treat "convite pendente" as success so re-activation does not double-provision.
    invitation_created = False
    email_sent = False
    try:
        _, _, email_sent = await invitation_service.create_invitation(
            client.email, client_id, session
        )
        invitation_created = True
    except ValueError as e:
        if "convite pendente" in str(e).lower() or "pendente" in str(e).lower():
            logger.info(
                "Manual activation for client %d: invitation already pending, skipping.",
                client_id,
            )
        else:
            raise HTTPException(status_code=400, detail=str(e))

    await session.commit()

    logger.info(
        "Admin %s manually activated client %d (%s); invitation_created=%s email_sent=%s",
        admin_payload.get("email"),
        client_id,
        client.email,
        invitation_created,
        email_sent,
    )

    return {
        "status": "activated",
        "client_id": client_id,
        "email": client.email,
        "invitation_created": invitation_created,
        "email_sent": email_sent,
    }


@router.post("/{client_id}/renew-manual/")
@limiter.limit("10/minute")
async def renew_manual(
    client_id: int,
    request: Request,
    session: AsyncSession = Depends(get_db),
    admin_payload: dict = Depends(require_admin_aal2),
):
    """Renew a manually-activated subscription by 30 days.

    Separate from activate-manual to avoid firing a fresh invitation email
    (which would overwrite the existing Supabase password). Only updates
    the subscription row and notifies the client that their period was
    extended.

    New period_end = max(now, current_period_end) + 30d. This way a renewal
    done 3 days before expiry adds 30 days on top of the remaining window
    (27 → 57 days), while a renewal done after expiry restarts from today.
    """
    from app.utils.email import send_renewal_email

    client = await session.get(Client, client_id)
    if client is None:
        raise HTTPException(status_code=404, detail="Cliente não encontrado")

    sub_result = await session.execute(
        select(Subscription).where(Subscription.client_id == client_id)
    )
    subscription = sub_result.scalar_one_or_none()
    if subscription is None:
        raise HTTPException(
            status_code=400,
            detail="Cliente ainda não foi ativado. Use 'Ativar sem Stripe' primeiro.",
        )

    cust_id = subscription.stripe_customer_id or ""
    if not cust_id.startswith("manual_pix_"):
        raise HTTPException(
            status_code=400,
            detail="Este cliente está no Stripe — renovação é automática via cobrança recorrente.",
        )

    now = datetime.datetime.utcnow()
    anchor = (
        subscription.current_period_end
        if subscription.current_period_end and subscription.current_period_end > now
        else now
    )
    new_period_end = anchor + datetime.timedelta(days=30)

    subscription.status = "active"
    subscription.current_period_end = new_period_end
    subscription.canceled_at = None
    subscription.grace_expires_at = None

    await session.commit()

    period_end_br = new_period_end.strftime("%d/%m/%Y")
    email_sent = await send_renewal_email(client.email, client.name, period_end_br)

    logger.info(
        "Admin %s renewed client %d (%s) until %s; email_sent=%s",
        admin_payload.get("email"),
        client_id,
        client.email,
        new_period_end.isoformat(),
        email_sent,
    )

    return {
        "status": "renewed",
        "client_id": client_id,
        "email": client.email,
        "current_period_end": new_period_end.isoformat(),
        "email_sent": email_sent,
    }


@router.post("/{client_id}/send-checkout-link/")
@limiter.limit("5/minute")
async def send_checkout_link(
    client_id: int,
    request: Request,
    session: AsyncSession = Depends(get_db),
    admin_payload: dict = Depends(require_admin_aal2),
):
    """Send Stripe Checkout link to a client (D-08).

    Creates a Checkout session and sends the link via email.
    """
    from app.services.billing_service import BillingService

    billing = BillingService(session)
    try:
        result = await billing.send_checkout_link(client_id)
        # Pre-existing Phase 12 bug fixed in 14-04: get_db does not auto-commit,
        # so the Subscription row created by ensure_stripe_customer must be
        # committed explicitly here or it is rolled back on session close —
        # which leaves webhooks unable to find the local subscription.
        await session.commit()
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/{client_id}/")
@limiter.limit("10/minute")
async def delete_client(
    client_id: int,
    request: Request,
    session: AsyncSession = Depends(get_db),
    admin_payload: dict = Depends(require_admin_aal2),
):
    """Delete a client and all associated data.

    Cascades through subscriptions, monitor configs, results, alerts, etc.
    LGPD Art. 18: data subject has right to deletion.
    """
    client = await session.get(Client, client_id)
    if client is None:
        raise HTTPException(status_code=404, detail="Cliente não encontrado")

    client_name = client.name
    await session.delete(client)
    await session.commit()

    logger.info(
        f"Admin {admin_payload['email']} deleted client {client_id} ({client_name})"
    )
    return {"status": "deleted", "client_id": client_id}


@router.post("/{client_id}/generate-advisor/", status_code=202)
@limiter.limit("10/minute")
async def trigger_monthly_advisor(
    request: Request,
    client_id: int,
    session: AsyncSession = Depends(get_db),
    admin_payload: dict = Depends(require_admin_aal2),
):
    """Dispatch Monthly Advisor generation for one client (Phase 14 D-07).

    LGPD Art. 46: the admin dispatches the generation but does NOT read the
    generated content. The advisor text is written by the Celery worker
    directly to AiSummary and is only visible to the authenticated client
    on /dashboard/resumos-ai. This endpoint's response contains ONLY
    {"status": "dispatched", "client_id": N} — never any advisor fields.

    T-14-02-A mitigation: response schema is enforced by returning a dict
    literal with no content/summary/priorities keys.
    T-14-02-B mitigation: slowapi rate limit (10/minute) blocks spam.
    """
    # Validate client exists (404 if not)
    client = await session.get(Client, client_id)
    if client is None:
        raise HTTPException(status_code=404, detail="Cliente nao encontrado")

    # Dispatch Celery task (local import avoids circular between api <-> monitors)
    from app.monitors.ai_summary import generate_monthly_advisor_for_client

    generate_monthly_advisor_for_client.delay(client_id)

    logger.info(
        f"Admin {admin_payload['email']} dispatched monthly advisor for client {client_id} "
        f"(LGPD Art. 46: content not exposed to operator)"
    )
    return {"status": "dispatched", "client_id": client_id}
