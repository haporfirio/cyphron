"""Admin client overview endpoint (ADMIN-03, D-02).

Returns client list with business/billing info only. NEVER includes security data.

SECURITY / LGPD Art. 46: This endpoint explicitly selects ONLY business-relevant
fields from the clients table (id, name, email, created_at, setup_status) joined
with subscription status and plan name. It NEVER joins or returns any client
security data (scores, alerts, monitors, CVEs, logs). This separation is a core
LGPD compliance measure -- the admin panel manages the business, not the security
posture of individual clients.
"""

import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.api.deps import get_current_user
from app.limiter import limiter
from app.models.user import User
from app.models.client import Client
from app.models.subscription import Subscription
from app.models.plan import Plan

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/admin/clients", tags=["admin-clients"])


@router.get("/")
@limiter.limit("30/minute")
async def get_admin_clients(
    request: Request,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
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
        client_list.append({
            "id": client.id,
            "name": client.name,
            "email": client.email,
            "plan_name": sub.plan.name if sub and sub.plan else None,
            "subscription_status": sub.status if sub else None,
            "created_at": client.created_at.isoformat() if client.created_at else None,
            "setup_status": client.setup_status,
        })

    return {"clients": client_list}


@router.post("/{client_id}/send-checkout-link")
@limiter.limit("5/minute")
async def send_checkout_link(
    client_id: int,
    request: Request,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Send Stripe Checkout link to a client (D-08).

    Placeholder: billing_service.send_checkout_link will be implemented in Plan 03.
    """
    # Verify client exists
    result = await session.execute(
        select(Client).where(Client.id == client_id)
    )
    client = result.scalar_one_or_none()
    if client is None:
        raise HTTPException(status_code=404, detail="Cliente nao encontrado")

    # Placeholder -- Plan 03 will implement billing_service.send_checkout_link
    raise HTTPException(
        status_code=501,
        detail="Billing service not yet available",
    )
