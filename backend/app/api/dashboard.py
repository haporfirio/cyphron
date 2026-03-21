"""Dashboard API with live monitor data.

Replaces Phase 1 placeholder HEALTH_INDICATORS with computed values
from monitor_results table. Includes sparkline data for uptime response time.

Threshold rules per D-08/D-09:
  Uptime: green <500ms / amber 500-2000ms / red >2000ms; down = crit
  SSL: green >30d / amber 14-30d / red <14d
  Domain: green >60d / amber 14-60d / red <14d
  Blacklist: clean = ok / listed = crit (binary)
"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.repositories.client_repo import ClientRepository
from app.repositories.alert_repo import AlertRepository
from app.repositories.monitor_repo import MonitorRepository

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


def _uptime_indicator(uptime_pct: float, avg_response_ms: float, has_data: bool) -> dict:
    """Compute uptime health indicator from metrics."""
    if not has_data:
        return {"status": "pending", "label": "Aguardando", "value": None, "details": None}

    if uptime_pct == 0:
        return {
            "status": "crit",
            "label": "Fora do ar",
            "value": "Fora do ar",
            "details": {"avg_response_ms": avg_response_ms},
        }

    if uptime_pct >= 99.0:
        status = "ok"
    elif uptime_pct >= 95.0:
        status = "warn"
    else:
        status = "crit"

    return {
        "status": status,
        "label": f"{uptime_pct}%",
        "value": f"{uptime_pct}%",
        "details": {"avg_response_ms": avg_response_ms},
    }


def _ssl_indicator(result) -> dict:
    """Compute SSL health indicator from latest monitor result."""
    if result is None:
        return {"status": "pending", "label": "Aguardando", "value": None, "details": None}

    details = result.details or {}
    days = details.get("days_remaining")

    if days is None:
        return {"status": "pending", "label": "Aguardando", "value": None, "details": None}

    extra = {}
    if "expiry_date" in details:
        extra["expiry_date"] = details["expiry_date"]
    if "issuer" in details:
        extra["issuer"] = details["issuer"]

    if days < 0:
        return {
            "status": "crit",
            "label": "Expirado",
            "value": "Expirado",
            "details": extra or None,
        }
    elif days < 14:
        return {
            "status": "crit",
            "label": f"{days}d",
            "value": f"{days} dias",
            "details": extra or None,
        }
    elif days <= 30:
        return {
            "status": "warn",
            "label": f"{days}d",
            "value": f"{days} dias",
            "details": extra or None,
        }
    else:
        return {
            "status": "ok",
            "label": f"{days}d",
            "value": f"{days} dias",
            "details": extra or None,
        }


def _domain_indicator(result) -> dict:
    """Compute domain/WHOIS health indicator from latest monitor result."""
    if result is None:
        return {"status": "pending", "label": "Aguardando", "value": None, "details": None}

    details = result.details or {}
    days = details.get("days_remaining")

    if days is None:
        return {"status": "pending", "label": "Aguardando", "value": None, "details": None}

    extra = {}
    if "expiry_date" in details:
        extra["expiry_date"] = details["expiry_date"]
    if "registrar" in details:
        extra["registrar"] = details["registrar"]

    if days < 0:
        return {
            "status": "crit",
            "label": "Expirado",
            "value": "Expirado",
            "details": extra or None,
        }
    elif days < 14:
        return {
            "status": "crit",
            "label": f"{days}d",
            "value": f"{days} dias",
            "details": extra or None,
        }
    elif days <= 60:
        return {
            "status": "warn",
            "label": f"{days}d",
            "value": f"{days} dias",
            "details": extra or None,
        }
    else:
        return {
            "status": "ok",
            "label": f"{days}d",
            "value": f"{days} dias",
            "details": extra or None,
        }


def _blacklist_indicator(result) -> dict:
    """Compute blacklist health indicator from latest monitor result."""
    if result is None:
        return {"status": "pending", "label": "Aguardando", "value": None, "details": None}

    details = result.details or {}
    status_val = result.status  # "clean" or "listed"

    if status_val == "listed":
        return {
            "status": "crit",
            "label": "Listado",
            "value": "Listado",
            "details": {
                "listed_on": details.get("listed_on", []),
                "listed_count": details.get("listed_count", 0),
            },
        }
    else:
        return {
            "status": "ok",
            "label": "Limpo",
            "value": "Limpo",
            "details": {
                "lists_checked": details.get("lists_checked", 0),
            },
        }


@router.get("/")
async def dashboard(
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return all clients with live health status, sparkline data, and recent alerts."""
    client_repo = ClientRepository(session)
    alert_repo = AlertRepository(session)
    monitor_repo = MonitorRepository(session)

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

        # Compute live health indicators from monitor results
        uptime_result = await monitor_repo.get_latest_result(client.id, "uptime")
        ssl_result = await monitor_repo.get_latest_result(client.id, "ssl")
        domain_result = await monitor_repo.get_latest_result(client.id, "domain")
        blacklist_result = await monitor_repo.get_latest_result(client.id, "blacklist")

        has_uptime_data = uptime_result is not None
        uptime_pct = await monitor_repo.get_uptime_percentage(client.id) if has_uptime_data else 0.0
        avg_response = await monitor_repo.get_avg_response_time(client.id) if has_uptime_data else 0.0

        # Get sparkline data
        sparkline = await monitor_repo.get_sparkline_data(client.id)

        dashboard_clients.append({
            "id": client.id,
            "name": client.name,
            "health_status": {
                "Uptime": _uptime_indicator(uptime_pct, avg_response, has_uptime_data),
                "SSL": _ssl_indicator(ssl_result),
                "Domain": _domain_indicator(domain_result),
                "CVE": {"status": "pending", "label": "Aguardando", "value": None, "details": None},
                "Blacklist": _blacklist_indicator(blacklist_result),
            },
            "sparkline": sparkline,
            "recent_alerts": recent_alert_data,
            "alert_summary": {
                "critical": summary.critical_count,
                "high": summary.high_count,
                "info": summary.info_count,
                "unread": summary.unread_count,
            },
        })

    return {"clients": dashboard_clients}
