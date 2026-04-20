"""AI summary monitor: daily consolidated summaries and on-demand alert summaries.

AISM-01: On-demand anomaly summary via Gemini API.
AISM-02: Daily consolidated summary via Gemini API at 06:00 UTC.
D-18/D-19: AI summary generation tasks.
Phase 14 D-06/D-07/D-09: Monthly security advisor (beat + manual trigger).
"""
import logging
import time
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.celery_app import celery_app
from app.config import settings
from app.database_sync import get_sync_db
from app.models.ai_summary import AiSummary
from app.models.alert import Alert
from app.models.client import Client
from app.models.cloudflare_snapshot import CloudflareSnapshot
from app.models.cve_finding import CveFinding
from app.models.log_detection import LogDetection
from app.models.security_score import SecurityScore
from app.monitors.base import get_all_clients_with_relations
from app.services.ai_summary_service import (
    generate_anomaly_summary,
    generate_daily_summary,
    generate_monthly_advisor,
)

logger = logging.getLogger(__name__)


@celery_app.task(name="app.monitors.ai_summary.generate_daily_summaries")
def generate_daily_summaries():
    """Generate daily consolidated summary for each client. Runs at 06:00 UTC."""
    with get_sync_db() as db:
        clients = get_all_clients_with_relations(db)
        for client in clients:
            _generate_client_daily_summary(db, client)


def _collect_client_daily_events(db, client) -> list[dict]:
    """Gather alerts, log detections and CF snapshots from the last 24h for a client."""
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    since = now - timedelta(hours=24)

    events_data: list[dict] = []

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

    return events_data


def _baseline_initial_summary(client_name: str) -> str:
    """Baseline text used on the first post-activation summary when no events
    have been recorded yet. Avoids a Gemini call so fresh clients are never
    blocked by API quota or cost — the content is deterministic."""
    return (
        f"Visao Geral: Monitoramento do ambiente de {client_name} iniciado com sucesso. "
        "Os verificadores de uptime, SSL, DNS, blacklist e CVE ja estao ativos e "
        "executaram uma rodada inicial sem detectar incidentes.\n\n"
        "Eventos Criticos: Nenhum evento critico registrado nas primeiras horas de monitoramento.\n\n"
        "Tendencias: Ainda nao ha historico suficiente para identificar tendencias. "
        "O primeiro resumo completo sera gerado automaticamente no ciclo diario (06:00 UTC).\n\n"
        "Recomendacoes: Acompanhe o painel Visao Geral para conferir o score inicial e "
        "revise a aba Configuracoes para garantir que os canais de alerta por e-mail "
        "estejam habilitados conforme sua preferencia."
    )


def _generate_client_daily_summary(db, client):
    """Gather last 24h events and generate daily summary for one client."""
    events_data = _collect_client_daily_events(db, client)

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


@celery_app.task(name="app.monitors.ai_summary.generate_initial_daily_summary_for_client")
def generate_initial_daily_summary_for_client(client_id: int):
    """Generate a first-day daily summary shortly after client activation.

    Scheduled via apply_async(countdown=900) from the activate endpoint so
    newly onboarded clients see an AI summary in the Resumos AI page within
    ~15 minutes instead of waiting up to 24h for the 06:00 UTC beat run.

    Unlike the beat task, this path always emits a row — if no events were
    collected by the initial scans (healthy fresh client), a deterministic
    baseline text is stored so the page is never empty on day 1.
    """
    with get_sync_db() as db:
        client = db.execute(
            select(Client).where(Client.id == client_id)
        ).scalar_one_or_none()
        if not client:
            logger.warning(
                f"Initial daily summary: client {client_id} not found"
            )
            return

        events_data = _collect_client_daily_events(db, client)

        if events_data:
            summary_text = generate_daily_summary(events_data, client.name)
            if not summary_text:
                logger.warning(
                    f"Initial daily summary: Gemini failed for client {client.name}, "
                    "falling back to baseline text"
                )
                summary_text = _baseline_initial_summary(client.name)
        else:
            summary_text = _baseline_initial_summary(client.name)

        ai_summary = AiSummary(
            client_id=client.id,
            summary_type="daily",
            content=summary_text,
            model_used=settings.AI_MODEL,
        )
        db.add(ai_summary)
        logger.info(
            f"Initial daily AI summary generated for client {client.name}"
        )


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


@celery_app.task(name="app.monitors.ai_summary.generate_monthly_advisors")
def generate_monthly_advisors():
    """Beat task — generates Monthly Advisor for all clients (day 1, 07:00 UTC).

    Phase 14 D-06/D-09. Rate-limited with a 2s pause between clients to respect
    Gemini quota. Per-client failures are logged and swallowed so one bad
    client cannot block the rest of the run.
    """
    logger.info("Monthly advisors run started")
    with get_sync_db() as db:
        clients = db.execute(select(Client)).scalars().all()
        total = len(clients)
        for idx, client in enumerate(clients):
            try:
                _generate_client_monthly_advisor(db, client)
            except Exception as e:
                logger.error(
                    f"Monthly advisor failed for client {client.id} ({client.name}): {e}"
                )
                continue
            finally:
                if idx < total - 1:
                    time.sleep(2)  # Gemini quota throttle between clients
    logger.info(f"Monthly advisors run completed for {total} clients")


@celery_app.task(name="app.monitors.ai_summary.generate_monthly_advisor_for_client")
def generate_monthly_advisor_for_client(client_id: int):
    """Single-client trigger for admin 'Gerar advisor' button (Phase 14 D-07).

    Called via .delay() from POST /api/admin/clients/{id}/generate-advisor.
    LGPD note: the admin endpoint dispatches this task but NEVER reads the
    generated content — the advisor is written straight to AiSummary and is
    only visible to the authenticated client on /dashboard/resumos-ai.
    """
    with get_sync_db() as db:
        client = db.execute(
            select(Client).where(Client.id == client_id)
        ).scalar_one_or_none()
        if not client:
            logger.warning(
                f"Monthly advisor trigger: client {client_id} not found"
            )
            return
        try:
            _generate_client_monthly_advisor(db, client)
        except Exception as e:
            logger.error(
                f"Manual monthly advisor failed for client {client_id}: {e}"
            )


def _generate_client_monthly_advisor(db, client):
    """Gather 30-day events, call Gemini with JSON schema, store as monthly_advisor.

    Called by both the beat task (loop over all clients) and the manual
    trigger. Writes an AiSummary row with summary_type='monthly_advisor'
    and the JSON-serialized MonthlyAdvisorContent as content.
    """
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    since = now - timedelta(days=30)

    # Collect 30-day events (keep lean — Gemini token budget)
    alerts = db.execute(
        select(Alert)
        .where(Alert.client_id == client.id, Alert.created_at >= since)
        .limit(50)
    ).scalars().all()

    cves = db.execute(
        select(CveFinding).where(CveFinding.client_id == client.id).limit(30)
    ).scalars().all()

    score_trend = db.execute(
        select(SecurityScore)
        .where(
            SecurityScore.client_id == client.id,
            SecurityScore.calculated_at >= since,
        )
        .order_by(SecurityScore.calculated_at)
    ).scalars().all()

    score_delta = 0
    if len(score_trend) >= 2:
        score_delta = score_trend[-1].total - score_trend[0].total

    events_data = {
        "alerts": [
            {
                "severity": a.severity.value if hasattr(a.severity, "value") else str(a.severity),
                "title": a.title,
                "description": a.description,
                "created_at": str(a.created_at),
            }
            for a in alerts
        ],
        "cve_findings": [
            {
                "cve_id": c.cve_id,
                "severity": c.cvss_severity,
                "score": c.cvss_score,
            }
            for c in cves
        ],
        "score_trend": [
            {"score": s.total, "at": str(s.calculated_at)} for s in score_trend
        ],
        "score_delta": score_delta,
    }

    advisor = generate_monthly_advisor(client.name, events_data)
    if not advisor:
        logger.warning(
            f"Monthly advisor generation returned None for client {client.name}"
        )
        return

    ai_summary = AiSummary(
        client_id=client.id,
        summary_type="monthly_advisor",
        content=advisor.model_dump_json(),
        model_used=settings.AI_MODEL,
    )
    db.add(ai_summary)
    logger.info(f"Monthly advisor generated for client {client.name}")
