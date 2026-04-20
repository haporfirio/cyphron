"""Billing service -- Stripe Checkout + Portal session creation, checkout link email.

Per D-08: operator sends checkout link to clients via email.
Per D-09: PIX support via STRIPE_PIX_ENABLED config flag.
Per D-10: development uses Stripe test keys.
Per D-13: portal session for self-service payment management.
"""

import asyncio
import logging

import stripe
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.client import Client
from app.models.plan import Plan
from app.repositories.plan_repo import PlanRepository
from app.repositories.subscription_repo import SubscriptionRepository

logger = logging.getLogger(__name__)

stripe.api_key = settings.STRIPE_SECRET_KEY


class BillingService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.sub_repo = SubscriptionRepository(session)
        self.plan_repo = PlanRepository(session)

    async def ensure_stripe_customer(self, client: Client) -> str:
        """Get or create Stripe customer for a client.

        Checks if subscription exists with stripe_customer_id for this client.
        If not, creates Stripe customer and subscription record with status='pending'.
        """
        existing_sub = await self.sub_repo.get_by_client_id(client.id)
        if existing_sub and existing_sub.stripe_customer_id:
            return existing_sub.stripe_customer_id

        # Create Stripe customer (sync SDK wrapped in thread to not block event loop)
        customer = await asyncio.to_thread(
            stripe.Customer.create,
            email=client.email,
            name=client.name,
            metadata={"client_id": str(client.id)},
        )
        stripe_customer_id = customer.id

        if existing_sub:
            # Update existing subscription with customer ID
            existing_sub.stripe_customer_id = stripe_customer_id
            await self.session.flush()
        else:
            # Get default plan for subscription record
            plans = await self.plan_repo.list_active()
            if not plans:
                raise ValueError("Nenhum plano ativo encontrado")
            default_plan = plans[0]

            await self.sub_repo.create({
                "client_id": client.id,
                "plan_id": default_plan.id,
                "stripe_customer_id": stripe_customer_id,
                "status": "pending",
            })

        logger.info(
            "Stripe customer created: %s for client %d (%s)",
            stripe_customer_id, client.id, client.name,
        )
        return stripe_customer_id

    async def create_checkout_session(self, client: Client, plan: Plan) -> str:
        """Create Stripe Checkout session for subscription.

        Pricing model (Plan 14-06 follow-up):
            - plan.stripe_setup_price_id (optional): one-time setup fee,
              charged immediately at checkout completion.
            - plan.stripe_price_id: recurring monthly price, held on a
              30-day trial so the first recurring invoice lands only on
              day 30. This lets the client pay setup-only on day 0 and
              then monthly from day 30 onward, matching the operator's
              R$4500 setup + R$600/mo model.

        If stripe_setup_price_id is NULL the session falls back to the
        previous single-line behaviour (recurring only, no trial) so
        plans without a setup fee keep working unchanged.

        Per D-09: PIX enabled via STRIPE_PIX_ENABLED config flag.
        Returns the Checkout session URL for redirect.
        """
        stripe_customer_id = await self.ensure_stripe_customer(client)

        # Build payment method types -- per D-09
        payment_method_types: list[str] = ["card"]
        if settings.STRIPE_PIX_ENABLED:
            payment_method_types.append("pix")

        line_items: list[dict] = []
        subscription_data: dict | None = None

        if plan.stripe_setup_price_id:
            # One-time setup charged first so it appears on the receipt
            # before the recurring line, and hold the subscription on a
            # trial so the recurring price doesn't double-charge at day 0.
            line_items.append({
                "price": plan.stripe_setup_price_id,
                "quantity": 1,
            })
            subscription_data = {"trial_period_days": 30}

        line_items.append({
            "price": plan.stripe_price_id,
            "quantity": 1,
        })

        kwargs: dict = {
            "customer": stripe_customer_id,
            "mode": "subscription",
            "line_items": line_items,
            "payment_method_types": payment_method_types,
            "success_url": f"{settings.FRONTEND_URL}/dashboard?checkout=success",
            "cancel_url": f"{settings.FRONTEND_URL}/dashboard?checkout=cancelled",
            "metadata": {
                "client_id": str(client.id),
                "plan_id": str(plan.id),
            },
        }
        if subscription_data is not None:
            kwargs["subscription_data"] = subscription_data

        checkout_session = await asyncio.to_thread(
            stripe.checkout.Session.create,
            **kwargs,
        )

        logger.info(
            "Checkout session created for client %d, plan %s (setup=%s, trial=%s)",
            client.id, plan.slug,
            bool(plan.stripe_setup_price_id),
            bool(subscription_data),
        )
        return checkout_session.url

    async def send_checkout_link(self, client_id: int) -> dict:
        """Create checkout session and send link to client via email.

        Per D-08: operator triggers this for each client.
        Loads default active plan (first by display_order).
        """
        # Load client
        result = await self.session.execute(
            select(Client).where(Client.id == client_id)
        )
        client = result.scalar_one_or_none()
        if not client:
            raise ValueError("Cliente nao encontrado")

        # Load default active plan
        plans = await self.plan_repo.list_active()
        if not plans:
            raise ValueError("Nenhum plano ativo encontrado")
        default_plan = plans[0]

        if not default_plan.stripe_price_id:
            raise ValueError(
                "Plano ativo sem stripe_price_id configurado. "
                "Configure o Price ID no Stripe Dashboard."
            )

        # Create checkout session
        checkout_url = await self.create_checkout_session(client, default_plan)

        # Send email with checkout URL
        email_sent = False
        try:
            from app.utils.email import send_checkout_email
            email_sent = await send_checkout_email(
                client.email, client.name, checkout_url
            )
        except Exception as e:
            logger.warning(
                "Failed to send checkout email to %s: %s", client.email, e
            )

        if not email_sent:
            logger.warning(
                "Checkout email not sent to %s. URL: %s",
                client.email, checkout_url,
            )

        return {
            "status": "sent" if email_sent else "url_only",
            "email": client.email,
            "checkout_url": checkout_url,
        }

    async def create_portal_session(self, client_id: int) -> str:
        """Create Stripe Customer Portal session.

        Per D-13: client can manage payment method, view invoices, cancel.
        """
        subscription = await self.sub_repo.get_by_client_id(client_id)
        if not subscription or not subscription.stripe_customer_id:
            raise ValueError("Nenhuma assinatura ativa encontrada")

        portal_session = await asyncio.to_thread(
            stripe.billing_portal.Session.create,
            customer=subscription.stripe_customer_id,
            return_url=f"{settings.FRONTEND_URL}/dashboard/configuracoes",
        )

        logger.info(
            "Portal session created for client %d", client_id,
        )
        return portal_session.url

    async def get_billing_info(self, client_id: int) -> dict:
        """Get billing information for a client.

        Per D-13/BILL-03: plan name, status, next billing date.
        """
        subscription = await self.sub_repo.get_by_client_id(client_id)

        if not subscription:
            return {
                "plan_name": "Sem plano",
                "plan_slug": "",
                "status": "none",
                "next_billing_date": None,
                "stripe_customer_id": "",
            }

        # Format next billing date as DD/MM/YYYY
        next_billing = None
        if subscription.current_period_end:
            next_billing = subscription.current_period_end.strftime("%d/%m/%Y")

        plan_name = "Sem plano"
        plan_slug = ""
        if subscription.plan:
            plan_name = subscription.plan.name
            plan_slug = subscription.plan.slug

        return {
            "plan_name": plan_name,
            "plan_slug": plan_slug,
            "status": subscription.status,
            "next_billing_date": next_billing,
            "stripe_customer_id": subscription.stripe_customer_id or "",
        }
