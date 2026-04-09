"""AI summary service using Google Gemini API.

AISM-01: Generate on-demand anomaly summaries.
AISM-02: Generate daily consolidated summaries.

All summaries in Brazilian Portuguese per UI-SPEC.
"""
import json
import logging

from google import genai

from app.config import settings

logger = logging.getLogger(__name__)

_client: genai.Client | None = None


def _get_client() -> genai.Client | None:
    """Create Gemini client if API key is configured."""
    global _client
    if _client is not None:
        return _client
    if not settings.GEMINI_API_KEY:
        logger.warning("GEMINI_API_KEY not configured, AI summaries disabled")
        return None
    _client = genai.Client(api_key=settings.GEMINI_API_KEY)
    return _client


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
        "Voce e um analista de seguranca cibernetica. "
        "Gere um resumo conciso em portugues brasileiro da anomalia detectada. "
        "Inclua: o que aconteceu, o risco potencial, e uma recomendacao de acao. "
        "Mantenha o tom profissional. Nao use markdown, asteriscos ou emojis."
    )

    user_content = json.dumps(anomaly_data, ensure_ascii=False, default=str)

    try:
        response = client.models.generate_content(
            model=settings.AI_MODEL,
            contents=f"{system_prompt}\n\n{user_content}",
        )
        return response.text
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
        "Voce e um analista de seguranca cibernetica gerando um resumo executivo diario. "
        "Resuma em portugues brasileiro os eventos de seguranca das ultimas 24 horas. "
        "Organize por: Visao Geral, Eventos Criticos, Tendencias, e Recomendacoes. "
        "Coloque cada secao em seu proprio paragrafo com o titulo da secao seguido de dois pontos. "
        "Use tom profissional e objetivo. Nao use markdown, asteriscos ou emojis."
    )

    user_message = (
        f"Cliente: {client_name}\n"
        f"Eventos das ultimas 24h:\n"
        f"{json.dumps(events_data, indent=2, ensure_ascii=False, default=str)}"
    )

    try:
        response = client.models.generate_content(
            model=settings.AI_MODEL,
            contents=f"{system_prompt}\n\n{user_message}",
        )
        return response.text
    except Exception as e:
        logger.error(f"Failed to generate daily summary: {e}")
        return None
