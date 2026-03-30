"""Tests for score calculation service."""
import pytest

from app.services.score_service import (
    calculate_score,
    calculate_cve_score,
    calculate_logs_score,
    calculate_uptime_score,
    calculate_ssl_domain_score,
    calculate_blacklist_score,
    detect_penalties,
)


class TestCalculateScore:
    """Tests for the main calculate_score function."""

    def test_perfect_scores_no_penalties(self):
        """All categories at 100 with no penalties gives total=100, level=excellent."""
        result = calculate_score(
            {"cve": 100, "logs": 100, "uptime": 100, "ssl_domain": 100, "blacklist": 100},
            [],
        )
        assert result["total"] == 100
        assert result["level"] == "excellent"

    def test_weighted_average_calculation(self):
        """Weighted average: 80*0.25 + 70*0.25 + 90*0.20 + 85*0.15 + 100*0.15 = 83.25 -> 83."""
        result = calculate_score(
            {"cve": 80, "logs": 70, "uptime": 90, "ssl_domain": 85, "blacklist": 100},
            [],
        )
        assert result["total"] == 83
        assert result["level"] == "good"

    def test_penalty_deduction(self):
        """Penalty of 15 points deducted from total."""
        result = calculate_score(
            {"cve": 100, "logs": 100, "uptime": 100, "ssl_domain": 100, "blacklist": 100},
            [{"points": 15, "reason": "CVE crítica aberta"}],
        )
        assert result["total"] == 85
        assert result["level"] == "good"

    def test_total_floors_at_zero(self):
        """Score can never go below 0 even with massive penalties."""
        result = calculate_score(
            {"cve": 10, "logs": 10, "uptime": 10, "ssl_domain": 10, "blacklist": 10},
            [{"points": 50, "reason": "Test penalty"}],
        )
        assert result["total"] == 0

    def test_result_contains_categories(self):
        """Result includes categories dict keyed by category name."""
        result = calculate_score(
            {"cve": 80, "logs": 70, "uptime": 90, "ssl_domain": 85, "blacklist": 100},
            [],
        )
        assert "categories" in result
        assert isinstance(result["categories"], dict)
        assert "cve" in result["categories"]
        assert result["categories"]["cve"]["score"] == 80

    def test_result_contains_penalties(self):
        """Result includes penalties list."""
        penalties = [{"points": 10, "reason": "Test"}]
        result = calculate_score(
            {"cve": 100, "logs": 100, "uptime": 100, "ssl_domain": 100, "blacklist": 100},
            penalties,
        )
        assert result["penalties"] == penalties


class TestScoreLevels:
    """Tests for level boundary detection."""

    def test_level_90_is_excellent(self):
        result = calculate_score(
            {"cve": 90, "logs": 90, "uptime": 90, "ssl_domain": 90, "blacklist": 90},
            [],
        )
        assert result["level"] == "excellent"

    def test_level_89_is_good(self):
        # Force total to be exactly 89 via weights
        # 89/0.25=356; all=89 gives 89.0
        result = calculate_score(
            {"cve": 100, "logs": 100, "uptime": 100, "ssl_domain": 100, "blacklist": 100},
            [{"points": 11, "reason": "test"}],
        )
        assert result["total"] == 89
        assert result["level"] == "good"

    def test_level_70_is_good(self):
        result = calculate_score(
            {"cve": 70, "logs": 70, "uptime": 70, "ssl_domain": 70, "blacklist": 70},
            [],
        )
        assert result["level"] == "good"

    def test_level_69_is_attention(self):
        result = calculate_score(
            {"cve": 100, "logs": 100, "uptime": 100, "ssl_domain": 100, "blacklist": 100},
            [{"points": 31, "reason": "test"}],
        )
        assert result["total"] == 69
        assert result["level"] == "attention"

    def test_level_50_is_attention(self):
        result = calculate_score(
            {"cve": 50, "logs": 50, "uptime": 50, "ssl_domain": 50, "blacklist": 50},
            [],
        )
        assert result["level"] == "attention"

    def test_level_49_is_critical(self):
        result = calculate_score(
            {"cve": 100, "logs": 100, "uptime": 100, "ssl_domain": 100, "blacklist": 100},
            [{"points": 51, "reason": "test"}],
        )
        assert result["total"] == 49
        assert result["level"] == "critical"

    def test_level_0_is_critical(self):
        result = calculate_score(
            {"cve": 0, "logs": 0, "uptime": 0, "ssl_domain": 0, "blacklist": 0},
            [],
        )
        assert result["total"] == 0
        assert result["level"] == "critical"


class TestCalculateCveScore:
    """Tests for CVE subcategory scoring."""

    def test_no_cves_returns_100(self):
        assert calculate_cve_score({"critical": 0, "high": 0, "medium": 0, "low": 0}) == 100

    def test_one_critical_cve(self):
        assert calculate_cve_score({"critical": 1, "high": 0, "medium": 0, "low": 0}) == 75

    def test_multiple_severities(self):
        score = calculate_cve_score({"critical": 1, "high": 2, "medium": 3, "low": 4})
        # 100 - 25 - 30 - 15 - 8 = 22
        assert score == 22

    def test_floors_at_zero(self):
        score = calculate_cve_score({"critical": 10, "high": 10, "medium": 10, "low": 10})
        assert score == 0

    def test_no_scan_returns_50(self):
        """When no CVE scan has been performed, return 50 (unknown risk)."""
        score = calculate_cve_score({"critical": 0, "high": 0, "medium": 0, "low": 0}, has_scan=False)
        assert score == 50


class TestCalculateUptimeScore:
    """Tests for uptime subcategory scoring."""

    def test_99_9_returns_100(self):
        assert calculate_uptime_score(99.9) == 100

    def test_99_95_returns_100(self):
        assert calculate_uptime_score(99.95) == 100

    def test_99_5_returns_95(self):
        assert calculate_uptime_score(99.5) == 95

    def test_99_0_returns_85(self):
        assert calculate_uptime_score(99.0) == 85

    def test_95_returns_60(self):
        assert calculate_uptime_score(95.0) == 60

    def test_90_returns_30(self):
        assert calculate_uptime_score(90.0) == 30

    def test_below_90_returns_0(self):
        assert calculate_uptime_score(85.0) == 0


class TestCalculateBlacklistScore:
    """Tests for blacklist subcategory scoring."""

    def test_no_ips_listed_returns_100(self):
        assert calculate_blacklist_score(False) == 100

    def test_any_listed_returns_0(self):
        assert calculate_blacklist_score(True) == 0


class TestCalculateSslDomainScore:
    """Tests for SSL/domain subcategory scoring."""

    def test_ssl_expiring_5_days_deducts_30(self):
        score = calculate_ssl_domain_score(ssl_days=5, domain_days=365)
        assert score == 70  # 100 - 30

    def test_ssl_expired_deducts_50(self):
        score = calculate_ssl_domain_score(ssl_days=-1, domain_days=365)
        assert score == 50  # 100 - 50

    def test_domain_expired_deducts_50(self):
        score = calculate_ssl_domain_score(ssl_days=365, domain_days=-1)
        assert score == 50

    def test_both_expired(self):
        score = calculate_ssl_domain_score(ssl_days=-1, domain_days=-1)
        assert score == 0  # 100 - 50 - 50

    def test_none_values_deducts_for_unknown(self):
        """When SSL/domain not checked, deduct 10 each for unknown risk."""
        score = calculate_ssl_domain_score(ssl_days=None, domain_days=None)
        assert score == 80  # 100 - 10 - 10

    def test_ssl_14_days_deducts_15(self):
        score = calculate_ssl_domain_score(ssl_days=10, domain_days=365)
        assert score == 85  # 100 - 15

    def test_ssl_30_days_deducts_5(self):
        score = calculate_ssl_domain_score(ssl_days=20, domain_days=365)
        assert score == 95  # 100 - 5


class TestCalculateLogsScore:
    """Tests for logs subcategory scoring."""

    def test_no_detections_returns_100(self):
        assert calculate_logs_score({"critical": 0, "high": 0, "info": 0}) == 100

    def test_critical_detections(self):
        score = calculate_logs_score({"critical": 3, "high": 0, "info": 0})
        # max(0, 30 - 3*5) = 15
        assert score == 15

    def test_high_detections(self):
        score = calculate_logs_score({"critical": 0, "high": 2, "info": 0})
        # max(20, 70 - 2*10) = 50
        assert score == 50

    def test_info_only(self):
        score = calculate_logs_score({"critical": 0, "high": 0, "info": 5})
        # max(60, 95 - 5*2) = 85
        assert score == 85

    def test_no_log_collection_returns_50(self):
        """When no log collection is configured, return 50 (unknown risk)."""
        score = calculate_logs_score({}, has_data=False)
        assert score == 50


class TestDetectPenalties:
    """Tests for penalty detection."""

    def test_endpoint_down_penalty(self):
        penalties = detect_penalties(uptime_pct=85.0, ssl_days=365)
        reasons = [p["reason"] for p in penalties]
        assert "Endpoint fora do ar" in reasons
        down_penalty = next(p for p in penalties if "Endpoint" in p["reason"])
        assert down_penalty["points"] == 10

    def test_ssl_expiring_penalty(self):
        penalties = detect_penalties(uptime_pct=99.9, ssl_days=5)
        reasons = [p["reason"] for p in penalties]
        assert "SSL expirando em menos de 7 dias" in reasons
        ssl_penalty = next(p for p in penalties if "SSL" in p["reason"])
        assert ssl_penalty["points"] == 10

    def test_no_penalties(self):
        penalties = detect_penalties(uptime_pct=99.9, ssl_days=365)
        assert penalties == []

    def test_all_penalties(self):
        penalties = detect_penalties(uptime_pct=85.0, ssl_days=3)
        assert len(penalties) == 2

    def test_no_cve_penalty(self):
        """CVE penalties are handled by the CVE sub-score, not here."""
        penalties = detect_penalties(uptime_pct=99.9, ssl_days=365)
        reasons = [p["reason"] for p in penalties]
        assert "CVE" not in " ".join(reasons)
