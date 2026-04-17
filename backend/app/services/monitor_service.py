"""Monitor service: alert deduplication, escalation, auto-resolve, anti-flapping,
per-client interval guards (D-15), and Telegram notification dispatch (ALRT-01).

Per D-01: First failure -> HIGH alert. Escalate to CRITICAL after 10 min continuous downtime.
Per D-02: Auto-resolve when endpoint recovers. Record total downtime duration.
Per D-03: Anti-flapping groups rapid failures (3+ in 10 min window) into single alert with counter.
Per D-04: Only HIGH and CRITICAL severities for simple monitors. No INFO alerts.
Per D-15: Per-client configurable intervals via should_check_client() guard.
Per ALRT-01: Telegram notifications sent to operators on new HIGH/CRITICAL alerts.
"""
import datetime
import logging
from sqlalchemy.orm import Session
from sqlalchemy import select, and_, desc
from app.models.alert import Alert, AlertSeverity, AlertStatus
from app.models.client import Client
from app.models.monitor_result import MonitorResult
from app.models.monitor_config import MonitorConfig
from app.models.operator_settings import OperatorSettings

logger = logging.getLogger(__name__)

ESCALATION_MINUTES = 10  # D-01: escalate HIGH->CRITICAL after 10 min
FLAPPING_WINDOW_MINUTES = 10  # D-03: 10-minute window for anti-flapping
FLAPPING_THRESHOLD = 3  # D-03: 3+ failures in window = flapping

# Default intervals (D-14) -- used when no MonitorConfig exists for client
DEFAULT_UPTIME_INTERVAL_MINUTES = 3
DEFAULT_BLACKLIST_INTERVAL_MINUTES = 60


def should_check_client(db: Session, client_id: int, monitor_type: str) -> bool:
    """Per D-15: Check if enough time has passed since the last check for this client.

    Beat fires at the fastest default interval (3 min uptime, 1h blacklist).
    This guard compares datetime.now() - last_result.checked_at against the
    client's MonitorConfig interval setting, skipping clients checked too recently.

    SSL and domain monitors always return True (they run daily via crontab,
    not subject to per-client interval overrides).
    """
    # SSL and domain: daily checks, no per-client interval override
    if monitor_type in ("ssl", "domain"):
        return True

    # Get per-client config (or use defaults)
    config = get_monitor_config(db, client_id)

    if monitor_type == "uptime":
        interval_minutes = config.uptime_interval_minutes if config else DEFAULT_UPTIME_INTERVAL_MINUTES
    elif monitor_type == "blacklist":
        interval_minutes = config.blacklist_interval_minutes if config else DEFAULT_BLACKLIST_INTERVAL_MINUTES
    else:
        return True  # Unknown monitor type -- allow check

    # Find last check result for this client + monitor_type
    result = db.execute(
        select(MonitorResult.checked_at)
        .where(and_(
            MonitorResult.client_id == client_id,
            MonitorResult.monitor_type == monitor_type,
        ))
        .order_by(desc(MonitorResult.checked_at))
        .limit(1)
    )
    last_checked_at = result.scalar_one_or_none()

    if last_checked_at is None:
        return True  # Never checked -- always allow first check

    now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    elapsed_minutes = (now - last_checked_at).total_seconds() / 60

    if elapsed_minutes < interval_minutes:
        logger.debug(
            f"Skipping {monitor_type} check for client {client_id}: "
            f"last check {elapsed_minutes:.1f}min ago, interval is {interval_minutes}min"
        )
        return False

    return True


def find_active_alert(db: Session, client_id: int, alert_type: str, target: str) -> Alert | None:
    """Find an unresolved alert for the same client/type/target."""
    result = db.execute(
        select(Alert).where(
            and_(
                Alert.client_id == client_id,
                Alert.alert_type == alert_type,
                Alert.status != AlertStatus.RESOLVED,
                Alert.title.contains(target),
            )
        ).order_by(Alert.created_at.desc()).limit(1)
    )
    return result.scalar_one_or_none()


def count_recent_failures(db: Session, client_id: int, monitor_type: str, target: str) -> int:
    """Count failures in the last FLAPPING_WINDOW_MINUTES for anti-flapping check."""
    window_start = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) - datetime.timedelta(minutes=FLAPPING_WINDOW_MINUTES)
    result = db.execute(
        select(MonitorResult).where(
            and_(
                MonitorResult.client_id == client_id,
                MonitorResult.monitor_type == monitor_type,
                MonitorResult.target == target,
                MonitorResult.status.in_(["down", "listed", "critical", "warning"]),
                MonitorResult.checked_at >= window_start,
            )
        )
    )
    return len(result.scalars().all())


def create_or_escalate_alert(
    db: Session,
    client_id: int,
    alert_type: str,
    target: str,
    title: str,
    description: str,
    recommended_action: str,
    technical_data: dict | None = None,
) -> Alert:
    """Create a new HIGH alert or escalate existing to CRITICAL.

    Per D-01: First failure = HIGH. After ESCALATION_MINUTES of continuous downtime = CRITICAL.
    Per D-03: If flapping (3+ failures in 10 min), update existing alert with counter.
    Per ALRT-01: After creating a NEW alert, dispatches Telegram notifications to eligible operators.
    """
    now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    existing = find_active_alert(db, client_id, alert_type, target)

    if existing:
        # Check escalation: if HIGH and older than ESCALATION_MINUTES, escalate to CRITICAL
        age_minutes = (now - existing.created_at).total_seconds() / 60
        if existing.severity == AlertSeverity.HIGH and age_minutes >= ESCALATION_MINUTES:
            existing.severity = AlertSeverity.CRITICAL
            existing.title = title.replace("fora do ar", f"fora do ar ha {int(age_minutes)} minutos")
            existing.description = description
            existing.technical_data = technical_data
            logger.info(f"Escalated alert {existing.id} to CRITICAL after {int(age_minutes)} min")
            # ALRT-01: Send Telegram on escalation to CRITICAL
            _dispatch_telegram(db, client_id, existing)
            # D-06/D-07: Schedule alert email for CRITICAL escalation
            _dispatch_alert_email(db, client_id, existing)
        else:
            # Anti-flapping: update counter in technical_data
            failure_count = count_recent_failures(db, client_id, alert_type.split("_")[0], target)
            if failure_count >= FLAPPING_THRESHOLD:
                td = existing.technical_data or {}
                td["flap_count"] = failure_count
                td["last_failure"] = now.isoformat()
                existing.technical_data = td
                existing.title = f"{target} instavel"
                existing.description = f"{failure_count} quedas nos ultimos {FLAPPING_WINDOW_MINUTES} minutos. Endpoint apresentando instabilidade."
                logger.info(f"Anti-flapping: alert {existing.id} updated with {failure_count} failures")
        return existing

    # New alert: create as HIGH (D-01, D-04)
    alert = Alert(
        client_id=client_id,
        severity=AlertSeverity.HIGH,
        status=AlertStatus.UNREAD,
        alert_type=alert_type,
        title=title,
        description=description,
        recommended_action=recommended_action,
        technical_data=technical_data,
    )
    db.add(alert)
    db.flush()  # Get the alert.id for Telegram
    logger.info(f"Created HIGH alert {alert.id}: {title}")

    # ALRT-01: Send Telegram notification for new HIGH alert
    _dispatch_telegram(db, client_id, alert)
    # D-06/D-07: Schedule alert email if alert is CRITICAL (future-proofs direct CRITICAL creation)
    _dispatch_alert_email(db, client_id, alert)

    return alert


def _dispatch_telegram(db: Session, client_id: int, alert: Alert) -> None:
    """Send Telegram notification to all eligible operators for this alert.

    Per D-12: Only HIGH and CRITICAL trigger Telegram.
    Per D-13: Respects per-client muting via MonitorConfig.telegram_muted.
    Imported lazily to avoid circular imports (telegram_service is in Plan 03).
    """
    try:
        from app.services.telegram_service import send_alert_to_operators
    except ImportError:
        logger.debug("telegram_service not yet available, skipping notification")
        return

    operators = get_operators_for_notification(db, client_id)
    if not operators:
        return

    sent = send_alert_to_operators(
        operators=operators,
        severity=alert.severity.value,
        title=alert.title,
        description=alert.description,
        recommended_action=alert.recommended_action or "",
        alert_id=alert.id,
    )
    if sent > 0:
        logger.info(f"Telegram: sent alert {alert.id} to {sent} operator(s)")


def _dispatch_alert_email(db: Session, client_id: int, alert: Alert) -> None:
    """Schedule alert email delivery with 15-minute incident window per D-06.

    Per D-07: Only CRITICAL severity triggers client email.
    Per D-09: Automatic when email_notifications_enabled=True.
    Uses Celery countdown with task_id dedup: first CRITICAL alert schedules
    a task to run in 15 minutes. The task then collects ALL unnotified CRITICAL
    alerts for that client and sends one grouped email.
    """
    if alert.severity != AlertSeverity.CRITICAL:
        return

    # Check if client has email alerts enabled
    client = db.execute(
        select(Client).where(Client.id == client_id)
    ).scalar_one_or_none()
    if not client or not client.email_notifications_enabled:
        return
    if not client.email:
        logger.debug("No email configured for client %d, skipping alert email", client_id)
        return

    # Schedule email task with 15-minute delay (Celery countdown)
    # task_id dedup: if task already scheduled for this client, Celery rejects duplicate
    try:
        from app.services.alert_email_service import send_grouped_alert_email
        from app.config import settings as app_settings

        send_grouped_alert_email.apply_async(
            args=[client_id],
            countdown=app_settings.ALERT_EMAIL_WINDOW_SECONDS,
            task_id=f"alert-email-{client_id}",
        )
        logger.info("Scheduled alert email for client %d in %ds", client_id, app_settings.ALERT_EMAIL_WINDOW_SECONDS)
    except Exception as e:
        # Fire-and-forget: scheduling failure must not block alert creation
        logger.warning("Failed to schedule alert email for client %d: %s", client_id, e)


def auto_resolve_alerts(
    db: Session,
    client_id: int,
    alert_type: str,
    target: str,
    resolution_detail: str = "",
) -> list[Alert]:
    """Auto-resolve active alerts when the monitored target recovers. Per D-02."""
    now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    result = db.execute(
        select(Alert).where(
            and_(
                Alert.client_id == client_id,
                Alert.alert_type == alert_type,
                Alert.status != AlertStatus.RESOLVED,
                Alert.title.contains(target),
            )
        )
    )
    resolved = []
    for alert in result.scalars().all():
        downtime = now - alert.created_at
        alert.status = AlertStatus.RESOLVED
        alert.resolved_at = now
        td = alert.technical_data or {}
        td["downtime_seconds"] = int(downtime.total_seconds())
        td["resolution"] = resolution_detail or "Auto-resolved: target recovered"
        alert.technical_data = td
        resolved.append(alert)
        logger.info(f"Auto-resolved alert {alert.id} after {downtime}")
    return resolved


def get_monitor_config(db: Session, client_id: int) -> MonitorConfig | None:
    """Get per-client monitor config, or None for defaults."""
    result = db.execute(
        select(MonitorConfig).where(MonitorConfig.client_id == client_id)
    )
    return result.scalar_one_or_none()


def get_operators_for_notification(db: Session, client_id: int) -> list[OperatorSettings]:
    """Get operator settings for Telegram notifications, respecting per-client muting (D-13)."""
    # Check if Telegram is muted for this client
    config = get_monitor_config(db, client_id)
    if config and config.telegram_muted:
        return []

    result = db.execute(
        select(OperatorSettings).where(
            and_(
                OperatorSettings.telegram_enabled == True,
                OperatorSettings.telegram_chat_id.isnot(None),
            )
        )
    )
    return list(result.scalars().all())
