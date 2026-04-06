"""Log analyzer — Celery tasks for log analysis, rate spike, brute force, geo anomaly, and log purge.

LOGS-01: Process stored logs through attack detection pipeline.
LOGS-02: Rate spike detection compares 5-min volume against 7-day baseline.
LOGS-03: Geo anomaly detection via GeoIP lookup against expected_countries.
LOGS-05: Daily purge deletes raw access_logs older than LOG_RETENTION_DAYS (90 days).

Per D-07/D-10: Severity mapping for detection types.
Per D-08: Baseline learning period — skip rate spike if < 7 days of data.
Per D-19: HIGH/CRITICAL alerts dispatch on-demand AI summary generation.
"""

import datetime
import logging
from collections import defaultdict

from sqlalchemy import select, and_, func

from app.celery_app import celery_app
from app.config import settings
from app.database_sync import get_sync_db
from app.models.access_log import AccessLog
from app.models.client import Client
from app.models.log_detection import LogDetection
from app.models.monitor_config import MonitorConfig
from app.services.attack_detector import analyze_log_entry, detect_brute_force, detect_geo_anomaly
from app.services.geoip_service import lookup_country
from app.services.monitor_service import create_or_escalate_alert

logger = logging.getLogger(__name__)

# Severity mapping per D-07/D-10
DETECTION_SEVERITY = {
    "sqli": "high",
    "xss": "high",
    "traversal": "high",
    "ssrf": "high",
    "brute_force": "critical",
    "rate_spike": "info",
    "geo_anomaly": "info",
    "malicious_ua": "info",
}


def _get_log_analysis_clients(db):
    """Get all clients with log_analysis_enabled (or no config, defaults to True)."""
    result = db.execute(select(Client))
    clients = list(result.scalars().unique().all())

    enabled = []
    for client in clients:
        config = db.execute(
            select(MonitorConfig).where(MonitorConfig.client_id == client.id)
        )
        mc = config.scalar_one_or_none()
        # Default is enabled if no config exists
        if mc is None or mc.log_analysis_enabled:
            enabled.append(client)
    return enabled


def _dispatch_ai_summary(alert):
    """Dispatch on-demand AI summary for HIGH/CRITICAL alerts (per D-19)."""
    if alert and alert.severity.value in ("high", "critical"):
        try:
            from app.monitors.ai_summary import generate_on_demand_summary
            generate_on_demand_summary.delay(alert.id)
            logger.info(f"Dispatched AI summary for alert {alert.id}")
        except ImportError:
            logger.debug("ai_summary module not yet available, skipping AI summary dispatch")


@celery_app.task(name="app.monitors.log_analyzer.process_client_logs")
def process_client_logs(client_id: int):
    """Process recently ingested logs for a client through the detection pipeline.

    Dispatched by the ingest endpoint after storing raw logs.
    """
    with get_sync_db() as db:
        # Get client for expected_countries
        client = db.execute(
            select(Client).where(Client.id == client_id)
        ).scalar_one_or_none()
        if not client:
            logger.warning(f"Client {client_id} not found, skipping log analysis")
            return

        # Fetch logs from last 5 minutes
        since = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) - datetime.timedelta(
            minutes=settings.RATE_SPIKE_WINDOW_MINUTES
        )
        result = db.execute(
            select(AccessLog)
            .where(
                and_(
                    AccessLog.client_id == client_id,
                    AccessLog.ingested_at >= since,
                )
            )
            .order_by(AccessLog.ingested_at.asc())
            .limit(10000)
        )
        logs = list(result.scalars().all())

        if not logs:
            return

        # Collect all detections, keyed by (type, source_ip) for aggregation
        aggregated = defaultdict(list)

        for log in logs:
            entry = {
                "remote_addr": log.source_ip,
                "method": log.method,
                "path": log.path,
                "status": log.status_code,
                "user_agent": log.user_agent or "",
                "country_code": log.country_code,
            }

            # Per-entry attack detection (sqli, xss, traversal, ssrf, malicious_ua)
            detections = analyze_log_entry(entry, {})
            for det in detections:
                key = (det["type"], det["source_ip"])
                aggregated[key].append(det)

            # GeoIP enrichment
            if not log.country_code:
                country = lookup_country(log.source_ip)
                if country:
                    log.country_code = country
                    entry["country_code"] = country

            # Geo anomaly detection
            if client.expected_countries:
                geo_det = detect_geo_anomaly(
                    entry, {"expected_countries": client.expected_countries}
                )
                if geo_det:
                    key = (geo_det["type"], geo_det["source_ip"])
                    aggregated[key].append(geo_det)

        # Insert aggregated detections and create alerts
        for (det_type, source_ip), detections in aggregated.items():
            sample = detections[0]
            severity = DETECTION_SEVERITY.get(det_type, "info")

            detection = LogDetection(
                client_id=client_id,
                detection_type=det_type,
                severity=severity,
                source_ip=source_ip,
                path=sample.get("path", ""),
                description=sample.get("description", ""),
                matched_pattern=sample.get("matched_pattern", ""),
                count=len(detections),
                details={"sample_paths": [d.get("path", "") for d in detections[:5]]},
            )
            db.add(detection)

            # Create alert for HIGH/CRITICAL detections
            if severity in ("high", "critical"):
                alert = create_or_escalate_alert(
                    db,
                    client_id=client_id,
                    alert_type=det_type,
                    target=source_ip,
                    title=f"Ataque detectado: {det_type} de {source_ip}",
                    description=f"{len(detections)} ocorrencia(s) de {det_type} detectada(s) do IP {source_ip}. {sample.get('description', '')}",
                    recommended_action=f"Investigar atividade do IP {source_ip} e considerar bloqueio.",
                    technical_data={
                        "detection_type": det_type,
                        "source_ip": source_ip,
                        "count": len(detections),
                        "sample_path": sample.get("path", ""),
                    },
                )
                # D-19: Dispatch AI summary for HIGH/CRITICAL
                _dispatch_ai_summary(alert)

        logger.info(f"Processed {len(logs)} logs for client {client_id}, found {len(aggregated)} detection groups")


@celery_app.task(name="app.monitors.log_analyzer.check_rate_spikes")
def check_rate_spikes():
    """Periodic task: check for rate spikes (every 5 min via Beat).

    Compares current 5-min volume against 7-day baseline average.
    LOGS-02: Rate spike detection.
    D-08: Skip clients with < 7 days of data (baseline learning).
    """
    with get_sync_db() as db:
        clients = _get_log_analysis_clients(db)
        now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
        window_start = now - datetime.timedelta(minutes=settings.RATE_SPIKE_WINDOW_MINUTES)

        for client in clients:
            try:
                # Count logs in last 5 minutes
                current_count = db.execute(
                    select(func.count(AccessLog.id)).where(
                        and_(
                            AccessLog.client_id == client.id,
                            AccessLog.ingested_at >= window_start,
                            AccessLog.ingested_at <= now,
                        )
                    )
                ).scalar_one() or 0

                if current_count == 0:
                    continue

                # Check if client has enough history (D-08: 7-day baseline learning)
                baseline_cutoff = now - datetime.timedelta(days=settings.BASELINE_LEARNING_DAYS)
                earliest_log = db.execute(
                    select(func.min(AccessLog.ingested_at)).where(
                        AccessLog.client_id == client.id
                    )
                ).scalar_one()

                if earliest_log is None or earliest_log > baseline_cutoff:
                    logger.debug(f"Client {client.id}: insufficient history for rate spike baseline, skipping")
                    continue

                # Calculate baseline: avg 5-min volume over 7 days
                total_logs_in_baseline = db.execute(
                    select(func.count(AccessLog.id)).where(
                        and_(
                            AccessLog.client_id == client.id,
                            AccessLog.ingested_at >= baseline_cutoff,
                            AccessLog.ingested_at < window_start,
                        )
                    )
                ).scalar_one() or 0

                baseline_duration_minutes = (window_start - baseline_cutoff).total_seconds() / 60
                windows_in_baseline = baseline_duration_minutes / settings.RATE_SPIKE_WINDOW_MINUTES
                baseline_avg = total_logs_in_baseline / windows_in_baseline if windows_in_baseline > 0 else 0

                if baseline_avg > 0 and current_count > baseline_avg * settings.RATE_SPIKE_MULTIPLIER:
                    # Rate spike detected
                    detection = LogDetection(
                        client_id=client.id,
                        detection_type="rate_spike",
                        severity="info",
                        description=f"Pico de trafego: {current_count} requisicoes em 5min (baseline: {baseline_avg:.1f})",
                        count=current_count,
                        details={
                            "current_volume": current_count,
                            "baseline_avg": round(baseline_avg, 2),
                            "multiplier": round(current_count / baseline_avg, 2),
                        },
                    )
                    db.add(detection)

                    create_or_escalate_alert(
                        db,
                        client_id=client.id,
                        alert_type="rate_spike",
                        target=f"client-{client.id}",
                        title=f"Pico de trafego detectado para {client.name}",
                        description=f"{current_count} requisicoes nos ultimos 5 minutos (media baseline: {baseline_avg:.1f}). Fator: {current_count / baseline_avg:.1f}x.",
                        recommended_action="Verificar se ha ataque DDoS ou evento legítimo de trafego.",
                        technical_data={
                            "current_volume": current_count,
                            "baseline_avg": round(baseline_avg, 2),
                            "multiplier": round(current_count / baseline_avg, 2),
                        },
                    )
                    logger.info(f"Rate spike for client {client.id}: {current_count} vs baseline {baseline_avg:.1f}")
            except Exception as e:
                logger.error("Monitor rate_spike failed for client %d: %s", client.id, e)
                continue


@celery_app.task(name="app.monitors.log_analyzer.check_brute_force")
def check_brute_force():
    """Periodic task: check for brute force attempts (every 5 min via Beat).

    Queries 401/403 responses, groups by IP, alerts when threshold exceeded.
    Per D-07: Brute force alerts are CRITICAL severity.
    Per D-19: Dispatch AI summary for CRITICAL alerts.
    """
    with get_sync_db() as db:
        clients = _get_log_analysis_clients(db)
        now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
        window_start = now - datetime.timedelta(minutes=settings.BRUTE_FORCE_WINDOW_MINUTES)

        for client in clients:
            try:
                # Get failed auth entries (401/403)
                result = db.execute(
                    select(AccessLog).where(
                        and_(
                            AccessLog.client_id == client.id,
                            AccessLog.status_code.in_([401, 403]),
                            AccessLog.ingested_at >= window_start,
                        )
                    )
                )
                failed_logs = list(result.scalars().all())

                if not failed_logs:
                    continue

                # Group by source_ip
                by_ip = defaultdict(list)
                for log in failed_logs:
                    by_ip[log.source_ip].append({
                        "remote_addr": log.source_ip,
                        "method": log.method,
                        "path": log.path,
                        "status": log.status_code,
                    })

                for ip, entries in by_ip.items():
                    if len(entries) < settings.BRUTE_FORCE_THRESHOLD:
                        continue

                    det = detect_brute_force(entries, {"threshold": settings.BRUTE_FORCE_THRESHOLD})
                    if det is None:
                        continue

                    detection = LogDetection(
                        client_id=client.id,
                        detection_type="brute_force",
                        severity="critical",
                        source_ip=ip,
                        description=det["description"],
                        matched_pattern=det["matched_pattern"],
                        count=len(entries),
                        details={"failed_paths": list(set(e["path"] for e in entries[:20]))},
                    )
                    db.add(detection)

                    alert = create_or_escalate_alert(
                        db,
                        client_id=client.id,
                        alert_type="brute_force",
                        target=ip,
                        title=f"Ataque de forca bruta detectado de {ip}",
                        description=f"{len(entries)} tentativas de autenticacao falharam do IP {ip} nos ultimos {settings.BRUTE_FORCE_WINDOW_MINUTES} minutos.",
                        recommended_action=f"Bloquear IP {ip} no firewall/WAF e verificar contas alvo.",
                        technical_data={
                            "source_ip": ip,
                            "attempt_count": len(entries),
                            "window_minutes": settings.BRUTE_FORCE_WINDOW_MINUTES,
                        },
                    )
                    # D-19: Brute force is CRITICAL, dispatch AI summary
                    _dispatch_ai_summary(alert)

                    logger.info(f"Brute force from {ip}: {len(entries)} attempts for client {client.id}")
            except Exception as e:
                logger.error("Monitor brute_force failed for client %d: %s", client.id, e)
                continue


@celery_app.task(name="app.monitors.log_analyzer.purge_old_logs")
def purge_old_logs():
    """Periodic task: daily purge of raw access_logs older than LOG_RETENTION_DAYS (D-04).

    Only raw logs are purged. LogDetection records, alerts, and AI summaries are NOT purged.
    """
    from app.repositories.log_repo import LogRepository

    with get_sync_db() as db:
        cutoff = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) - datetime.timedelta(
            days=settings.LOG_RETENTION_DAYS
        )
        clients = _get_log_analysis_clients(db)
        total_purged = 0

        for client in clients:
            try:
                count = LogRepository.delete_old_logs(db, client.id, cutoff)
                if count > 0:
                    logger.info(f"Purged {count} old logs for client {client.id}")
                    total_purged += count
            except Exception as e:
                logger.error("Monitor purge_old_logs failed for client %d: %s", client.id, e)
                continue

        logger.info(f"Log purge complete: {total_purged} records deleted (cutoff: {cutoff})")
