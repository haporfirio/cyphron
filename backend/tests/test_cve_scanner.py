"""Tests for CVE scanner monitor: fingerprint + NVD lookup + alert pipeline.

Mocks fingerprint_service and cve_service to avoid external HTTP calls.
"""
from unittest.mock import patch, MagicMock, call

import pytest


def _get_store_result_status(mock_store):
    """Extract 'status' from store_result call."""
    args, kwargs = mock_store.call_args
    if "status" in kwargs:
        return kwargs["status"]
    return args[4]


MOCK_FINGERPRINT_RESULTS = [
    {"name": "WordPress", "version": "6.4.2", "category": "cms", "source": "html_meta"},
    {"name": "PHP", "version": "8.2.1", "category": "language", "source": "header"},
    {"name": "jQuery", "version": "3.7.1", "category": "js_lib", "source": "js_detection"},
]

MOCK_CVE_CRITICAL = {
    "cve_id": "CVE-2024-1234",
    "description": "Remote code execution in WordPress 6.4.x",
    "cvss_score": 9.8,
    "cvss_severity": "CRITICAL",
    "published": "2024-01-15",
    "nvd_url": "https://nvd.nist.gov/vuln/detail/CVE-2024-1234",
}

MOCK_CVE_HIGH = {
    "cve_id": "CVE-2024-5678",
    "description": "SQL injection in WordPress plugin",
    "cvss_score": 7.5,
    "cvss_severity": "HIGH",
    "published": "2024-02-20",
    "nvd_url": "https://nvd.nist.gov/vuln/detail/CVE-2024-5678",
}

MOCK_CVE_LOW = {
    "cve_id": "CVE-2024-9999",
    "description": "Information disclosure in jQuery",
    "cvss_score": 3.1,
    "cvss_severity": "LOW",
    "published": "2024-03-10",
    "nvd_url": "https://nvd.nist.gov/vuln/detail/CVE-2024-9999",
}


class TestScanClientCves:
    """Test _scan_client_cves internal function."""

    @patch("app.monitors.cve_scanner.store_result")
    @patch("app.monitors.cve_scanner.create_or_escalate_alert")
    @patch("app.monitors.cve_scanner.search_cves_for_technology")
    @patch("app.monitors.cve_scanner.fingerprint_site")
    def test_stores_technologies_and_cves(
        self, mock_fingerprint, mock_search_cves, mock_alert, mock_store
    ):
        """Scan should fingerprint domains, lookup CVEs, and store results."""
        from app.monitors.cve_scanner import _scan_client_cves

        mock_fingerprint.return_value = MOCK_FINGERPRINT_RESULTS

        # WordPress returns critical + high CVEs, PHP returns nothing, jQuery returns low
        def search_side_effect(name, version=None):
            if name == "WordPress":
                return [MOCK_CVE_CRITICAL, MOCK_CVE_HIGH]
            if name == "jQuery":
                return [MOCK_CVE_LOW]
            return []

        mock_search_cves.side_effect = search_side_effect

        # Mock client with one domain
        client = MagicMock(id=1)
        domain = MagicMock(domain="example.com")
        client.domains = [domain]

        # Mock DB with proper routing for all SQL operations
        db = MagicMock()
        # Note: MagicMock(name=...) sets the mock's display name, not an attribute.
        # We must set .name after creation.
        mock_tech_wp = MagicMock(id=10, version="6.4.2", client_id=1)
        mock_tech_wp.name = "WordPress"
        mock_tech_php = MagicMock(id=11, version="8.2.1", client_id=1)
        mock_tech_php.name = "PHP"
        mock_tech_jq = MagicMock(id=12, version="3.7.1", client_id=1)
        mock_tech_jq.name = "jQuery"

        # Track call patterns to route correctly
        execute_calls = [0]

        def execute_side_effect(stmt, *args, **kwargs):
            execute_calls[0] += 1
            result = MagicMock()
            n = execute_calls[0]
            # Calls 1-3: upsert_technology lookups (return None = new)
            if n <= 3:
                result.scalar_one_or_none.return_value = None
                return result
            # Call 4: get all technologies for client
            if n == 4:
                result.scalars.return_value.all.return_value = [mock_tech_wp, mock_tech_php, mock_tech_jq]
                return result
            # Remaining: upsert_cve_finding lookups (return None = new)
            result.scalar_one_or_none.return_value = None
            return result

        db.execute.side_effect = execute_side_effect

        _scan_client_cves(db, client)

        # Should have called fingerprint_site
        mock_fingerprint.assert_called_once_with("https://example.com")

        # Should have searched CVEs for each technology
        assert mock_search_cves.call_count == 3

        # Should have created alerts for CRITICAL and HIGH CVEs
        assert mock_alert.call_count == 2

        # Verify alert titles contain Portuguese severity labels
        alert_calls = mock_alert.call_args_list
        for c in alert_calls:
            title = c.kwargs.get("title", "")
            assert "CVE" in title
            assert any(word in title for word in ["critico", "alto"])

        # Should store a monitor result
        mock_store.assert_called_once()

    @patch("app.monitors.cve_scanner.store_result")
    @patch("app.monitors.cve_scanner.create_or_escalate_alert")
    @patch("app.monitors.cve_scanner.search_cves_for_technology")
    @patch("app.monitors.cve_scanner.fingerprint_site")
    def test_no_alerts_for_low_cves(
        self, mock_fingerprint, mock_search_cves, mock_alert, mock_store
    ):
        """LOW severity CVEs should NOT trigger alerts."""
        from app.monitors.cve_scanner import _scan_client_cves

        mock_fingerprint.return_value = [
            {"name": "jQuery", "version": "3.7.1", "category": "js_lib", "source": "js_detection"},
        ]
        mock_search_cves.return_value = [MOCK_CVE_LOW]

        client = MagicMock(id=1)
        client.domains = [MagicMock(domain="example.com")]

        db = MagicMock()
        # Tech upsert returns None (new)
        upsert_result = MagicMock()
        upsert_result.scalar_one_or_none.return_value = None

        mock_tech = MagicMock(id=10, name="jQuery", version="3.7.1", client_id=1)
        tech_result = MagicMock()
        tech_result.scalars.return_value.all.return_value = [mock_tech]

        call_count = [0]
        def execute_side_effect(stmt, *args, **kwargs):
            call_count[0] += 1
            stmt_str = str(stmt)
            if "technologies" in stmt_str and call_count[0] <= 1:
                return upsert_result
            if "technologies" in stmt_str:
                return tech_result
            if "cve_findings" in stmt_str:
                return upsert_result  # returns None = new finding
            return MagicMock()

        db.execute.side_effect = execute_side_effect

        _scan_client_cves(db, client)

        # Should NOT create any alerts (LOW severity)
        mock_alert.assert_not_called()

        # Should still store monitor result
        mock_store.assert_called_once()
        assert _get_store_result_status(mock_store) == "ok"

    @patch("app.monitors.cve_scanner.store_result")
    @patch("app.monitors.cve_scanner.create_or_escalate_alert")
    @patch("app.monitors.cve_scanner.search_cves_for_technology")
    @patch("app.monitors.cve_scanner.fingerprint_site")
    def test_fingerprint_error_continues(
        self, mock_fingerprint, mock_search_cves, mock_alert, mock_store
    ):
        """If fingerprint raises exception, scan should continue gracefully."""
        from app.monitors.cve_scanner import _scan_client_cves

        mock_fingerprint.side_effect = Exception("Network error")

        client = MagicMock(id=1)
        client.domains = [MagicMock(domain="unreachable.com")]

        db = MagicMock()
        # No technologies found
        tech_result = MagicMock()
        tech_result.scalars.return_value.all.return_value = []
        db.execute.return_value = tech_result

        _scan_client_cves(db, client)

        # Should still store a result even with fingerprint failure
        mock_store.assert_called_once()
        assert _get_store_result_status(mock_store) == "ok"


class TestScanAllCves:
    """Test the scan_all_cves Celery task entry point."""

    @patch("app.monitors.cve_scanner._scan_client_cves")
    @patch("app.monitors.cve_scanner.is_cve_scan_running", return_value=False)
    @patch("app.monitors.cve_scanner.should_check_client")
    @patch("app.monitors.cve_scanner.get_all_clients_with_relations")
    @patch("app.monitors.cve_scanner.get_sync_db")
    def test_scans_eligible_clients(
        self, mock_get_db, mock_get_clients, mock_should_check, mock_running, mock_scan
    ):
        """scan_all_cves should iterate clients and scan eligible ones."""
        from app.monitors.cve_scanner import scan_all_cves

        db = MagicMock()
        mock_get_db.return_value.__enter__ = MagicMock(return_value=db)
        mock_get_db.return_value.__exit__ = MagicMock(return_value=False)

        client1 = MagicMock(id=1)
        client2 = MagicMock(id=2)
        mock_get_clients.return_value = [client1, client2]

        # Client 1 is eligible, client 2 was recently scanned
        mock_should_check.side_effect = lambda db, cid, mt: cid == 1

        scan_all_cves()

        # Only client 1 should be scanned
        mock_scan.assert_called_once_with(db, client1)


class TestScanSingleClient:
    """Test the scan_single_client manual trigger task."""

    @patch("app.monitors.cve_scanner._scan_client_cves")
    @patch("app.monitors.cve_scanner.get_sync_db")
    def test_scans_single_client(self, mock_get_db, mock_scan):
        """scan_single_client should scan the specified client."""
        from app.monitors.cve_scanner import scan_single_client

        db = MagicMock()
        mock_get_db.return_value.__enter__ = MagicMock(return_value=db)
        mock_get_db.return_value.__exit__ = MagicMock(return_value=False)

        mock_client = MagicMock(id=5)
        result_mock = MagicMock()
        result_mock.scalar_one_or_none.return_value = mock_client
        db.execute.return_value = result_mock

        scan_single_client(5)

        mock_scan.assert_called_once_with(db, mock_client)

    @patch("app.monitors.cve_scanner._scan_client_cves")
    @patch("app.monitors.cve_scanner.get_sync_db")
    def test_nonexistent_client_skips(self, mock_get_db, mock_scan):
        """scan_single_client should skip if client not found."""
        from app.monitors.cve_scanner import scan_single_client

        db = MagicMock()
        mock_get_db.return_value.__enter__ = MagicMock(return_value=db)
        mock_get_db.return_value.__exit__ = MagicMock(return_value=False)

        result_mock = MagicMock()
        result_mock.scalar_one_or_none.return_value = None
        db.execute.return_value = result_mock

        scan_single_client(999)

        mock_scan.assert_not_called()
