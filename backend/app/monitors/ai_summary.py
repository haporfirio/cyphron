"""AI summary monitor: daily consolidated summaries and on-demand alert summaries.

AISM-01: On-demand anomaly summary via OpenRouter LLM.
AISM-02: Daily consolidated summary via OpenRouter LLM at 06:00 UTC.
D-18/D-19: AI summary generation tasks.
"""
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.celery_app import celery_app
from app.config import settings
from app.database_sync import get_sync_db
from app.models.ai_summary import AiSummary
from app.models.alert import Alert
from app.models.cloudflare_snapshot import CloudflareSnapshot
from app.models.log_detection import LogDetection
from app.monitors.base import get_all_clients_with_relations
from app.services.ai_summary_service import (
    generate_anomaly_summary,
    generate_daily_summary,
)

logger = logging.getLogger(__name__)


@celery_app.task(name="app.monitors.ai_summary.generate_daily_summaries")
def generate_daily_summaries():
    """Generate daily consolidated summary for each client. Runs at 06:00 UTC."""
    with get_sync_db() as db:
        clients = get_all_clients_with_relations(db)
        for client in clients:
            try:
                _generate_client_daily_summary(db, client)
            except Exception as e:
                logger.error("Monitor ai_summary failed for client %d: %s", client.id, e)
                continue


def _generate_client_daily_summary(db, client):
    """Gather last 24h events and generate daily summary for one client."""
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    since = now - timedelta(hours=24)

    events_data = []

    # Gather alerts from last 24h
    alerts = db.execute(
        select(Alert).where(
            Alert.client_id == client.id,
            Alert.created_at >= since,
        )
    ).scalars().all()

    for alert in alerts:
        events_data.append({
            "type": "alert",
            "alert_type": alert.alert_type,
            "severity": alert.severity.value if hasattr(alert.severity, "value") else str(alert.severity),
            "title": alert.title,
            "description": alert.description,
            "created_at": str(alert.created_at),
        })

    # Gather log detections from last 24h
    detections = db.execute(
        select(LogDetection).where(
            LogDetection.client_id == client.id,
            LogDetection.detected_at >= since,
        )
    ).scalars().all()

    for det in detections:
        events_data.append({
            "type": "log_detection",
            "detection_type": det.detection_type,
            "severity": det.severity,
            "source_ip": det.source_ip,
            "path": det.path,
            "description": det.description,
            "count": det.count,
            "detected_at": str(det.detected_at),
        })

    # Gather Cloudflare snapshots from last 24h
    cf_snapshots = db.execute(
        select(CloudflareSnapshot).where(
            CloudflareSnapshot.client_id == client.id,
            CloudflareSnapshot.pulled_at >= since,
        )
    ).scalars().all()

    for snap in cf_snapshots:
        events_data.append({
            "type": "cloudflare",
            "snapshot_type": snap.snapshot_type,
            "data": snap.data,
            "period_start": str(snap.period_start),
            "period_end": str(snap.period_end),
        })

    # Skip if no events (no summary needed for quiet days)
    if not events_data:
        logger.info(f"No events for client {client.name} in last 24h, skipping daily summary")
        return

    # Generate summary
    summary_text = generate_daily_summary(events_data, client.name)
    if not summary_text:
        logger.warning(f"Failed to generate daily summary for client {client.name}")
        return

    # Store result
    ai_summary = AiSummary(
        client_id=client.id,
        summary_type="daily",
        content=summary_text,
        model_used=settings.AI_MODEL,
    )
    db.add(ai_summary)
    logger.info(f"Daily AI summary generated for client {client.name}")


@celery_app.task(name="app.monitors.ai_summary.generate_on_demand_summary")
def generate_on_demand_summary(alert_id: int):
    """Generate on-demand summary for a specific alert. Called from API."""
    with get_sync_db() as db:
        alert = db.execute(
            select(Alert).where(Alert.id == alert_id)
        ).scalar_one_or_none()

        if not alert:
            logger.error(f"Alert {alert_id} not found for on-demand summary")
            return

        # Build anomaly_data from alert fields
        anomaly_data = {
            "alert_type": alert.alert_type,
            "severity": alert.severity.value if hasattr(alert.severity, "value") else str(alert.severity),
            "title": alert.title,
            "description": alert.description,
            "technical_data": alert.technical_data,
            "recommended_action": alert.recommended_action,
            "created_at": str(alert.created_at),
        }

        summary_text = generate_anomaly_summary(anomaly_data)
        if not summary_text:
            logger.warning(f"Failed to generate on-demand summary for alert {alert_id}")
            return

        ai_summary = AiSummary(
            client_id=alert.client_id,
            summary_type="on_demand",
            content=summary_text,
            model_used=settings.AI_MODEL,
            alert_id=alert_id,
        )
        db.add(ai_summary)
        logger.info(f"On-demand AI summary generated for alert {alert_id}")
