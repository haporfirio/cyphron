"""Client billing endpoints (BILL-03, D-13).

Client-facing endpoints for portal session and billing info.
All endpoints require Supabase JWT auth (get_current_client_user).

SECURITY (T-12-12): get_current_client_user + get_db_tenant ensure client
can only access their own billing info via RLS.
"""

import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_client_user, get_db_tenant
from app.limiter import limiter
from app.models.client_user import ClientUser
from app.schemas.billing import BillingInfoResponse
from app.services.billing_service import BillingService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/client/billing", tags=["client-billing"])


@router.post("/portal-session")
@limiter.limit("10/minute")
async def create_portal_session(
    request: Request,
    client_user: ClientUser = Depends(get_current_client_user),
    session: AsyncSession = Depends(get_db_tenant),
):
    """Create Stripe Customer Portal session for client self-service.

    Per D-13/BILL-03: client can manage payment, view invoices, cancel.
    """
    billing = BillingService(session)
    try:
        portal_url = await billing.create_portal_session(client_user.client_id)
        return {"portal_url": portal_url}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/info")
@limiter.limit("10/minute")
async def get_billing_info(
    request: Request,
    client_user: ClientUser = Depends(get_current_client_user),
    session: AsyncSession = Depends(get_db_tenant),
):
    """Return billing info for authenticated client.

    Per D-13/BILL-03: plan name, status, next billing date.
    """
    billing = BillingService(session)
    info = await billing.get_billing_info(client_user.client_id)
    return info
