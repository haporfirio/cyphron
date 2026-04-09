"""Admin platform metrics endpoint (ADMIN-01, D-02).

Returns business KPIs for the admin panel: total clients, MRR, plan distribution,
recent signups, and active plans. All data is aggregated via SQLAlchemy queries.

SECURITY: This endpoint NEVER joins or returns client security data.
Per LGPD Art. 46, the admin panel shows only business/billing metrics,
not client security posture (no scores, alerts, monitors, or CVE data).
"""

import logging
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Request
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.api.deps import get_current_user
from app.limiter import limiter
from app.models.user import User
from app.models.client import Client
from app.models.plan import Plan
from app.models.subscription import Subscription

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/admin/metrics", tags=["admin-metrics"])


@router.get("/")
@limiter.limit("30/minute")
async def get_platform_metrics(
    request: Request,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return platform-wide business metrics for admin dashboard.

    Per ADMIN-01 and D-02: MRR, client count, plan distribution, recent signups.
    Per D-03: Data loads on request, no polling.
    """
    # Total clients
    total_clients = await session.scalar(
        select(func.count(Client.id))
    ) or 0

    # MRR (Monthly Recurring Revenue) from active subscriptions
    # Only count subscriptions with active-like statuses
    mrr_cents = await session.scalar(
        select(func.coalesce(func.sum(Plan.monthly_price_cents), 0))
        .select_from(Subscription)
        .join(Plan, Subscription.plan_id == Plan.id)
        .where(Subscription.status.in_(["active", "trialing", "past_due"]))
    ) or 0

    # Format MRR as Brazilian Real
    mrr_display = f"R$ {mrr_cents / 100:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

    # Plan distribution (how many subscriptions per plan, excluding canceled)
    plan_dist_query = await session.execute(
        select(Plan.name, func.count(Subscription.id))
        .select_from(Subscription)
        .join(Plan, Subscription.plan_id == Plan.id)
        .where(Subscription.status != "canceled")
        .group_by(Plan.name)
    )
    plan_distribution = [
        {"plan_name": row[0], "count": row[1]}
        for row in plan_dist_query.all()
    ]

    # Recent signups in the last 30 days
    thirty_days_ago = datetime.utcnow() - timedelta(days=30)
    recent_signups_30d = await session.scalar(
        select(func.count(Client.id))
        .where(Client.created_at >= thirty_days_ago)
    ) or 0

    # Active plans count
    active_plans_count = await session.scalar(
        select(func.count(Plan.id))
        .where(Plan.is_active.is_(True))
    ) or 0

    # Recent clients (last 10, ordered by created_at desc)
    # SECURITY: Only business fields -- NO client security data whatsoever.
    recent_clients_result = await session.execute(
        select(
            Client.id,
            Client.name,
            Client.email,
            Client.created_at,
            Client.setup_status,
        )
        .order_by(Client.created_at.desc())
        .limit(10)
    )
    recent_clients = [
        {
            "id": row.id,
            "name": row.name,
            "email": row.email,
            "created_at": row.created_at.isoformat() if row.created_at else None,
            "setup_status": row.setup_status,
        }
        for row in recent_clients_result.all()
    ]

    return {
        "total_clients": total_clients,
        "mrr_cents": mrr_cents,
        "mrr_display": mrr_display,
        "plan_distribution": plan_distribution,
        "recent_signups_30d": recent_signups_30d,
        "active_plans_count": active_plans_count,
        "recent_clients": recent_clients,
    }
