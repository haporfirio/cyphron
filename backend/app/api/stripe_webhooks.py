"""Stripe webhook handler with signature verification and idempotent processing.

Per D-11: handles customer.subscription.created, customer.subscription.updated,
customer.subscription.deleted, invoice.paid, invoice.payment_failed.
Per Pitfall 2: uses raw request body for signature verification.
Per Pitfall 3: stores event_id in stripe_events for idempotency.

SECURITY (T-12-08): stripe.Webhook.construct_event() verifies HMAC signature
with STRIPE_WEBHOOK_SECRET; rejects invalid signatures with 400.
SECURITY (T-12-09): Every processed event stored in stripe_events table.
SECURITY (T-12-10): Raw request body used for verification -- NOT parsed first.
SECURITY (T-12-11): Idempotency via stripe_events unique constraint.

NOTE: This endpoint does NOT require authentication -- Stripe sends webhooks
directly. Signature verification IS the auth mechanism.
"""

import logging
from datetime import datetime, timedelta

import stripe
from fastapi import APIRouter, Request, HTTPException
from sqlalchemy import select
from stripe import SignatureVerificationError

from app.config import settings
from app.database import get_db
from app.models.stripe_event import StripeEvent
from app.models.subscription import Subscription
from app.repositories.subscription_repo import SubscriptionRepository

logger = logging.getLogger(__name__)

router = APIRouter(tags=["stripe-webhooks"])


@router.post("/api/webhooks/stripe")
async def stripe_webhook(request: Request):
    """Handle Stripe webhook events with signature verification and idempotency.

    Per D-11: processes 5 subscription lifecycle events.
    Per Pitfall 2: MUST use raw bytes, NOT parsed JSON.
    Per Pitfall 3: stores event_id for idempotency.
    """
    # Per Pitfall 2: MUST use raw bytes, NOT parsed JSON
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")

    if not sig_header:
        raise HTTPException(status_code=400, detail="Missing stripe-signature header")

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

    # Process in DB session
    async for session in get_db():
        # Idempotency check (Per Pitfall 3)
        existing = await session.execute(
            select(StripeEvent).where(StripeEvent.event_id == event["id"])
        )
        if existing.scalar_one_or_none():
            logger.info("Duplicate event %s, skipping", event["id"])
            return {"status": "already_processed"}

        # Record event BEFORE processing (T-12-09: repudiation mitigation)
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


# Event type -> handler mapping (D-11)
EVENT_HANDLERS = {
    "customer.subscription.created": "_handle_subscription_created",
    "customer.subscription.updated": "_handle_subscription_updated",
    "customer.subscription.deleted": "_handle_subscription_deleted",
    "invoice.paid": "_handle_invoice_paid",
    "invoice.payment_failed": "_handle_payment_failed",
}


def _as_plain_dict(obj) -> dict:
    """Normalize a StripeObject or dict to a plain dict for .get() access.

    Stripe SDK v15+ StripeObject intercepts .get as a key lookup (not a
    method), so calling .get() on a live webhook payload raises AttributeError.
    This helper returns a plain dict for both real StripeObject (via to_dict)
    and test dict mocks (no-op).
    """
    if hasattr(obj, "to_dict"):
        return obj.to_dict()
    return obj


async def _handle_event(event: dict, session) -> None:
    """Dispatch event to appropriate handler."""
    event_type = event["type"]
    handler_name = EVENT_HANDLERS.get(event_type)

    if not handler_name:
        logger.info("Unhandled event type: %s", event_type)
        return

    handler = globals()[handler_name]
    await handler(event, session)
    logger.info("Processed event %s (type=%s)", event["id"], event_type)


async def _handle_subscription_created(event: dict, session) -> None:
    """Handle customer.subscription.created -- link Stripe subscription to local record.

    Finds subscription by stripe_customer_id and updates stripe_subscription_id,
    status, and current_period_end.
    """
    # Stripe SDK v15+ returns StripeObject whose .get() is intercepted as a key
    # lookup (not a method). Normalize to plain dict so .get() works and tests
    # using dict mocks stay compatible.
    stripe_sub = _as_plain_dict(event["data"]["object"])
    customer_id = stripe_sub["customer"]
    sub_id = stripe_sub["id"]
    status = stripe_sub["status"]

    sub_repo = SubscriptionRepository(session)
    subscription = await sub_repo.get_by_stripe_customer_id(customer_id)

    if not subscription:
        logger.warning(
            "subscription.created: no local subscription for customer %s",
            customer_id,
        )
        return

    # Parse current_period_end from Unix timestamp
    period_end = None
    if stripe_sub.get("current_period_end"):
        period_end = datetime.utcfromtimestamp(stripe_sub["current_period_end"])

    await sub_repo.update_status(
        subscription,
        status=status,
        stripe_subscription_id=sub_id,
        current_period_end=period_end,
    )
    logger.info(
        "subscription.created: client_id=%d, stripe_sub=%s, status=%s",
        subscription.client_id, sub_id, status,
    )


async def _handle_subscription_updated(event: dict, session) -> None:
    """Handle customer.subscription.updated -- sync status and grace period.

    Per D-12: if status becomes past_due, set grace_expires_at = now + 7 days.
    """
    # Normalize StripeObject -> dict so .get() works (SDK v15+ quirk).
    stripe_sub = _as_plain_dict(event["data"]["object"])
    sub_id = stripe_sub["id"]
    status = stripe_sub["status"]

    sub_repo = SubscriptionRepository(session)
    subscription = await sub_repo.get_by_stripe_subscription_id(sub_id)

    if not subscription:
        logger.warning(
            "subscription.updated: no local subscription for stripe_sub %s",
            sub_id,
        )
        return

    # Parse current_period_end
    period_end = None
    if stripe_sub.get("current_period_end"):
        period_end = datetime.utcfromtimestamp(stripe_sub["current_period_end"])

    update_kwargs = {
        "current_period_end": period_end,
    }

    # Per D-12: 7-day grace period on payment failure
    if status == "past_due":
        update_kwargs["grace_expires_at"] = datetime.utcnow() + timedelta(days=7)
        logger.info(
            "subscription.updated: setting 7-day grace period for client_id=%d",
            subscription.client_id,
        )

    await sub_repo.update_status(subscription, status=status, **update_kwargs)
    logger.info(
        "subscription.updated: client_id=%d, status=%s",
        subscription.client_id, status,
    )


async def _handle_subscription_deleted(event: dict, session) -> None:
    """Handle customer.subscription.deleted -- mark subscription as canceled."""
    # Normalize StripeObject -> dict (SDK v15+ quirk).
    stripe_sub = _as_plain_dict(event["data"]["object"])
    sub_id = stripe_sub["id"]

    sub_repo = SubscriptionRepository(session)
    subscription = await sub_repo.get_by_stripe_subscription_id(sub_id)

    if not subscription:
        logger.warning(
            "subscription.deleted: no local subscription for stripe_sub %s",
            sub_id,
        )
        return

    await sub_repo.update_status(
        subscription,
        status="canceled",
        canceled_at=datetime.utcnow(),
    )
    logger.info(
        "subscription.deleted: client_id=%d canceled",
        subscription.client_id,
    )


async def _handle_invoice_paid(event: dict, session) -> None:
    """Handle invoice.paid -- activate subscription if was pending/past_due.

    Clears grace_expires_at since payment succeeded.
    """
    # Normalize StripeObject -> dict so .get() works (SDK v15+ quirk).
    invoice = _as_plain_dict(event["data"]["object"])
    stripe_sub_id = invoice.get("subscription")

    if not stripe_sub_id:
        logger.info("invoice.paid: no subscription on invoice, skipping")
        return

    sub_repo = SubscriptionRepository(session)
    subscription = await sub_repo.get_by_stripe_subscription_id(stripe_sub_id)

    if not subscription:
        logger.warning(
            "invoice.paid: no local subscription for stripe_sub %s",
            stripe_sub_id,
        )
        return

    # If subscription was pending or past_due, activate it
    if subscription.status in ("pending", "past_due"):
        await sub_repo.update_status(
            subscription,
            status="active",
            grace_expires_at=None,
        )
        logger.info(
            "invoice.paid: client_id=%d activated (was %s)",
            subscription.client_id, subscription.status,
        )
    else:
        # Clear grace period even if already active (renewal)
        if subscription.grace_expires_at:
            subscription.grace_expires_at = None
            await session.flush()
        logger.info(
            "invoice.paid: client_id=%d payment confirmed (status=%s)",
            subscription.client_id, subscription.status,
        )


async def _handle_payment_failed(event: dict, session) -> None:
    """Handle invoice.payment_failed -- set 7-day grace period.

    Per D-12: grace_expires_at = now + 7 days. During grace, monitors
    continue running and Stripe sends automatic reminders.
    """
    # Normalize StripeObject -> dict so .get() works (SDK v15+ quirk).
    invoice = _as_plain_dict(event["data"]["object"])
    stripe_sub_id = invoice.get("subscription")

    if not stripe_sub_id:
        logger.info("invoice.payment_failed: no subscription on invoice, skipping")
        return

    sub_repo = SubscriptionRepository(session)
    subscription = await sub_repo.get_by_stripe_subscription_id(stripe_sub_id)

    if not subscription:
        logger.warning(
            "invoice.payment_failed: no local subscription for stripe_sub %s",
            stripe_sub_id,
        )
        return

    grace_expires = datetime.utcnow() + timedelta(days=7)
    await sub_repo.update_status(
        subscription,
        status=subscription.status,  # Keep current status
        grace_expires_at=grace_expires,
    )
    logger.info(
        "invoice.payment_failed: client_id=%d, grace until %s",
        subscription.client_id, grace_expires.isoformat(),
    )
