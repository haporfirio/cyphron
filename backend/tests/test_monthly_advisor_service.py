"""Unit tests for generate_monthly_advisor + MonthlyAdvisorContent schema.

Phase 14 D-06/D-09. These tests exercise the Gemini structured-JSON contract:
- MonthlyAdvisorContent enforces schema rules (trajectory enum, priorities max, forbid extras)
- generate_monthly_advisor mocks the Gemini client so no network call happens
- None is returned on missing API key and on ValidationError (Pydantic mismatch)
"""
import json
from unittest.mock import MagicMock, patch

import pytest
from pydantic import ValidationError

from app.schemas.ai_summary import AdvisorPriority, MonthlyAdvisorContent


VALID_JSON = json.dumps(
    {
        "priorities": [
            {
                "rank": 1,
                "title": "Atualizar nginx",
                "description": "CVE critico na versao atual",
                "impact": "high",
                "action": "Subir para 1.25",
            },
            {
                "rank": 2,
                "title": "Rever SSL",
                "description": "Expira em 20 dias",
                "impact": "medium",
                "action": "Renovar antes do vencimento",
            },
        ],
        "summary": "Plataforma estavel com 2 pontos de atencao.",
        "score_trajectory": "estavel",
    }
)


class TestMonthlyAdvisorContentSchema:
    """Pydantic schema validation tests."""

    def test_accepts_valid_json(self):
        parsed = MonthlyAdvisorContent.model_validate_json(VALID_JSON)
        assert len(parsed.priorities) == 2
        assert parsed.score_trajectory == "estavel"
        assert isinstance(parsed.priorities[0], AdvisorPriority)
        assert parsed.priorities[0].impact == "high"

    def test_rejects_invalid_trajectory(self):
        bad = VALID_JSON.replace('"estavel"', '"xpto"')
        with pytest.raises(ValidationError):
            MonthlyAdvisorContent.model_validate_json(bad)

    def test_rejects_more_than_5_priorities(self):
        data = json.loads(VALID_JSON)
        data["priorities"] = [
            {
                "rank": i + 1,
                "title": f"t{i}",
                "description": f"d{i}",
                "impact": "low",
                "action": f"a{i}",
            }
            for i in range(6)
        ]
        with pytest.raises(ValidationError):
            MonthlyAdvisorContent.model_validate(data)

    def test_rejects_invalid_impact(self):
        data = json.loads(VALID_JSON)
        data["priorities"][0]["impact"] = "ultra"
        with pytest.raises(ValidationError):
            MonthlyAdvisorContent.model_validate(data)

    def test_rejects_extra_fields(self):
        data = json.loads(VALID_JSON)
        data["unexpected_field"] = "hacker payload"
        with pytest.raises(ValidationError):
            MonthlyAdvisorContent.model_validate(data)


class TestGenerateMonthlyAdvisor:
    """Service layer tests with mocked Gemini client."""

    @patch("app.services.ai_summary_service._get_client")
    def test_returns_none_without_api_key(self, mock_get_client):
        from app.services.ai_summary_service import generate_monthly_advisor

        mock_get_client.return_value = None
        result = generate_monthly_advisor("TestClient", {"alerts": []})
        assert result is None

    @patch("app.services.ai_summary_service._get_client")
    def test_returns_parsed_on_valid_json(self, mock_get_client):
        from app.services.ai_summary_service import generate_monthly_advisor

        fake_response = MagicMock()
        fake_response.text = VALID_JSON

        fake_client = MagicMock()
        fake_client.models.generate_content.return_value = fake_response
        mock_get_client.return_value = fake_client

        result = generate_monthly_advisor(
            "TestClient", {"alerts": [{"severity": "HIGH", "message": "x"}]}
        )
        assert result is not None
        assert isinstance(result, MonthlyAdvisorContent)
        assert len(result.priorities) == 2
        assert result.score_trajectory == "estavel"

    @patch("app.services.ai_summary_service._get_client")
    def test_returns_none_on_invalid_json(self, mock_get_client):
        from app.services.ai_summary_service import generate_monthly_advisor

        fake_response = MagicMock()
        fake_response.text = '{"priorities": "not a list"}'

        fake_client = MagicMock()
        fake_client.models.generate_content.return_value = fake_response
        mock_get_client.return_value = fake_client

        result = generate_monthly_advisor("TestClient", {})
        assert result is None

    @patch("app.services.ai_summary_service._get_client")
    def test_returns_none_on_gemini_exception(self, mock_get_client):
        from app.services.ai_summary_service import generate_monthly_advisor

        fake_client = MagicMock()
        fake_client.models.generate_content.side_effect = Exception("Gemini quota exceeded")
        mock_get_client.return_value = fake_client

        result = generate_monthly_advisor("TestClient", {"alerts": []})
        assert result is None
