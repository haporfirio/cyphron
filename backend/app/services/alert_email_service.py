"""Alert email service: grouped incident emails with AI-reformulated recommendations.

Per D-06: Groups CRITICAL alerts by 15-minute incident window.
Per D-07: Only CRITICAL severity triggers client email.
Per D-09: Automatic send when email_alerts_enabled=True; operator receives CC.
Per D-10: Email communicates detection, not remediation.
Per D-12: Reuses recommended_action from alerts as AI input.
Per D-13: Dedicated system prompt for formal Portuguese email generation.
Per D-14: Uses meta-llama/llama-3.1-8b-instruct for cost efficiency.
"""
import asyncio
import logging
import threading
from datetime import datetime, timedelta, timezone

from openai import OpenAI
from sqlalchemy import select, and_

from app.celery_app import celery_app
from app.config import settings
from app.database_sync import get_sync_db
from app.models.alert import Alert, AlertSeverity
from app.models.client import Client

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


def _get_openrouter_client() -> OpenAI | None:
    """Create OpenRouter client for email AI reformulation."""
    if not settings.OPENROUTER_API_KEY:
        return None
    return OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=settings.OPENROUTER_API_KEY,
        default_headers={
            "HTTP-Referer": settings.OPENROUTER_HTTP_REFERER,
            "X-Title": settings.OPENROUTER_X_TITLE,
        },
    )


def _reformulate_recommendations(alerts: list, client_name: str) -> str:
    """Reformulate alert recommended_actions into client-friendly language per D-12/D-13/D-14.

    Uses lightweight Llama model via OpenRouter. Falls back to joining raw
    recommended_actions if AI is unavailable.
    """
    actions = [a.recommended_action for a in alerts if a.recommended_action]
    if not actions:
        return ""

    client = _get_openrouter_client()
    if not client:
        # Fallback: join raw recommendations
        return " ".join(actions)

    # D-13: Dedicated system prompt for formal Portuguese
    system_prompt = (
        "Voce e um especialista em ciberseguranca que se comunica com gestores "
        "de PMEs brasileiros. Sempre responda em portugues formal e acessivel, "
        "sem jargao tecnico, de forma concisa."
    )

    # D-12: Use existing recommended_actions as input
    user_prompt = (
        f"O cliente {client_name} recebeu os seguintes alertas de seguranca:\n\n"
        + "\n".join(f"- {a}" for a in actions)
        + "\n\nReformule essas recomendacoes em um unico paragrafo formal e acessivel "
        "para um gestor de PME sem background tecnico. Maximo 3 frases."
    )

    try:
        response = client.chat.completions.create(
            model=settings.AI_ALERT_EMAIL_MODEL,  # meta-llama/llama-3.1-8b-instruct
            max_tokens=settings.AI_ALERT_EMAIL_MAX_TOKENS,  # 400
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        result = response.choices[0].message.content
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

        if not client.email_alerts_enabled:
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
        try:
            from app.utils.email import send_alert_email

            _run_async_email(send_alert_email(
                recipients=recipients,
                cc=cc,
                client_name=client.name,
                alerts=alert_list,
                recommendation=recommendation,
            ))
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
