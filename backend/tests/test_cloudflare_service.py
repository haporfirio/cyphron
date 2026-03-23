"""Tests for Cloudflare service functions."""
from unittest.mock import patch, MagicMock

import pytest

from app.services.cloudflare_service import (
    validate_token,
    get_waf_events,
    get_ddos_stats,
    get_bot_scores,
    get_bandwidth_stats,
)


class TestValidateToken:
    """Tests for validate_token."""

    @patch("app.services.cloudflare_service.Cloudflare")
    def test_valid_token_returns_true(self, mock_cf_class):
        mock_cf = MagicMock()
        mock_cf_class.return_value = mock_cf
        mock_cf.zones.list.return_value = MagicMock()

        assert validate_token("valid-token") is True
        mock_cf_class.assert_called_once_with(api_token="valid-token")

    @patch("app.services.cloudflare_service.Cloudflare")
    def test_invalid_token_returns_false(self, mock_cf_class):
        mock_cf = MagicMock()
        mock_cf_class.return_value = mock_cf
        mock_cf.zones.list.side_effect = Exception("Unauthorized")

        assert validate_token("bad-token") is False


class TestGetWafEvents:
    """Tests for get_waf_events."""

    @patch("app.services.cloudflare_service._graphql_query")
    def test_returns_structured_events(self, mock_gql):
        mock_gql.return_value = {
            "viewer": {
                "zones": [{
                    "firewallEventsAdaptiveGroups": [
                        {
                            "count": 5,
                            "dimensions": {
                                "action": "block",
                                "clientIP": "1.2.3.4",
                                "clientCountryName": "BR",
                                "userAgent": "curl/7.68",
                                "ruleId": "rule-123",
                                "source": "firewallRules",
                                "datetime": "2026-01-01T00:00:00Z",
                            },
                        }
                    ],
                }],
            }
        }

        events = get_waf_events("token", "zone123")
        assert len(events) == 1
        assert events[0]["action"] == "block"
        assert events[0]["source_ip"] == "1.2.3.4"
        assert events[0]["country"] == "BR"
        assert events[0]["count"] == 5

    @patch("app.services.cloudflare_service._graphql_query")
    def test_returns_empty_on_error(self, mock_gql):
        mock_gql.return_value = None
        assert get_waf_events("token", "zone123") == []

    @patch("app.services.cloudflare_service._graphql_query")
    def test_returns_empty_on_no_zones(self, mock_gql):
        mock_gql.return_value = {"viewer": {"zones": []}}
        assert get_waf_events("token", "zone123") == []


class TestGetDdosStats:
    """Tests for get_ddos_stats."""

    @patch("app.services.cloudflare_service._graphql_query")
    def test_returns_mitigated_stats(self, mock_gql):
        mock_gql.return_value = {
            "viewer": {
                "zones": [{
                    "httpRequestsAdaptiveGroups": [
                        {"count": 100, "dimensions": {"requestAction": "block"}},
                        {"count": 50, "dimensions": {"requestAction": "managed_challenge"}},
                    ],
                }],
            }
        }

        stats = get_ddos_stats("token", "zone123")
        assert stats["mitigated_requests"] == 150
        assert stats["attacks_count"] == 2

    @patch("app.services.cloudflare_service._graphql_query")
    def test_returns_zeros_on_error(self, mock_gql):
        mock_gql.return_value = None
        stats = get_ddos_stats("token", "zone123")
        assert stats == {"mitigated_requests": 0, "attacks_count": 0}


class TestGetBotScores:
    """Tests for get_bot_scores."""

    @patch("app.services.cloudflare_service._graphql_query")
    def test_returns_score_distribution(self, mock_gql):
        mock_gql.return_value = {
            "viewer": {
                "zones": [{
                    "httpRequestsAdaptiveGroups": [
                        {"count": 10, "dimensions": {"botScore": 5}},   # automated
                        {"count": 20, "dimensions": {"botScore": 35}},  # likely_automated
                        {"count": 70, "dimensions": {"botScore": 80}},  # human
                    ],
                }],
            }
        }

        scores = get_bot_scores("token", "zone123")
        assert scores["automated_pct"] == 10.0
        assert scores["likely_automated_pct"] == 20.0
        assert scores["human_pct"] == 70.0

    @patch("app.services.cloudflare_service._graphql_query")
    def test_returns_zeros_on_error(self, mock_gql):
        mock_gql.return_value = None
        scores = get_bot_scores("token", "zone123")
        assert scores == {"automated_pct": 0.0, "likely_automated_pct": 0.0, "human_pct": 0.0}

    @patch("app.services.cloudflare_service._graphql_query")
    def test_handles_zero_total(self, mock_gql):
        mock_gql.return_value = {
            "viewer": {"zones": [{"httpRequestsAdaptiveGroups": []}]}
        }
        scores = get_bot_scores("token", "zone123")
        assert scores["automated_pct"] == 0.0


class TestGetBandwidthStats:
    """Tests for get_bandwidth_stats."""

    @patch("app.services.cloudflare_service.httpx.get")
    def test_returns_bandwidth_data(self, mock_get):
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "success": True,
            "result": {
                "totals": {
                    "bandwidth": {"all": 1000000, "cached": 600000}
                }
            },
        }
        mock_response.raise_for_status = MagicMock()
        mock_get.return_value = mock_response

        stats = get_bandwidth_stats("token", "zone123")
        assert stats["total_bytes"] == 1000000
        assert stats["cached_bytes"] == 600000
        assert stats["cache_pct"] == 60.0

    @patch("app.services.cloudflare_service.httpx.get")
    def test_returns_zeros_on_exception(self, mock_get):
        mock_get.side_effect = Exception("Network error")
        stats = get_bandwidth_stats("token", "zone123")
        assert stats == {"total_bytes": 0, "cached_bytes": 0, "cache_pct": 0.0}

    @patch("app.services.cloudflare_service.httpx.get")
    def test_returns_zeros_on_api_error(self, mock_get):
        mock_response = MagicMock()
        mock_response.json.return_value = {"success": False, "errors": ["Bad request"]}
        mock_response.raise_for_status = MagicMock()
        mock_get.return_value = mock_response

        stats = get_bandwidth_stats("token", "zone123")
        assert stats == {"total_bytes": 0, "cached_bytes": 0, "cache_pct": 0.0}
