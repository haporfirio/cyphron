"""Tests for attack detection pipeline — SQLi, XSS, traversal, SSRF, brute force, geo anomaly, malicious UA."""

from app.services.attack_detector import (
    detect_sqli,
    detect_xss,
    detect_traversal,
    detect_ssrf,
    detect_malicious_ua,
    detect_brute_force,
    detect_geo_anomaly,
    analyze_log_entry,
    DETECTORS,
)


class TestSQLiDetector:
    def test_or_injection(self):
        entry = {"path": "/search?q=1' OR '1'='1", "remote_addr": "1.2.3.4"}
        result = detect_sqli(entry, {})
        assert result is not None
        assert result["type"] == "sqli"
        assert result["severity"] == "high"
        assert result["source_ip"] == "1.2.3.4"

    def test_drop_table(self):
        entry = {"path": "/products?id=1; DROP TABLE users", "remote_addr": "1.2.3.4"}
        result = detect_sqli(entry, {})
        assert result is not None
        assert result["type"] == "sqli"

    def test_union_select(self):
        entry = {"path": "/items?id=1 UNION SELECT username,password FROM users", "remote_addr": "1.2.3.4"}
        result = detect_sqli(entry, {})
        assert result is not None

    def test_clean_query_no_false_positive(self):
        entry = {"path": "/search?q=normal+query", "remote_addr": "1.2.3.4"}
        result = detect_sqli(entry, {})
        assert result is None

    def test_clean_path_no_false_positive(self):
        entry = {"path": "/products/123", "remote_addr": "1.2.3.4"}
        result = detect_sqli(entry, {})
        assert result is None


class TestXSSDetector:
    def test_script_tag(self):
        entry = {"path": "/page?name=<script>alert(1)</script>", "remote_addr": "1.2.3.4"}
        result = detect_xss(entry, {})
        assert result is not None
        assert result["type"] == "xss"
        assert result["severity"] == "high"

    def test_event_handler(self):
        entry = {"path": '/page?x=<img onerror="alert(1)">', "remote_addr": "1.2.3.4"}
        result = detect_xss(entry, {})
        assert result is not None
        assert result["type"] == "xss"

    def test_clean_name_no_false_positive(self):
        entry = {"path": "/page?name=John", "remote_addr": "1.2.3.4"}
        result = detect_xss(entry, {})
        assert result is None


class TestTraversalDetector:
    def test_etc_passwd(self):
        entry = {"path": "/files/../../../etc/passwd", "remote_addr": "1.2.3.4"}
        result = detect_traversal(entry, {})
        assert result is not None
        assert result["type"] == "traversal"

    def test_dot_dot_slash(self):
        entry = {"path": "/download?file=../../../etc/shadow", "remote_addr": "1.2.3.4"}
        result = detect_traversal(entry, {})
        assert result is not None

    def test_clean_path_no_false_positive(self):
        entry = {"path": "/files/document.pdf", "remote_addr": "1.2.3.4"}
        result = detect_traversal(entry, {})
        assert result is None


class TestSSRFDetector:
    def test_metadata_endpoint(self):
        entry = {"path": "/proxy?url=http://169.254.169.254/metadata", "remote_addr": "1.2.3.4"}
        result = detect_ssrf(entry, {})
        assert result is not None
        assert result["type"] == "ssrf"

    def test_localhost(self):
        entry = {"path": "/proxy?url=http://127.0.0.1:8080/admin", "remote_addr": "1.2.3.4"}
        result = detect_ssrf(entry, {})
        assert result is not None

    def test_internal_ip(self):
        entry = {"path": "/proxy?url=http://192.168.1.1/config", "remote_addr": "1.2.3.4"}
        result = detect_ssrf(entry, {})
        assert result is not None

    def test_clean_url_no_false_positive(self):
        entry = {"path": "/proxy?url=https://example.com", "remote_addr": "1.2.3.4"}
        result = detect_ssrf(entry, {})
        assert result is None


class TestMaliciousUADetector:
    def test_sqlmap(self):
        entry = {"user_agent": "sqlmap/1.5", "remote_addr": "1.2.3.4"}
        result = detect_malicious_ua(entry, {})
        assert result is not None
        assert result["type"] == "malicious_ua"
        assert result["severity"] == "info"

    def test_nikto(self):
        entry = {"user_agent": "Nikto/2.1.6", "remote_addr": "1.2.3.4"}
        result = detect_malicious_ua(entry, {})
        assert result is not None

    def test_normal_browser_no_false_positive(self):
        entry = {"user_agent": "Mozilla/5.0 Chrome/120", "remote_addr": "1.2.3.4"}
        result = detect_malicious_ua(entry, {})
        assert result is None

    def test_empty_ua(self):
        entry = {"user_agent": "", "remote_addr": "1.2.3.4"}
        result = detect_malicious_ua(entry, {})
        assert result is None


class TestBruteForceDetector:
    def test_brute_force_detected(self):
        entries = [
            {"remote_addr": "1.2.3.4", "status": 401, "path": "/login", "logged_at": f"2024-10-10T13:{55 + i // 60:02d}:{i % 60:02d}Z"}
            for i in range(10)
        ]
        config = {"threshold": 10, "window_minutes": 5}
        result = detect_brute_force(entries, config)
        assert result is not None
        assert result["type"] == "brute_force"
        assert result["severity"] == "critical"

    def test_below_threshold_no_detection(self):
        entries = [
            {"remote_addr": "1.2.3.4", "status": 401, "path": "/login", "logged_at": f"2024-10-10T13:55:{i:02d}Z"}
            for i in range(5)
        ]
        config = {"threshold": 10, "window_minutes": 5}
        result = detect_brute_force(entries, config)
        assert result is None


class TestGeoAnomalyDetector:
    def test_unexpected_country(self):
        entry = {"remote_addr": "1.2.3.4", "country_code": "RU"}
        config = {"expected_countries": ["BR", "US"]}
        result = detect_geo_anomaly(entry, config)
        assert result is not None
        assert result["type"] == "geo_anomaly"
        assert result["severity"] == "info"

    def test_expected_country_no_detection(self):
        entry = {"remote_addr": "1.2.3.4", "country_code": "BR"}
        config = {"expected_countries": ["BR", "US"]}
        result = detect_geo_anomaly(entry, config)
        assert result is None

    def test_no_expected_countries_configured(self):
        entry = {"remote_addr": "1.2.3.4", "country_code": "RU"}
        config = {}
        result = detect_geo_anomaly(entry, config)
        assert result is None


class TestAnalyzeLogEntry:
    def test_sqli_detected(self):
        entry = {"path": "/search?q=1' OR '1'='1", "remote_addr": "1.2.3.4", "user_agent": "Mozilla/5.0"}
        results = analyze_log_entry(entry, {})
        assert len(results) >= 1
        types = [r["type"] for r in results]
        assert "sqli" in types

    def test_clean_entry_empty(self):
        entry = {"path": "/index.html", "remote_addr": "1.2.3.4", "user_agent": "Mozilla/5.0 Chrome/120"}
        results = analyze_log_entry(entry, {})
        assert results == []

    def test_multiple_detections(self):
        # Path with both XSS and traversal
        entry = {"path": "/files/../../../etc/passwd?x=<script>alert(1)</script>", "remote_addr": "1.2.3.4", "user_agent": "Mozilla/5.0"}
        results = analyze_log_entry(entry, {})
        types = [r["type"] for r in results]
        assert "xss" in types
        assert "traversal" in types


class TestDetectorsList:
    def test_detectors_contains_expected(self):
        assert detect_sqli in DETECTORS
        assert detect_xss in DETECTORS
        assert detect_traversal in DETECTORS
        assert detect_ssrf in DETECTORS
        assert detect_malicious_ua in DETECTORS

    def test_brute_force_not_in_detectors(self):
        # brute_force needs aggregated data, not single entry
        assert detect_brute_force not in DETECTORS

    def test_geo_anomaly_not_in_detectors(self):
        # geo_anomaly needs geo resolution, called separately
        assert detect_geo_anomaly not in DETECTORS
