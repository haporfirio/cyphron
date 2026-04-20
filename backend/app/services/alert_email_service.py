"""Alert email service: grouped incident emails with AI-reformulated recommendations.

Per D-06: Groups CRITICAL alerts by 15-minute incident window.
Per D-07: Only CRITICAL severity triggers client email.
Per D-09: Automatic send when email_notifications_enabled=True; operator receives CC.
Per D-10: Email communicates detection, not remediation.
Per D-12: Reuses recommended_action from alerts as AI input.
Per D-13: Dedicated system prompt for formal Portuguese email generation.
Per D-14: Uses meta-llama/llama-3.1-8b-instruct for cost efficiency.
"""
import asyncio
import logging
import threading
from datetime import datetime, timedelta, timezone

from google import genai
from sqlalchemy import select, and_
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.celery_app import celery_app
from app.config import settings
from app.database_sync import get_sync_db
from app.models.alert import Alert, AlertSeverity
from app.models.alert_email_cooldown import AlertEmailCooldown
from app.models.client import Client

# Per-(client, alert_type) email cooldown. After a grouped email goes out
# for a given alert_type on a given client, any new CRITICAL alert of that
# same type for that client is silenced here for this many hours. Chosen
# to match one business-day-ish so operators still see the problem when
# it comes back the next morning, but the client's inbox doesn't take
# hourly hits from flapping incidents.
ALERT_EMAIL_COOLDOWN_HOURS = 6

logger = logging.getLogger(__name__)

# Alert type labels in natural language per D-11 (no security jargon)
ALERT_TYPE_LABELS = {
    "uptime_down": "Indisponibilidade do sistema",
    "ssl_expired": "Certificado de seguranca expirado",
    "ssl_expiring": "Certificado de seguranca proximo do vencimento",
    "domain_expired": "Registro de dominio expirado",
    "domain_expiring": "Registro de dominio proximo do vencimento",
    "blacklist_listed": "Endereco IP em lista de bloqueio",
    "cve_critical": "Vulnerabilidade critica identificada",
    "cve_high": "Vulnerabilidade de alto risco identificada",
    "log_attack": "Tentativas de acesso nao autorizado detectadas",
    "log_anomaly": "Comportamento anomalo detectado no trafego",
    "rate_spike": "Pico incomum de acessos detectado",
    "brute_force": "Tentativas repetidas de acesso detectadas",
    "cloudflare_ddos": "Ataque de sobrecarga detectado",
}


def _get_alert_type_label(alert_type: str) -> str:
    """Convert technical alert_type to client-friendly label per D-11."""
    return ALERT_TYPE_LABELS.get(alert_type, "Alerta de seguranca")


_gemini_client: genai.Client | None = None


def _get_gemini_client() -> genai.Client | None:
    """Create Gemini client for email AI reformulation."""
    global _gemini_client
    if _gemini_client is not None:
        return _gemini_client
    if not settings.GEMINI_API_KEY:
        return None
    _gemini_client = genai.Client(api_key=settings.GEMINI_API_KEY)
    return _gemini_client


def _reformulate_recommendations(alerts: list, client_name: str) -> str:
    """Reformulate alert recommended_actions into client-friendly language per D-12/D-13/D-14.

    Uses lightweight Llama model via OpenRouter. Falls back to joining raw
    recommended_actions if AI is unavailable.
    """
    actions = [a.recommended_action for a in alerts if a.recommended_action]
    if not actions:
        return ""

    gemini = _get_gemini_client()
    if not gemini:
        # Fallback: join raw recommendations
        return " ".join(actions)

    # D-13: Dedicated prompt for formal Portuguese
    prompt = (
        "Voce e um especialista em ciberseguranca que se comunica com gestores "
        "de PMEs brasileiros. Sempre responda em portugues formal e acessivel, "
        "sem jargao tecnico, de forma concisa.\n\n"
        f"O cliente {client_name} recebeu os seguintes alertas de seguranca:\n\n"
        + "\n".join(f"- {a}" for a in actions)
        + "\n\nReformule essas recomendacoes em um unico paragrafo formal e acessivel "
        "para um gestor de PME sem background tecnico. Maximo 3 frases."
    )

    try:
        response = gemini.models.generate_content(
            model=settings.AI_ALERT_EMAIL_MODEL,
            contents=prompt,
        )
        result = response.text
        return result or " ".join(actions)
    except Exception as e:
        logger.warning("AI reformulation failed for client %s: %s", client_name, e)
        # Pitfall 4: Always fallback to raw recommendations
        return " ".join(actions)


def _run_async_email(coro):
    """Run async email coroutine from sync Celery context.

    Same pattern as report_generator.py: asyncio.run() with thread fallback.
    """
    try:
        return asyncio.run(coro)
    except RuntimeError:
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


@celery_app.task(name="app.services.alert_email_service.send_grouped_alert_email")
def send_grouped_alert_email(client_id: int):
    """Celery task: collect unnotified CRITICAL alerts and send grouped email.

    Called with 15-minute countdown (D-06). At execution time, collects ALL
    unnotified CRITICAL alerts for this client, reformulates recommendations
    with AI, and sends one email. Marks alerts as notified.
    """
    with get_sync_db() as db:
        client = db.execute(
            select(Client).where(Client.id == client_id)
        ).scalar_one_or_none()

        if not client:
            logger.warning("Client %d not found for alert email", client_id)
            return

        if not client.email_notifications_enabled:
            logger.info("Alert email disabled for client %s", client.name)
            return

        if not client.email:
            logger.warning("No email configured for client %s", client.name)
            return

        # Collect unnotified CRITICAL alerts (created in last 30 min to be safe)
        cutoff = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(minutes=30)
        alerts = db.execute(
            select(Alert).where(
                and_(
                    Alert.client_id == client_id,
                    Alert.severity == AlertSeverity.CRITICAL,
                    Alert.created_at >= cutoff,
                )
            ).order_by(Alert.created_at.desc())
        ).scalars().all()

        if not alerts:
            logger.info("No unnotified CRITICAL alerts for client %s", client.name)
            return

        # Filter out alert types that are still within their per-type cooldown
        # window. Without this, a recurring problem (uptime_down, brute_force)
        # that flaps in and out of resolved state spams the client's inbox
        # every 15 minutes — the Celery task-id dedup only protects a single
        # scheduling window, not the sequence of new CRITICAL alerts that
        # arrive after each auto-resolve.
        cooldown_cutoff = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(
            hours=ALERT_EMAIL_COOLDOWN_HOURS
        )
        muted_types = {
            row.alert_type
            for row in db.execute(
                select(AlertEmailCooldown).where(
                    and_(
                        AlertEmailCooldown.client_id == client_id,
                        AlertEmailCooldown.last_sent_at >= cooldown_cutoff,
                    )
                )
            ).scalars().all()
        }
        if muted_types:
            before = len(alerts)
            alerts = [a for a in alerts if a.alert_type not in muted_types]
            suppressed = before - len(alerts)
            if suppressed:
                logger.info(
                    "Alert email: suppressed %d alert(s) for client %s under cooldown (types=%s)",
                    suppressed, client.name, ",".join(sorted(muted_types)),
                )

        if not alerts:
            logger.info(
                "All CRITICAL alerts for client %s are in cooldown window, skipping email",
                client.name,
            )
            return

        # Build alert list for template
        alert_list = []
        for alert in alerts:
            alert_list.append({
                "type_label": _get_alert_type_label(alert.alert_type),
                "severity": "Crítico",
                "description": alert.description,
            })

        # AI reformulation (D-12/D-14)
        recommendation = _reformulate_recommendations(alerts, client.name)

        # Build recipients per D-09: client + operator CC
        recipients = [client.email]
        operator_email = getattr(settings, "OPERATOR_EMAIL", None) or settings.SMTP_FROM
        cc = [operator_email] if operator_email else []

        # Send email
        email_sent = False
        try:
            from app.utils.email import send_alert_email

            _run_async_email(send_alert_email(
                recipients=recipients,
                cc=cc,
                client_name=client.name,
                alerts=alert_list,
                recommendation=recommendation,
            ))
            email_sent = True
            logger.info(
                "Grouped alert email sent for client %s: %d alerts",
                client.name, len(alerts),
            )
        except Exception as e:
            # Pitfall 3: Email failure must not block alert processing
            logger.error(
                "Failed to send alert email for client %s: %s",
                client.name, e,
            )

        # Upsert cooldown rows only when the send actually succeeded. If the
        # SMTP call failed we do NOT start a cooldown, otherwise a transient
        # provider outage would silence the client for 6 hours with no email
        # ever delivered.
        if email_sent:
            now = datetime.now(timezone.utc).replace(tzinfo=None)
            sent_types = {a.alert_type for a in alerts}
            for alert_type in sent_types:
                stmt = (
                    pg_insert(AlertEmailCooldown)
                    .values(
                        client_id=client_id,
                        alert_type=alert_type,
                        last_sent_at=now,
                    )
                    .on_conflict_do_update(
                        index_elements=["client_id", "alert_type"],
                        set_={"last_sent_at": now},
                    )
                )
                db.execute(stmt)
            db.commit()
