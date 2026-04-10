"""Dashboard API with live monitor data.

Replaces Phase 1 placeholder HEALTH_INDICATORS with computed values
from monitor_results table. Includes sparkline data for uptime response time.

Threshold rules per D-08/D-09:
  Uptime: green <500ms / amber 500-2000ms / red >2000ms; down = crit
  SSL: green >30d / amber 14-30d / red <14d
  Domain: green >60d / amber 14-60d / red <14d
  Blacklist: clean = ok / listed = crit (binary)

Phase 3 additions:
  CVE: live severity from cve_repo (critical/high/medium/low counts)
  Logs: detection severity from log_repo (conditional on client.api_key)
  Cloudflare: latest snapshots from cloudflare_repo (conditional on client.cloudflare_token)
  AI Summary: latest daily summary from ai_summary_repo
"""
import datetime

from fastapi import APIRouter, Depends
from starlette.requests import Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.limiter import limiter

from app.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.repositories.client_repo import ClientRepository
from app.repositories.alert_repo import AlertRepository
from app.repositories.monitor_repo import MonitorRepository
from app.repositories.cve_repo import CveRepository
from app.repositories.log_repo import LogRepository
from app.repositories.ai_summary_repo import AiSummaryRepository
from app.repositories.cloudflare_repo import CloudflareRepository
from app.repositories.score_repo import ScoreRepository

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


def _uptime_indicator(uptime_pct: float | None, avg_response_ms: float, has_data: bool) -> dict:
    """Compute uptime health indicator from metrics."""
    if not has_data or uptime_pct is None:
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

    extra = {"days_remaining": days}
    if "expiry_date" in details:
        extra["expiry_date"] = details["expiry_date"]
    if "issuer" in details:
        extra["issuer"] = details["issuer"]

    if days < 0:
        return {
            "status": "crit",
            "label": "Expirado",
            "value": "Expirado",
            "details": extra,
        }
    elif days < 14:
        return {
            "status": "crit",
            "label": f"{days}d",
            "value": f"{days} dias",
            "details": extra,
        }
    elif days <= 30:
        return {
            "status": "warn",
            "label": f"{days}d",
            "value": f"{days} dias",
            "details": extra,
        }
    else:
        return {
            "status": "ok",
            "label": f"{days}d",
            "value": f"{days} dias",
            "details": extra,
        }


def _domain_indicator(result) -> dict:
    """Compute domain/WHOIS health indicator from latest monitor result."""
    if result is None:
        return {"status": "pending", "label": "Aguardando", "value": None, "details": None}

    details = result.details or {}
    days = details.get("days_remaining")

    if days is None:
        return {"status": "pending", "label": "Aguardando", "value": None, "details": None}

    extra = {"days_remaining": days}
    if "expiry_date" in details:
        extra["expiry_date"] = details["expiry_date"]
    if "registrar" in details:
        extra["registrar"] = details["registrar"]

    if days < 0:
        return {
            "status": "crit",
            "label": "Expirado",
            "value": "Expirado",
            "details": extra,
        }
    elif days < 14:
        return {
            "status": "crit",
            "label": f"{days}d",
            "value": f"{days} dias",
            "details": extra,
        }
    elif days <= 60:
        return {
            "status": "warn",
            "label": f"{days}d",
            "value": f"{days} dias",
            "details": extra,
        }
    else:
        return {
            "status": "ok",
            "label": f"{days}d",
            "value": f"{days} dias",
            "details": extra,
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


def _cve_indicator(cve_summary: dict, last_scan_date: datetime.datetime | None) -> dict:
    """Compute CVE health indicator from live severity data."""
    if last_scan_date is None:
        return {"status": "pending", "label": "Aguardando", "value": None, "details": None}

    critical = cve_summary.get("critical", 0)
    high = cve_summary.get("high", 0)
    medium = cve_summary.get("medium", 0)
    low = cve_summary.get("low", 0)
    total = critical + high + medium + low

    if critical > 0:
        return {
            "status": "crit",
            "label": f"{critical} critico",
            "value": f"{critical} criticos, {high} altos",
            "details": cve_summary,
        }
    elif high > 0 or medium > 0:
        label_count = high if high > 0 else medium
        label_type = "alto" if high > 0 else "medio"
        return {
            "status": "warn",
            "label": f"{label_count} {label_type}",
            "value": f"{high} altos, {medium} medios",
            "details": cve_summary,
        }
    else:
        return {
            "status": "ok",
            "label": "0 CVEs",
            "value": "Nenhuma vulnerabilidade",
            "details": cve_summary,
        }


async def _logs_indicator(log_repo: LogRepository, client_id: int) -> dict | None:
    """Compute logs health indicator from detection severity counts.

    Returns None if client has no api_key (indicator not shown per UI-SPEC).
    """
    severity_counts = await log_repo.get_detection_count_by_severity(client_id)
    total = sum(severity_counts.values())

    if total == 0:
        return {"status": "ok", "label": "Normal", "value": "Sem deteccoes", "details": None}

    critical_count = severity_counts.get("critical", 0)
    high_count = severity_counts.get("high", 0)

    if critical_count > 0 or high_count > 0:
        combined = critical_count + high_count
        return {
            "status": "crit",
            "label": f"{combined} alto",
            "value": f"{critical_count} criticos, {high_count} altos",
            "details": severity_counts,
        }

    info_count = severity_counts.get("info", 0)
    if info_count > 0:
        return {
            "status": "warn",
            "label": f"{info_count} info",
            "value": f"{info_count} deteccoes informativas",
            "details": severity_counts,
        }

    return {"status": "ok", "label": "Normal", "value": None, "details": severity_counts}


@router.get("/")
@limiter.limit("60/minute")
async def dashboard(
    request: Request,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return all clients with live health status, sparkline data, and recent alerts."""
    client_repo = ClientRepository(session)
    alert_repo = AlertRepository(session)
    monitor_repo = MonitorRepository(session)
    cve_repo = CveRepository(session)
    log_repo = LogRepository(session)
    ai_summary_repo = AiSummaryRepository(session)
    cf_repo = CloudflareRepository(session)
    score_repo = ScoreRepository(session)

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
        uptime_pct = await monitor_repo.get_uptime_percentage(client.id) if has_uptime_data else None
        avg_response = await monitor_repo.get_avg_response_time(client.id) if has_uptime_data else 0.0

        # Get sparkline data
        sparkline = await monitor_repo.get_sparkline_data(client.id)

        # Phase 3: CVE data
        cve_summary = await cve_repo.get_cve_summary(client.id)
        last_scan_date = await cve_repo.get_last_scan_date(client.id)
        cve_findings = await cve_repo.get_cve_findings(client.id)
        cve_technologies = await cve_repo.get_technologies(client.id)

        cve_data = {
            "summary": cve_summary,
            "findings": [
                {
                    "id": f.id,
                    "cve_id": f.cve_id,
                    "technology_name": "",
                    "technology_version": None,
                    "description": f.description,
                    "cvss_score": f.cvss_score,
                    "cvss_severity": f.cvss_severity,
                    "nvd_url": f.nvd_url,
                    "found_at": f.found_at.isoformat() if f.found_at else None,
                }
                for f in cve_findings
            ],
            "technologies": [
                {
                    "id": t.id,
                    "name": t.name,
                    "version": t.version,
                    "category": t.category,
                }
                for t in cve_technologies
            ],
            "last_scan": last_scan_date.isoformat() if last_scan_date else None,
        }

        # Phase 3: Log data (conditional on api_key)
        log_data = None
        logs_indicator = None
        if client.api_key:
            logs_indicator = await _logs_indicator(log_repo, client.id)
            volume_sparkline = await log_repo.get_volume_sparkline(client.id)
            detection_summary = await log_repo.get_detection_summary(client.id)
            recent_detections = await log_repo.get_recent_detections(client.id, limit=5)
            baseline_avg = await log_repo.get_baseline_volume(client.id)
            log_data = {
                "volume_sparkline": volume_sparkline,
                "detection_summary": detection_summary,
                "recent_detections": [
                    {
                        "id": d.id,
                        "detection_type": d.detection_type,
                        "severity": d.severity,
                        "source_ip": d.source_ip,
                        "path": d.path,
                        "description": d.description,
                        "count": d.count,
                        "detected_at": d.detected_at.isoformat() if d.detected_at else None,
                    }
                    for d in recent_detections
                ],
                "baseline": {"avg": round(baseline_avg, 1), "learning_days": 7},
            }

        # Phase 3: Cloudflare data (conditional on cloudflare_token)
        cloudflare_data = None
        if client.cloudflare_token:
            cf_snapshots = await cf_repo.get_latest_snapshots(client.id)
            last_pull = await cf_repo.get_latest_snapshot_time(client.id)
            cloudflare_data = {
                **cf_snapshots,
                "last_pull": last_pull.isoformat() if last_pull else None,
            }

        # Phase 3: AI summary
        ai_summary = None
        latest_daily = await ai_summary_repo.get_latest_daily(client.id)
        if latest_daily:
            ai_summary = {
                "content": latest_daily.content,
                "model_used": latest_daily.model_used,
                "generated_at": latest_daily.generated_at.isoformat() if latest_daily.generated_at else None,
            }

        # Build health status
        health_status = {
            "Uptime": _uptime_indicator(uptime_pct, avg_response, has_uptime_data),
            "SSL": _ssl_indicator(ssl_result),
            "Domain": _domain_indicator(domain_result),
            "CVE": _cve_indicator(cve_summary, last_scan_date),
            "Blacklist": _blacklist_indicator(blacklist_result),
        }
        if client.api_key:
            health_status["Logs"] = logs_indicator

        # Phase 4: Security score
        score = await score_repo.get_latest(client.id)
        security_score_data = None
        if score:
            security_score_data = {
                "total": score.total,
                "level": score.level,
                "categories": score.categories,
                "penalties": score.penalties,
                "calculated_at": score.calculated_at.isoformat() if score.calculated_at else None,
            }

        dashboard_clients.append({
            "id": client.id,
            "name": client.name,
            "health_status": health_status,
            "sparkline": sparkline,
            "recent_alerts": recent_alert_data,
            "alert_summary": {
                "critical": summary.critical_count,
                "high": summary.high_count,
                "info": summary.info_count,
                "unread": summary.unread_count,
            },
            "cve_data": cve_data,
            "log_data": log_data,
            "cloudflare_data": cloudflare_data,
            "ai_summary": ai_summary,
            "security_score": security_score_data,
        })

    return {"clients": dashboard_clients}
