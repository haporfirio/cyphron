"""Monitor config, sparkline, CVE scan, AI summary, and log detection API.

Phase 2: Per-client intervals and mute settings (D-15).
Phase 3: CVE scan triggers, AI summary triggers, log detection queries.
"""
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.limiter import limiter

from app.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.repositories.monitor_repo import MonitorRepository
from app.repositories.cve_repo import CveRepository
from app.repositories.log_repo import LogRepository
from app.schemas.monitor import MonitorConfigResponse, MonitorConfigUpdate, SparklinePoint
from app.utils.audit import record_audit

router = APIRouter(prefix="/api/monitors", tags=["monitors"])


@router.get("/config/{client_id}", response_model=MonitorConfigResponse)
async def get_monitor_config(
    client_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get monitor config for a client. Returns defaults if none exists."""
    repo = MonitorRepository(session)
    config = await repo.get_monitor_config(client_id)
    if config is None:
        # Return defaults without persisting
        return MonitorConfigResponse(
            client_id=client_id,
            uptime_interval_minutes=3,
            blacklist_interval_minutes=60,
            telegram_muted=False,
        )
    return MonitorConfigResponse.model_validate(config)


@router.put("/config/{client_id}", response_model=MonitorConfigResponse)
@limiter.limit("60/minute")
async def update_monitor_config(
    request: Request,
    client_id: int,
    data: MonitorConfigUpdate,
    request: Request,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update monitor config for a client. Creates config if none exists."""
    update_data = data.model_dump(exclude_unset=True)
    if not update_data:
        raise HTTPException(status_code=400, detail="No fields to update")

    repo = MonitorRepository(session)
    config = await repo.upsert_monitor_config(client_id, update_data)
    await record_audit(session=session, user_id=current_user.id, action="update", resource_type="config", resource_id=client_id, ip_address=request.client.host if request.client else "unknown")
    return MonitorConfigResponse.model_validate(config)


@router.get("/sparkline/{client_id}", response_model=list[SparklinePoint])
async def get_sparkline(
    client_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get 24h response time sparkline data for a client."""
    repo = MonitorRepository(session)
    data = await repo.get_sparkline_data(client_id)
    return [SparklinePoint(**point) for point in data]


# --- Trigger all monitors for a client ---


@router.post("/scan-all/{client_id}")
async def trigger_all_scans(
    client_id: int,
    current_user: User = Depends(get_current_user),
):
    """Trigger all monitor scans for a client. Useful for first-time setup."""
    from app.monitors.uptime import check_all_endpoints
    from app.monitors.ssl_monitor import check_all_certificates
    from app.monitors.domain_monitor import check_all_domains
    from app.monitors.blacklist import check_all_ips
    from app.monitors.cve_scanner import scan_single_client
    from app.monitors.score_calculator import calculate_all_scores

    check_all_endpoints.delay()
    check_all_certificates.delay()
    check_all_domains.delay()
    check_all_ips.delay()
    scan_single_client.delay(client_id)
    calculate_all_scores.apply_async(countdown=30)

    return {"message": "All scans queued", "client_id": client_id}


# --- Phase 3: CVE endpoints ---


@router.post("/cve/scan/{client_id}")
@limiter.limit("60/minute")
async def trigger_cve_scan(
    request: Request,
    client_id: int,
    current_user: User = Depends(get_current_user),
):
    """Trigger a manual CVE scan for a client. Rejects if scan already running."""
    from app.monitors.cve_scanner import scan_single_client, is_cve_scan_running

    if is_cve_scan_running(client_id):
        raise HTTPException(status_code=409, detail="Scan already running for this client")

    scan_single_client.delay(client_id)
    return {"message": "CVE scan queued", "client_id": client_id}


@router.get("/cve/scan/{client_id}/status")
async def get_cve_scan_status(
    client_id: int,
    current_user: User = Depends(get_current_user),
):
    """Check if a CVE scan is currently running for a client."""
    from app.monitors.cve_scanner import is_cve_scan_running

    running = is_cve_scan_running(client_id)
    return {"client_id": client_id, "scanning": running}


@router.get("/cve/{client_id}")
async def get_cve_findings(
    client_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get CVE findings and technologies for a client."""
    cve_repo = CveRepository(session)
    findings = await cve_repo.get_cve_findings(client_id)
    technologies = await cve_repo.get_technologies(client_id)
    summary = await cve_repo.get_cve_summary(client_id)
    last_scan = await cve_repo.get_last_scan_date(client_id)

    return {
        "summary": summary,
        "findings": [
            {
                "id": f.id,
                "cve_id": f.cve_id,
                "description": f.description,
                "cvss_score": f.cvss_score,
                "cvss_severity": f.cvss_severity,
                "nvd_url": f.nvd_url,
                "found_at": f.found_at.isoformat() if f.found_at else None,
            }
            for f in findings
        ],
        "technologies": [
            {
                "id": t.id,
                "name": t.name,
                "version": t.version,
                "category": t.category,
            }
            for t in technologies
        ],
        "last_scan": last_scan.isoformat() if last_scan else None,
    }


# --- Phase 3: AI Summary endpoints ---


@router.post("/ai/summary/{client_id}")
@limiter.limit("60/minute")
async def trigger_ai_summary(
    request: Request,
    client_id: int,
    current_user: User = Depends(get_current_user),
):
    """Trigger on-demand daily summary generation for a client."""
    from app.monitors.ai_summary import generate_daily_summaries
    generate_daily_summaries.delay()
    return {"message": "AI summary generation queued", "client_id": client_id}


@router.post("/ai/summary/alert/{alert_id}")
@limiter.limit("60/minute")
async def trigger_alert_ai_summary(
    request: Request,
    alert_id: int,
    current_user: User = Depends(get_current_user),
):
    """Trigger on-demand AI summary for a specific alert."""
    from app.monitors.ai_summary import generate_on_demand_summary
    generate_on_demand_summary.delay(alert_id)
    return {"message": "Alert AI summary queued", "alert_id": alert_id}


# --- Phase 3: Log detection endpoints ---


@router.get("/logs/{client_id}/detections")
async def get_log_detections(
    client_id: int,
    hours: int = Query(default=24, ge=1, le=168),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get log detections for a client (paginated, default last 24h)."""
    log_repo = LogRepository(session)
    detections, total = await log_repo.get_detections_paginated(
        client_id, hours=hours, offset=offset, limit=limit
    )
    return {
        "detections": [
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
            for d in detections
        ],
        "total": total,
        "offset": offset,
        "limit": limit,
    }
