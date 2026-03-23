"""AI summary service using Anthropic Claude API.

AISM-01: Generate on-demand anomaly summaries via Claude Haiku.
AISM-02: Generate daily consolidated summaries via Claude Sonnet.

All summaries in Brazilian Portuguese per UI-SPEC.
"""
import json
import logging

import anthropic

from app.config import settings

logger = logging.getLogger(__name__)


def _get_client() -> anthropic.Anthropic | None:
    """Create Anthropic client if API key is configured."""
    if not settings.ANTHROPIC_API_KEY:
        logger.warning("ANTHROPIC_API_KEY not configured, AI summaries disabled")
        return None
    return anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)


def generate_anomaly_summary(anomaly_data: dict) -> str | None:
    """Generate an on-demand summary for a specific anomaly using Claude Haiku.

    Args:
        anomaly_data: Dict with alert type, source IPs, paths, counts, timestamps.

    Returns:
        Summary text in Brazilian Portuguese, or None on error/no API key.
    """
    client = _get_client()
    if not client:
        return None

    system_prompt = (
        "Voce e um analista de seguranca cibernetica. "
        "Gere um resumo conciso em portugues brasileiro da anomalia detectada. "
        "Inclua: o que aconteceu, o risco potencial, e uma recomendacao de acao. "
        "Mantenha o tom profissional."
    )

    try:
        message = client.messages.create(
            model=settings.ANTHROPIC_MODEL_ON_DEMAND,
            max_tokens=settings.ANTHROPIC_MAX_TOKENS_ON_DEMAND,
            system=system_prompt,
            messages=[
                {
                    "role": "user",
                    "content": json.dumps(anomaly_data, ensure_ascii=False, default=str),
                }
            ],
        )
        return message.content[0].text
    except Exception as e:
        logger.error(f"Failed to generate anomaly summary: {e}")
        return None


def generate_daily_summary(events_data: list[dict], client_name: str) -> str | None:
    """Generate a daily consolidated summary using Claude Sonnet.

    Args:
        events_data: List of security events from last 24 hours.
        client_name: Name of the client for context.

    Returns:
        Executive summary text in Brazilian Portuguese, or None on error/no API key.
    """
    client = _get_client()
    if not client:
        return None

    system_prompt = (
        "Voce e um analista de seguranca cibernetica gerando um resumo executivo diario "
        "para o operador. Resuma em portugues brasileiro os eventos de seguranca das "
        "ultimas 24 horas. Organize por: visao geral, eventos criticos, tendencias, "
        "e recomendacoes. Use tom profissional e objetivo."
    )

    user_message = (
        f"Cliente: {client_name}\n"
        f"Eventos das ultimas 24h:\n"
        f"{json.dumps(events_data, indent=2, ensure_ascii=False, default=str)}"
    )

    try:
        message = client.messages.create(
            model=settings.ANTHROPIC_MODEL_DAILY,
            max_tokens=settings.ANTHROPIC_MAX_TOKENS_DAILY,
            system=system_prompt,
            messages=[
                {"role": "user", "content": user_message}
            ],
        )
        return message.content[0].text
    except Exception as e:
        logger.error(f"Failed to generate daily summary: {e}")
        return None
