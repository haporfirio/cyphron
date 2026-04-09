"""Feature gate dependency -- blocks access for inactive subscriptions (BILL-02).

Per D-12: 7-day grace period after payment failure. During grace, monitors
continue running and Stripe sends automatic reminders. After grace expires,
dashboard access is blocked with 402 status.

Per D-14: Feature gating is simple for now -- single plan = full access.
If no subscription exists, access is ALLOWED (client may not have been
billed yet, or billing is not mandatory at this stage). This will be
tightened when billing becomes mandatory.
"""

from datetime import datetime

from fastapi import Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_client_user, get_db_tenant
from app.models.client_user import ClientUser
from app.repositories.subscription_repo import SubscriptionRepository


async def require_active_subscription(
    client_user: ClientUser = Depends(get_current_client_user),
    session: AsyncSession = Depends(get_db_tenant),
) -> ClientUser:
    """Block access if subscription is inactive (past grace period).

    Per D-12: grace_expires_at gives 7 days after payment failure.
    Per D-14: No subscription = allowed (single plan, billing not yet mandatory).

    Returns ClientUser if access is granted, raises 402 if blocked.
    """
    sub_repo = SubscriptionRepository(session)
    subscription = await sub_repo.get_by_client_id(client_user.client_id)

    # D-14: For now, if no subscription exists, allow access (single plan, all features)
    # This will be tightened when billing is mandatory
    if not subscription:
        return client_user

    # Active, trialing, or pending subscriptions always have access
    if subscription.status in ("active", "trialing", "pending"):
        return client_user

    # Canceled or unpaid -- check grace period (D-12)
    if subscription.status in ("canceled", "unpaid"):
        if subscription.grace_expires_at and subscription.grace_expires_at > datetime.utcnow():
            return client_user  # Still in grace period
        raise HTTPException(
            status_code=402,
            detail="subscription_inactive",
        )

    # Past due -- check if grace period has expired (D-12)
    if subscription.status == "past_due":
        if subscription.grace_expires_at and subscription.grace_expires_at < datetime.utcnow():
            raise HTTPException(
                status_code=402,
                detail="subscription_inactive",
            )
        # past_due but within grace or no grace set yet -- allow
        return client_user

    # Unknown status -- allow access (fail open for now)
    return client_user
