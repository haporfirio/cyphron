"""AI summary service using Google Gemini API.

AISM-01: Generate on-demand anomaly summaries.
AISM-02: Generate daily consolidated summaries.
Phase 14 D-06/D-09: Monthly security advisor (structured JSON contract).

All summaries in Brazilian Portuguese per UI-SPEC.
"""
import json
import logging

from google import genai
from pydantic import ValidationError

from app.config import settings
from app.schemas.ai_summary import MonthlyAdvisorContent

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


def generate_monthly_advisor(
    client_name: str,
    events_data: dict,
) -> MonthlyAdvisorContent | None:
    """Generate a Monthly Security Advisor for a client (Phase 14 D-06/D-09).

    Calls Gemini with a structured JSON output prompt. The response text is
    validated against MonthlyAdvisorContent via Pydantic. Any failure (no API
    key, network error, invalid JSON, schema mismatch) returns None so the
    caller can skip persistence without raising.

    T-14-02-C (prompt injection): events_data is server-controlled (built
    from backend DB queries). No direct user text enters the prompt.
    T-14-02-D (hallucination): Pydantic validation rejects malformed output.
    T-14-02-E (credential leak): API key is read via _get_client, never logged.

    Args:
        client_name: Client display name used only for prompt context.
        events_data: dict with alerts, cve_findings, score_trend, score_delta.

    Returns:
        Validated MonthlyAdvisorContent instance, or None on failure.
    """
    client = _get_client()
    if not client:
        logger.warning(
            "Gemini client unavailable (no GEMINI_API_KEY) — monthly advisor skipped"
        )
        return None

    system_prompt = (
        "Voce e um consultor senior de seguranca cibernetica gerando um Monthly "
        "Security Advisor em portugues brasileiro para uma empresa PME sem time "
        "tecnico. Analise os eventos dos ultimos 30 dias e retorne um objeto JSON "
        "com ate 5 prioridades ordenadas por rank (1 = mais urgente), um resumo "
        "executivo curto e a trajetoria do score de seguranca "
        "(melhorando/estavel/piorando). Tom profissional mas acessivel. "
        "Evite jargao tecnico — traduza para a realidade da empresa. "
        "Responda APENAS com JSON valido no formato: "
        '{"priorities": [{"rank": int, "title": str, "description": str, '
        '"impact": "high|medium|low", "action": str}], '
        '"summary": str, "score_trajectory": "melhorando|estavel|piorando"}'
    )
    user_content = json.dumps(
        {"client": client_name, "events": events_data},
        ensure_ascii=False,
        default=str,
    )

    try:
        response = client.models.generate_content(
            model=settings.AI_MODEL,
            contents=f"{system_prompt}\n\n{user_content}",
            config={
                "response_mime_type": "application/json",
                "response_schema": MonthlyAdvisorContent,
            },
        )
        return MonthlyAdvisorContent.model_validate_json(response.text)
    except ValidationError as e:
        logger.error(
            f"Gemini returned invalid schema for monthly advisor "
            f"(client={client_name}): {e}"
        )
        return None
    except Exception as e:
        logger.error(
            f"Gemini call failed for monthly advisor (client={client_name}): {e}"
        )
        return None
