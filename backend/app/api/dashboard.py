from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.repositories.client_repo import ClientRepository
from app.repositories.alert_repo import AlertRepository

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])

# Phase 1 placeholder: all 4 health indicators show "pending" / "Aguardando"
HEALTH_INDICATORS = [
    {"name": "Uptime", "status": "pending", "label": "Aguardando"},
    {"name": "SSL", "status": "pending", "label": "Aguardando"},
    {"name": "CVE", "status": "pending", "label": "Aguardando"},
    {"name": "Blacklist", "status": "pending", "label": "Aguardando"},
]


@router.get("/")
async def dashboard(
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return all clients with placeholder health status and recent alerts."""
    client_repo = ClientRepository(session)
    alert_repo = AlertRepository(session)

    clients = await client_repo.find_all()
    dashboard_clients = []

    for client in clients:
        # Get recent alerts for this client
        recent_alerts = await alert_repo.find_recent_by_client(client.id, limit=3)
        recent_alert_data = [
            {
                "id": a.id,
                "severity": a.severity.value,
                "title": a.title,
                "created_at": a.created_at.isoformat() if a.created_at else None,
                "status": a.status.value,
            }
            for a in recent_alerts
        ]

        # Get alert summary for this client
        summary = await alert_repo.get_summary(client.id)

        dashboard_clients.append({
            "id": client.id,
            "name": client.name,
            "health_status": {
                indicator["name"]: {
                    "status": indicator["status"],
                    "label": indicator["label"],
                }
                for indicator in HEALTH_INDICATORS
            },
            "recent_alerts": recent_alert_data,
            "alert_summary": {
                "critical": summary.critical_count,
                "high": summary.high_count,
                "info": summary.info_count,
                "unread": summary.unread_count,
            },
        })

    return {"clients": dashboard_clients}
