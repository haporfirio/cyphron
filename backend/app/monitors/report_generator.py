"""Celery task for monthly report generation and status notification.

Generates reports for all active clients on the 1st of each month at 08:00 UTC.
Uses sync DB queries (Celery worker context) following score_calculator.py pattern.
"""

import asyncio
import logging
import threading
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, func

from app.celery_app import celery_app
from app.database_sync import get_sync_db
from app.models.client import Client
from app.models.report import Report
from app.models.security_score import SecurityScore
from app.services.pdf_service import PdfService

logger = logging.getLogger(__name__)


def _run_async_email(coro):
    """Run async email coroutine from sync Celery context.

    Uses asyncio.run() when no event loop is active (normal case).
    Falls back to running in a new thread if asyncio.run() raises
    RuntimeError due to an already-active event loop (e.g., some
    Celery worker configurations with gevent/eventlet).
    """
    try:
        return asyncio.run(coro)
    except RuntimeError:
        # Fallback: run in a new thread with its own event loop
        result = [None]
        exc = [None]

        def _thread_target():
            try:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    result[0] = loop.run_until_complete(coro)
                finally:
                    loop.close()
            except Exception as e:
                exc[0] = e

        t = threading.Thread(target=_thread_target)
        t.start()
        t.join(timeout=60)

        if exc[0]:
            raise exc[0]
        return result[0]


@celery_app.task(name="app.monitors.report_generator.generate_monthly_reports")
def generate_monthly_reports():
    """Generate and email monthly reports for all active clients.

    Runs on 1st of each month at 08:00 UTC (after score calculation at 06:30).
    Only processes clients with setup_status='active' (per D-11).
    Errors per-client are caught and logged; one failure does not stop others.
    """
    with get_sync_db() as db:
        # Only active clients (per D-11)
        # Use getattr for setup_status since field may not exist in all worktrees
        # (Phase 6 addition). When field exists, filter by 'active'; when missing,
        # process all clients as fallback.
        if hasattr(Client, "setup_status"):
            clients = db.execute(
                select(Client).where(Client.setup_status == "active")
            ).scalars().all()
        else:
            clients = db.execute(select(Client)).scalars().all()

        if not clients:
            logger.info("No active clients found for monthly report generation")
            return

        logger.info("Generating monthly reports for %d active clients", len(clients))

        for client in clients:
            try:
                _generate_client_report(db, client)
            except Exception as e:
                logger.error(
                    "Failed to generate monthly report for client %s (id=%d): %s",
                    client.name, client.id, e,
                )


def _generate_client_report(db, client):
    """Generate report, render PDF, and send status notification for one client.

    Uses sync DB for report data collection and Celery-safe patterns.
    PDF is generated for dashboard display; a generic status email is sent
    via _run_async_email() which handles both normal and nested-event-loop
    scenarios safely.
    """
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    period_end = now
    period_start = now - timedelta(days=30)

    # Collect report data using sync queries
    report_data = _collect_sync_report_data(db, client.id, period_start, period_end)

    # Get latest security score for this client
    latest_score = db.execute(
        select(SecurityScore)
        .where(SecurityScore.client_id == client.id)
        .order_by(SecurityScore.calculated_at.desc())
        .limit(1)
    ).scalar_one_or_none()

    score_total = latest_score.total if latest_score else 0
    score_level = latest_score.level if latest_score else "critical"

    # Build sections (simplified sync version)
    from app.services.report_service import REPORT_SECTIONS

    sections = []
    for key, heading in REPORT_SECTIONS:
        enabled = True
        if key == "cloudflare" and not getattr(client, "cloudflare_token", None):
            enabled = False
        sections.append({
            "key": key,
            "heading": heading,
            "enabled": enabled,
            "content": "",
            "ai_generated": False,
        })

    # Create report with status "published" (auto-generated, per RESEARCH Open Question 3)
    report = Report(
        client_id=client.id,
        period_start=period_start,
        period_end=period_end,
        status="published",
        security_score=score_total,
        score_breakdown={
            "total": score_total,
            "level": score_level,
            "categories": latest_score.categories if latest_score else [],
            "penalties": latest_score.penalties if latest_score else [],
        },
        sections=sections,
    )
    db.add(report)
    db.flush()  # Get report.id before PDF generation

    # Generate PDF
    try:
        pdf_service = PdfService()
        pdf_bytes = pdf_service.render_pdf(report, report_data)
    except Exception as e:
        logger.error("PDF generation failed for client %s: %s", client.name, e)
        return

    logger.info(
        "Monthly report generated for %s: score=%d, pdf_size=%d bytes",
        client.name, score_total, len(pdf_bytes),
    )

    # Send generic monthly status email to client (PDF stays on dashboard only)
    if getattr(client, "email_notifications_enabled", False) and getattr(client, "email", None):
        from app.utils.email import send_monthly_status
        from app.models.email_log import EmailLog, EmailType, EmailStatus

        try:
            _run_async_email(send_monthly_status(client.email))
            email_log = EmailLog(
                client_id=client.id,
                alert_id=None,
                type=EmailType.MONTHLY_STATUS,
                recipient_email=client.email,
                subject="Cyphron — Monitoramento Ativo",
                body="Prezado(a), informamos que o monitoramento de segurança da sua infraestrutura está ativo e operando normalmente. Caso tenha dúvidas, entre em contato com seu consultor. — Equipe Cyphron",
                status=EmailStatus.SENT,
                sent_by="system",
            )
            db.add(email_log)
            logger.info("Monthly status email sent to %s for client %s", client.email, client.name)
        except Exception as e:
            logger.error("Failed to send monthly status to %s: %s", client.email, e)
            email_log = EmailLog(
                client_id=client.id,
                alert_id=None,
                type=EmailType.MONTHLY_STATUS,
                recipient_email=client.email,
                subject="Cyphron — Monitoramento Ativo",
                body="(monthly status)",
                status=EmailStatus.FAILED,
                error_message=str(e)[:500],
                sent_by="system",
            )
            db.add(email_log)


def _collect_sync_report_data(db, client_id: int, period_start, period_end) -> dict:
    """Collect report data using sync DB queries for Celery context.

    Simplified version of ReportDataService.collect_report_data() using sync session.
    Returns the same dict structure that PdfService.render_html() expects.
    """
    from app.models.monitor_result import MonitorResult
    from app.models.cve_finding import CveFinding
    from app.models.log_detection import LogDetection

    since = period_start

    # Uptime percentage
    total_uptime = db.execute(
        select(func.count(MonitorResult.id)).where(
            MonitorResult.client_id == client_id,
            MonitorResult.monitor_type == "uptime",
            MonitorResult.checked_at >= since,
        )
    ).scalar() or 0

    up_count = 0
    if total_uptime > 0:
        up_count = db.execute(
            select(func.count(MonitorResult.id)).where(
                MonitorResult.client_id == client_id,
                MonitorResult.monitor_type == "uptime",
                MonitorResult.status == "up",
                MonitorResult.checked_at >= since,
            )
        ).scalar() or 0

    uptime_pct = round((up_count / total_uptime) * 100, 1) if total_uptime > 0 else 0.0

    # SSL days remaining
    ssl_result = db.execute(
        select(MonitorResult)
        .where(
            MonitorResult.client_id == client_id,
            MonitorResult.monitor_type == "ssl",
            MonitorResult.status != "error",
        )
        .order_by(MonitorResult.checked_at.desc())
        .limit(1)
    ).scalar_one_or_none()
    ssl_days = ssl_result.details.get("days_remaining") if ssl_result and ssl_result.details else None

    # Domain days remaining
    domain_result = db.execute(
        select(MonitorResult)
        .where(
            MonitorResult.client_id == client_id,
            MonitorResult.monitor_type == "domain",
            MonitorResult.status != "error",
        )
        .order_by(MonitorResult.checked_at.desc())
        .limit(1)
    ).scalar_one_or_none()
    domain_days = domain_result.details.get("days_remaining") if domain_result and domain_result.details else None

    # Blacklist
    blacklist_result = db.execute(
        select(MonitorResult)
        .where(
            MonitorResult.client_id == client_id,
            MonitorResult.monitor_type == "blacklist",
            MonitorResult.status != "error",
        )
        .order_by(MonitorResult.checked_at.desc())
        .limit(1)
    ).scalar_one_or_none()
    blacklist_status = blacklist_result.status if blacklist_result else "clean"

    # CVE summary
    cve_rows = db.execute(
        select(CveFinding.cvss_severity, func.count(CveFinding.id))
        .where(CveFinding.client_id == client_id)
        .group_by(CveFinding.cvss_severity)
    ).all()
    cve_summary = {"critical": 0, "high": 0, "medium": 0, "low": 0}
    for severity, count in cve_rows:
        key = (severity or "").lower()
        if key in cve_summary:
            cve_summary[key] = count

    # Log detection counts
    det_rows = db.execute(
        select(LogDetection.severity, func.count(LogDetection.id))
        .where(
            LogDetection.client_id == client_id,
            LogDetection.detected_at >= since,
        )
        .group_by(LogDetection.severity)
    ).all()
    detection_counts = {sev: count for sev, count in det_rows}

    # Score trend (30 days)
    score_rows = db.execute(
        select(SecurityScore.total, SecurityScore.calculated_at)
        .where(
            SecurityScore.client_id == client_id,
            SecurityScore.calculated_at >= since,
        )
        .order_by(SecurityScore.calculated_at.asc())
    ).all()
    score_trend = [
        {"date": row.calculated_at.strftime("%d/%m"), "score": row.total}
        for row in score_rows
    ]

    return {
        "uptime": {
            "percentage": uptime_pct,
            "avg_response_ms": 0,
            "sparkline": [],
        },
        "ssl": {"days_remaining": ssl_days, "details": {}},
        "domain": {"days_remaining": domain_days, "details": {}},
        "blacklist": {"status": blacklist_status, "details": {}},
        "cves": {"summary": cve_summary, "findings": [], "technologies": []},
        "logs": {"detection_counts": detection_counts, "recent_detections": []},
        "cloudflare": {},
        "ai_summaries": {"latest": None, "generated_at": None},
        "score_trend": score_trend,
    }
