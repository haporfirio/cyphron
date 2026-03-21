"""Telegram notification service. Per ALRT-01, D-10 through D-13.

Sends individual DMs to operators (not group/channel).
Only HIGH and CRITICAL trigger Telegram (D-12).
Per-client muting via MonitorConfig.telegram_muted (D-13).
"""
import logging

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

TELEGRAM_API_URL = "https://api.telegram.org/bot{token}/sendMessage"

SEVERITY_EMOJI = {
    "high": "\u26a0\ufe0f",
    "critical": "\U0001f534",
}


def format_telegram_message(
    severity: str,
    title: str,
    description: str,
    recommended_action: str,
    alert_id: int | None = None,
) -> str:
    """Format alert as Telegram message per D-11 template."""
    emoji = SEVERITY_EMOJI.get(severity, "\u26a0\ufe0f")
    dashboard_link = ""
    if alert_id and settings.FRONTEND_URL:
        dashboard_link = f"\n\n[Ver no Dashboard]({settings.FRONTEND_URL}/alertas/{alert_id})"

    return (
        f"{emoji} *{title}*\n\n"
        f"{description}\n\n"
        f"*Acao:* {recommended_action}"
        f"{dashboard_link}"
    )


def send_telegram_message(chat_id: str, text: str) -> bool:
    """Send a Telegram message. Returns True on success."""
    token = settings.TELEGRAM_BOT_TOKEN
    if not token:
        logger.debug("TELEGRAM_BOT_TOKEN not configured, skipping")
        return False

    url = TELEGRAM_API_URL.format(token=token)
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "Markdown",
        "disable_web_page_preview": True,
    }

    try:
        response = httpx.post(url, json=payload, timeout=10.0)
        response.raise_for_status()
        return True
    except httpx.HTTPError as e:
        logger.error(f"Telegram send failed for chat_id {chat_id}: {e}")
        return False


def send_alert_to_operators(
    operators: list,
    severity: str,
    title: str,
    description: str,
    recommended_action: str,
    alert_id: int | None = None,
) -> int:
    """Send alert to all eligible operators. Returns count of successful sends.
    Per D-12: only called for HIGH and CRITICAL alerts."""
    if severity not in ("high", "critical"):
        return 0

    text = format_telegram_message(severity, title, description, recommended_action, alert_id)
    sent = 0
    for op in operators:
        if op.telegram_chat_id and op.telegram_enabled:
            if send_telegram_message(op.telegram_chat_id, text):
                sent += 1
    return sent
