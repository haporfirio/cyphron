"""Tests for AI summary service functions."""
from unittest.mock import patch, MagicMock

import pytest

from app.services.ai_summary_service import (
    generate_anomaly_summary,
    generate_daily_summary,
)


def _mock_openai_response(text: str) -> MagicMock:
    """Build a mock OpenAI ChatCompletion response."""
    mock_message = MagicMock()
    mock_message.content = text
    mock_choice = MagicMock()
    mock_choice.message = mock_message
    mock_resp = MagicMock()
    mock_resp.choices = [mock_choice]
    return mock_resp


class TestGenerateAnomalySummary:
    """Tests for generate_anomaly_summary."""

    @patch("app.services.ai_summary_service._get_client")
    def test_returns_text_for_valid_input(self, mock_get_client):
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.chat.completions.create.return_value = _mock_openai_response(
            "Resumo da anomalia detectada."
        )

        anomaly_data = {
            "alert_type": "brute_force",
            "severity": "high",
            "title": "Tentativa de brute force detectada",
            "description": "10 tentativas de login em 5 minutos",
            "source_ip": "1.2.3.4",
        }

        result = generate_anomaly_summary(anomaly_data)
        assert result == "Resumo da anomalia detectada."
        mock_client.chat.completions.create.assert_called_once()

        call_kwargs = mock_client.chat.completions.create.call_args[1]
        assert "meta-llama/llama-3.3-70b-instruct" in call_kwargs["model"]
        assert call_kwargs["max_tokens"] == 500

    @patch("app.services.ai_summary_service._get_client")
    def test_returns_none_when_no_api_key(self, mock_get_client):
        mock_get_client.return_value = None
        result = generate_anomaly_summary({"alert_type": "test"})
        assert result is None

    @patch("app.services.ai_summary_service._get_client")
    def test_returns_none_on_api_exception(self, mock_get_client):
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.chat.completions.create.side_effect = Exception("API error")

        result = generate_anomaly_summary({"alert_type": "test"})
        assert result is None


class TestGenerateDailySummary:
    """Tests for generate_daily_summary."""

    @patch("app.services.ai_summary_service._get_client")
    def test_returns_text_for_valid_events(self, mock_get_client):
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.chat.completions.create.return_value = _mock_openai_response(
            "Resumo executivo diario: sem incidentes criticos."
        )

        events_data = [
            {"type": "alert", "severity": "info", "title": "SSL expiring"},
            {"type": "log_detection", "detection_type": "sqli", "count": 3},
        ]

        result = generate_daily_summary(events_data, "Cliente Teste")
        assert result == "Resumo executivo diario: sem incidentes criticos."
        mock_client.chat.completions.create.assert_called_once()

        call_kwargs = mock_client.chat.completions.create.call_args[1]
        assert "meta-llama/llama-3.3-70b-instruct" in call_kwargs["model"]
        assert call_kwargs["max_tokens"] == 1500

    @patch("app.services.ai_summary_service._get_client")
    def test_returns_none_when_no_api_key(self, mock_get_client):
        mock_get_client.return_value = None
        result = generate_daily_summary([], "Cliente")
        assert result is None

    @patch("app.services.ai_summary_service._get_client")
    def test_returns_none_on_api_exception(self, mock_get_client):
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.chat.completions.create.side_effect = Exception("Rate limit exceeded")

        result = generate_daily_summary([{"type": "alert"}], "Cliente")
        assert result is None

    @patch("app.services.ai_summary_service._get_client")
    def test_includes_client_name_in_message(self, mock_get_client):
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.chat.completions.create.return_value = _mock_openai_response("Summary")

        generate_daily_summary([{"type": "test"}], "Acme Corp")

        call_kwargs = mock_client.chat.completions.create.call_args[1]
        messages = call_kwargs["messages"]
        user_msg = next(m for m in messages if m["role"] == "user")
        assert "Acme Corp" in user_msg["content"]
