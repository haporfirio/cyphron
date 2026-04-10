"""Unit tests for compute_cve_indicator thresholds (Phase 14 D-03).

Tests cover the locked thresholds:
- crit if >= 1 critical OR >= 3 high
- warn if 1-2 high OR >= 1 medium
- ok otherwise (zero findings or only low)
"""
from app.services.indicator_service import compute_cve_indicator


def _mk(sev):
    """Build a lightweight object with cvss_severity attribute."""

    class F:
        pass

    f = F()
    f.cvss_severity = sev
    return f


def test_cve_indicator_ok_on_empty():
    result = compute_cve_indicator([])
    assert result["status"] == "ok"
    assert result["value"] == 0


def test_cve_indicator_crit_on_one_critical():
    result = compute_cve_indicator([_mk("CRITICAL")])
    assert result["status"] == "crit"


def test_cve_indicator_crit_on_three_high():
    result = compute_cve_indicator([_mk("HIGH"), _mk("HIGH"), _mk("HIGH")])
    assert result["status"] == "crit"


def test_cve_indicator_warn_on_two_high():
    result = compute_cve_indicator([_mk("HIGH"), _mk("HIGH")])
    assert result["status"] == "warn"


def test_cve_indicator_warn_on_one_high():
    result = compute_cve_indicator([_mk("HIGH")])
    assert result["status"] == "warn"


def test_cve_indicator_warn_on_medium_only():
    result = compute_cve_indicator([_mk("MEDIUM")])
    assert result["status"] == "warn"


def test_cve_indicator_ok_on_lows_only():
    result = compute_cve_indicator([_mk("LOW"), _mk("LOW")])
    assert result["status"] == "ok"
    assert result["value"] == 2


def test_cve_indicator_case_insensitive_severity():
    """Ensure severity comparison handles lowercase/mixed case gracefully."""
    result = compute_cve_indicator([_mk("critical")])
    assert result["status"] == "crit"


def test_cve_indicator_accepts_dict_input():
    """Ensure the indicator accepts dict inputs (not only ORM objects)."""
    result = compute_cve_indicator([{"cvss_severity": "HIGH"}, {"cvss_severity": "HIGH"}])
    assert result["status"] == "warn"
