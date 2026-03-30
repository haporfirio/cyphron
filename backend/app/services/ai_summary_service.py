"""AI summary service using OpenRouter API (OpenAI-compatible).

AISM-01: Generate on-demand anomaly summaries.
AISM-02: Generate daily consolidated summaries.

All summaries in Brazilian Portuguese per UI-SPEC.
"""
import json
import logging

from openai import OpenAI

from app.config import settings

logger = logging.getLogger(__name__)


def _get_client() -> OpenAI | None:
    """Create OpenRouter client if API key is configured."""
    if not settings.OPENROUTER_API_KEY:
        logger.warning("OPENROUTER_API_KEY not configured, AI summaries disabled")
        return None
    return OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=settings.OPENROUTER_API_KEY,
        default_headers={
            "HTTP-Referer": settings.OPENROUTER_HTTP_REFERER,
            "X-Title": settings.OPENROUTER_X_TITLE,
        },
    )


def generate_anomaly_summary(anomaly_data: dict) -> str | None:
    """Generate an on-demand summary for a specific anomaly.

    Args:
        anomaly_data: Dict with alert type, source IPs, paths, counts, timestamps.

    Returns:
        Summary text in Brazilian Portuguese, or None on error/no API key.
    """
    client = _get_client()
    if not client:
        return None

    system_prompt = (
        "Você é um analista de segurança cibernética. "
        "Gere um resumo conciso em português brasileiro da anomalia detectada. "
        "Inclua: o que aconteceu, o risco potencial, e uma recomendação de ação. "
        "Mantenha o tom profissional. Não use markdown, asteriscos ou emojis."
    )

    try:
        response = client.chat.completions.create(
            model=settings.AI_MODEL,
            max_tokens=settings.AI_MAX_TOKENS_ON_DEMAND,
            messages=[
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": json.dumps(anomaly_data, ensure_ascii=False, default=str),
                },
            ],
        )
        return response.choices[0].message.content
    except Exception as e:
        logger.error(f"Failed to generate anomaly summary: {e}")
        return None


def generate_daily_summary(events_data: list[dict], client_name: str) -> str | None:
    """Generate a daily consolidated summary.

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
        "Você é um analista de segurança cibernética gerando um resumo executivo diário "
        "para o operador. Resuma em português brasileiro os eventos de segurança das "
        "últimas 24 horas. Organize por: visão geral, eventos críticos, tendências, "
        "e recomendações. Use tom profissional e objetivo. Não use markdown, asteriscos ou emojis."
    )

    user_message = (
        f"Cliente: {client_name}\n"
        f"Eventos das últimas 24h:\n"
        f"{json.dumps(events_data, indent=2, ensure_ascii=False, default=str)}"
    )

    try:
        response = client.chat.completions.create(
            model=settings.AI_MODEL,
            max_tokens=settings.AI_MAX_TOKENS_DAILY,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
        )
        return response.choices[0].message.content
    except Exception as e:
        logger.error(f"Failed to generate daily summary: {e}")
        return None
