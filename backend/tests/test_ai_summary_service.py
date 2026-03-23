"""Tests for AI summary service functions."""
from unittest.mock import patch, MagicMock

import pytest

from app.services.ai_summary_service import (
    generate_anomaly_summary,
    generate_daily_summary,
)


class TestGenerateAnomalySummary:
    """Tests for generate_anomaly_summary."""

    @patch("app.services.ai_summary_service._get_client")
    def test_returns_text_for_valid_input(self, mock_get_client):
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        mock_message = MagicMock()
        mock_message.content = [MagicMock(text="Resumo da anomalia detectada.")]
        mock_client.messages.create.return_value = mock_message

        anomaly_data = {
            "alert_type": "brute_force",
            "severity": "high",
            "title": "Tentativa de brute force detectada",
            "description": "10 tentativas de login em 5 minutos",
            "source_ip": "1.2.3.4",
        }

        result = generate_anomaly_summary(anomaly_data)
        assert result == "Resumo da anomalia detectada."
        mock_client.messages.create.assert_called_once()

        # Verify correct model used
        call_kwargs = mock_client.messages.create.call_args[1]
        assert "claude-3-5-haiku-latest" in call_kwargs["model"]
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
        mock_client.messages.create.side_effect = Exception("API error")

        result = generate_anomaly_summary({"alert_type": "test"})
        assert result is None


class TestGenerateDailySummary:
    """Tests for generate_daily_summary."""

    @patch("app.services.ai_summary_service._get_client")
    def test_returns_text_for_valid_events(self, mock_get_client):
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        mock_message = MagicMock()
        mock_message.content = [MagicMock(text="Resumo executivo diario: sem incidentes criticos.")]
        mock_client.messages.create.return_value = mock_message

        events_data = [
            {"type": "alert", "severity": "info", "title": "SSL expiring"},
            {"type": "log_detection", "detection_type": "sqli", "count": 3},
        ]

        result = generate_daily_summary(events_data, "Cliente Teste")
        assert result == "Resumo executivo diario: sem incidentes criticos."
        mock_client.messages.create.assert_called_once()

        # Verify correct model used
        call_kwargs = mock_client.messages.create.call_args[1]
        assert "claude-3-5-sonnet-latest" in call_kwargs["model"]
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
        mock_client.messages.create.side_effect = Exception("Rate limit exceeded")

        result = generate_daily_summary([{"type": "alert"}], "Cliente")
        assert result is None

    @patch("app.services.ai_summary_service._get_client")
    def test_includes_client_name_in_message(self, mock_get_client):
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        mock_message = MagicMock()
        mock_message.content = [MagicMock(text="Summary")]
        mock_client.messages.create.return_value = mock_message

        generate_daily_summary([{"type": "test"}], "Acme Corp")

        call_kwargs = mock_client.messages.create.call_args[1]
        user_msg = call_kwargs["messages"][0]["content"]
        assert "Acme Corp" in user_msg
