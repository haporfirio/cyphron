"""Celery task for daily security score calculation.

Calculates security score for all clients at 06:30 UTC.
Uses sync DB queries (Celery worker context).
"""

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, func

from app.celery_app import celery_app
from app.database_sync import get_sync_db
from app.models.client import Client
from app.models.monitor_result import MonitorResult
from app.models.cve_finding import CveFinding
from app.models.log_detection import LogDetection
from app.models.security_score import SecurityScore
from app.services.score_service import (
    calculate_score,
    calculate_cve_score,
    calculate_logs_score,
    calculate_uptime_score,
    calculate_ssl_domain_score,
    calculate_blacklist_score,
    detect_penalties,
)

logger = logging.getLogger(__name__)


@celery_app.task(name="app.monitors.score_calculator.calculate_all_scores")
def calculate_all_scores():
    """Calculate security score for all clients. Runs at 06:30 UTC."""
    with get_sync_db() as db:
        clients = db.execute(select(Client)).scalars().all()
        for client in clients:
            try:
                _calculate_client_score(db, client)
            except Exception as e:
                logger.error(
                    f"Failed to calculate score for client {client.name}: {e}"
                )


@celery_app.task(name="app.monitors.score_calculator.calculate_score_for_client")
def calculate_score_for_client(client_id: int):
    """Single-client score calculation.

    Used by the activate endpoint to schedule 2-3 extra runs during the
    first 20 minutes after onboarding so the dashboard's score trend chart
    has enough data points to render a line on day 1 (the daily beat
    produces only one point per day, so a fresh client would otherwise see
    'dados insuficientes' for the first 24h).
    """
    with get_sync_db() as db:
        client = db.execute(
            select(Client).where(Client.id == client_id)
        ).scalar_one_or_none()
        if client is None:
            logger.warning(
                f"calculate_score_for_client: client {client_id} not found"
            )
            return
        try:
            _calculate_client_score(db, client)
        except Exception as e:
            logger.error(
                f"Single-client score calculation failed for client "
                f"{client_id}: {e}"
            )


def _calculate_client_score(db, client):
    """Calculate and store security score for one client using sync queries."""
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    since_30d = now - timedelta(days=30)
    since_720h = now - timedelta(hours=720)

    # Uptime percentage
    total_uptime = db.execute(
        select(func.count(MonitorResult.id)).where(
            MonitorResult.client_id == client.id,
            MonitorResult.monitor_type == "uptime",
            MonitorResult.checked_at >= since_720h,
        )
    ).scalar() or 0

    up_count = 0
    if total_uptime > 0:
        up_count = db.execute(
            select(func.count(MonitorResult.id)).where(
                MonitorResult.client_id == client.id,
                MonitorResult.monitor_type == "uptime",
                MonitorResult.status == "up",
                MonitorResult.checked_at >= since_720h,
            )
        ).scalar() or 0

    uptime_pct = round((up_count / total_uptime) * 100, 1) if total_uptime > 0 else 0.0

    # SSL days remaining
    ssl_result = db.execute(
        select(MonitorResult)
        .where(
            MonitorResult.client_id == client.id,
            MonitorResult.monitor_type == "ssl",
            MonitorResult.status != "error",
        )
        .order_by(MonitorResult.checked_at.desc())
        .limit(1)
    ).scalar_one_or_none()
    ssl_days = None
    if ssl_result and ssl_result.details:
        ssl_days = ssl_result.details.get("days_remaining")

    # Domain days remaining
    domain_result = db.execute(
        select(MonitorResult)
        .where(
            MonitorResult.client_id == client.id,
            MonitorResult.monitor_type == "domain",
            MonitorResult.status != "error",
        )
        .order_by(MonitorResult.checked_at.desc())
        .limit(1)
    ).scalar_one_or_none()
    domain_days = None
    if domain_result and domain_result.details:
        domain_days = domain_result.details.get("days_remaining")

    # Blacklist status
    blacklist_result = db.execute(
        select(MonitorResult)
        .where(
            MonitorResult.client_id == client.id,
            MonitorResult.monitor_type == "blacklist",
            MonitorResult.status != "error",
        )
        .order_by(MonitorResult.checked_at.desc())
        .limit(1)
    ).scalar_one_or_none()
    any_ip_listed = (
        blacklist_result is not None and blacklist_result.status == "listed"
    )

    # CVE counts by severity
    cve_rows = db.execute(
        select(CveFinding.cvss_severity, func.count(CveFinding.id))
        .where(CveFinding.client_id == client.id)
        .group_by(CveFinding.cvss_severity)
    ).all()
    cve_summary = {"critical": 0, "high": 0, "medium": 0, "low": 0}
    for severity, count in cve_rows:
        key = (severity or "").lower()
        if key in cve_summary:
            cve_summary[key] = count

    # Check if a CVE scan has ever been run for this client
    has_cve_scan = db.execute(
        select(func.count(CveFinding.id)).where(CveFinding.client_id == client.id)
    ).scalar() > 0 or db.execute(
        select(func.count(MonitorResult.id)).where(
            MonitorResult.client_id == client.id,
            MonitorResult.monitor_type == "cve",
        )
    ).scalar() > 0

    # Log detection counts by severity (last 30 days)
    det_rows = db.execute(
        select(LogDetection.severity, func.count(LogDetection.id))
        .where(
            LogDetection.client_id == client.id,
            LogDetection.detected_at >= since_30d,
        )
        .group_by(LogDetection.severity)
    ).all()
    detection_counts = {sev: count for sev, count in det_rows}

    # Check if client has log collection configured
    has_log_data = client.api_key_hash is not None

    # Calculate category scores
    category_scores = {
        "cve": calculate_cve_score(cve_summary, has_scan=has_cve_scan),
        "logs": calculate_logs_score(detection_counts, has_data=has_log_data),
        "uptime": calculate_uptime_score(uptime_pct),
        "ssl_domain": calculate_ssl_domain_score(ssl_days, domain_days),
        "blacklist": calculate_blacklist_score(any_ip_listed),
    }

    penalties = detect_penalties(uptime_pct, ssl_days)
    result = calculate_score(category_scores, penalties)

    # Store new SecurityScore record
    score = SecurityScore(
        client_id=client.id,
        total=result["total"],
        level=result["level"],
        categories=result["categories"],
        penalties=result["penalties"],
    )
    db.add(score)
    logger.info(
        f"Security score calculated for {client.name}: "
        f"{result['total']}/100 ({result['level']})"
    )
