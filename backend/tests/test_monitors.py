"""Tests for all 4 monitor tasks: uptime, SSL, domain, blacklist.

Uses unittest.mock.patch to mock external dependencies (httpx, socket, whois, pydnsbl).
Also mocks telegram_service to prevent actual HTTP calls.
"""
import datetime
from unittest.mock import patch, MagicMock, PropertyMock

import pytest


def _get_store_result_status(mock_store):
    """Extract 'status' from store_result call, handling both positional and keyword args.
    store_result(db, client_id, monitor_type, target, status, ...) -- status is arg[4]
    or store_result(db, client_id=..., ..., status=..., ...) -- status is in kwargs.
    """
    args, kwargs = mock_store.call_args
    if "status" in kwargs:
        return kwargs["status"]
    # positional: db=0, client_id=1, monitor_type=2, target=3, status=4
    return args[4]


# ---------- Uptime Monitor Tests ----------

class TestUptimeMonitor:
    """Tests for backend/app/monitors/uptime.py"""

    @patch("app.monitors.uptime.auto_resolve_alerts")
    @patch("app.monitors.uptime.create_or_escalate_alert")
    @patch("app.monitors.uptime.store_result")
    @patch("app.monitors.uptime.httpx.get")
    def test_uptime_check_healthy_endpoint(self, mock_get, mock_store, mock_alert, mock_resolve):
        """Healthy endpoint (200, 100ms) should store 'up', auto-resolve alerts, not create new alert."""
        from app.monitors.uptime import _check_single_endpoint

        # Mock httpx response: 200 OK in 100ms
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.elapsed = MagicMock()
        mock_response.elapsed.total_seconds.return_value = 0.1  # 100ms
        mock_get.return_value = mock_response

        client = MagicMock(id=1)
        endpoint = MagicMock(url="https://example.com/health")

        db = MagicMock()
        _check_single_endpoint(db, client, endpoint)

        # Should store result with status="up"
        mock_store.assert_called_once()
        assert _get_store_result_status(mock_store) == "up"

        # Should NOT create alert
        mock_alert.assert_not_called()

        # Should auto-resolve any existing alerts
        assert mock_resolve.call_count == 2  # uptime_down and uptime_slow

    @patch("app.monitors.uptime.auto_resolve_alerts")
    @patch("app.monitors.uptime.create_or_escalate_alert")
    @patch("app.monitors.uptime.store_result")
    @patch("app.monitors.uptime.httpx.get")
    def test_uptime_check_down_endpoint(self, mock_get, mock_store, mock_alert, mock_resolve):
        """Endpoint that raises RequestError should create 'fora do ar' alert."""
        from app.monitors.uptime import _check_single_endpoint
        import httpx

        mock_get.side_effect = httpx.RequestError("Connection refused")

        client = MagicMock(id=1)
        endpoint = MagicMock(url="https://down.example.com")

        db = MagicMock()
        _check_single_endpoint(db, client, endpoint)

        # Should store result with status="down"
        mock_store.assert_called_once()
        assert _get_store_result_status(mock_store) == "down"

        # Should create alert with "fora do ar"
        mock_alert.assert_called_once()
        alert_kwargs = mock_alert.call_args[1]
        assert "fora do ar" in alert_kwargs["title"]

        # Should NOT auto-resolve
        mock_resolve.assert_not_called()

    @patch("app.monitors.uptime.auto_resolve_alerts")
    @patch("app.monitors.uptime.create_or_escalate_alert")
    @patch("app.monitors.uptime.store_result")
    @patch("app.monitors.uptime.httpx.get")
    def test_uptime_check_slow_endpoint(self, mock_get, mock_store, mock_alert, mock_resolve):
        """Endpoint returning 200 but taking 3000ms should create 'lento' alert."""
        from app.monitors.uptime import _check_single_endpoint

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.elapsed = MagicMock()
        mock_response.elapsed.total_seconds.return_value = 3.0  # 3000ms
        mock_get.return_value = mock_response

        client = MagicMock(id=1)
        endpoint = MagicMock(url="https://slow.example.com")

        db = MagicMock()
        _check_single_endpoint(db, client, endpoint)

        # Should store result with status="up" (it responded successfully)
        mock_store.assert_called_once()
        assert _get_store_result_status(mock_store) == "up"

        # Should create alert with "lento"
        mock_alert.assert_called_once()
        alert_kwargs = mock_alert.call_args[1]
        assert "lento" in alert_kwargs["title"]
        assert "2000" in alert_kwargs["description"]

    @patch("app.monitors.uptime._check_single_endpoint")
    @patch("app.monitors.uptime.should_check_client", return_value=False)
    @patch("app.monitors.uptime.get_all_clients_with_relations")
    @patch("app.monitors.uptime.get_sync_db")
    def test_uptime_skips_recently_checked_client(self, mock_db, mock_clients, mock_should, mock_check):
        """When should_check_client returns False, _check_single_endpoint should never be called."""
        from app.monitors.uptime import check_all_endpoints

        # Set up context manager mock
        db_mock = MagicMock()
        mock_db.return_value.__enter__ = MagicMock(return_value=db_mock)
        mock_db.return_value.__exit__ = MagicMock(return_value=False)

        client = MagicMock(id=1, endpoints=[MagicMock(url="https://example.com")])
        mock_clients.return_value = [client]

        check_all_endpoints()

        mock_should.assert_called_once_with(db_mock, 1, "uptime")
        mock_check.assert_not_called()


# ---------- SSL Monitor Tests ----------

class TestSSLMonitor:
    """Tests for backend/app/monitors/ssl_monitor.py"""

    @patch("app.monitors.ssl_monitor.auto_resolve_alerts")
    @patch("app.monitors.ssl_monitor.create_or_escalate_alert")
    @patch("app.monitors.ssl_monitor.store_result")
    @patch("app.monitors.ssl_monitor.get_ssl_expiry")
    def test_ssl_check_expiry_warning(self, mock_expiry, mock_store, mock_alert, mock_resolve):
        """Certificate expiring in 20 days should trigger 30-day threshold alert."""
        from app.monitors.ssl_monitor import _check_single_certificate

        mock_expiry.return_value = {
            "expiry_date": "2026-04-10T00:00:00",
            "days_remaining": 20,
            "issuer": "Let's Encrypt",
        }

        client = MagicMock(id=1)
        db = MagicMock()

        _check_single_certificate(db, client, "example.com")

        # Should store with status="warning" (14 < 20 <= 30)
        mock_store.assert_called_once()
        assert _get_store_result_status(mock_store) == "warning"

        # Should create alert for 30-day threshold
        mock_alert.assert_called_once()
        alert_args, alert_kwargs = mock_alert.call_args
        # create_or_escalate_alert(db, client.id, alert_type, domain, title=..., ...)
        assert alert_args[2] == "ssl_expiry_30d"
        assert "30 dias" in alert_kwargs["title"]

    @patch("app.monitors.ssl_monitor.auto_resolve_alerts")
    @patch("app.monitors.ssl_monitor.create_or_escalate_alert")
    @patch("app.monitors.ssl_monitor.store_result")
    @patch("app.monitors.ssl_monitor.get_ssl_expiry")
    def test_ssl_check_healthy_cert(self, mock_expiry, mock_store, mock_alert, mock_resolve):
        """Certificate with 90 days remaining should auto-resolve, not alert."""
        from app.monitors.ssl_monitor import _check_single_certificate

        mock_expiry.return_value = {
            "expiry_date": "2026-06-19T00:00:00",
            "days_remaining": 90,
            "issuer": "DigiCert",
        }

        client = MagicMock(id=1)
        db = MagicMock()

        _check_single_certificate(db, client, "healthy.example.com")

        mock_store.assert_called_once()
        assert _get_store_result_status(mock_store) == "ok"
        mock_alert.assert_not_called()
        assert mock_resolve.call_count == 3  # One for each threshold level


# ---------- Domain Monitor Tests ----------

class TestDomainMonitor:
    """Tests for backend/app/monitors/domain_monitor.py"""

    def test_domain_registro_br_parsing(self):
        """_parse_registro_br_expiry should parse 'expires:     20271215' format."""
        from app.monitors.domain_monitor import _parse_registro_br_expiry

        result = _parse_registro_br_expiry("expires:     20271215")
        assert result == datetime.datetime(2027, 12, 15)

    def test_domain_registro_br_parsing_dashed(self):
        """_parse_registro_br_expiry should parse 'expires: 2027-12-15' format."""
        from app.monitors.domain_monitor import _parse_registro_br_expiry

        result = _parse_registro_br_expiry("expires: 2027-12-15")
        assert result == datetime.datetime(2027, 12, 15)

    def test_domain_registro_br_parsing_no_match(self):
        """_parse_registro_br_expiry should return None for unrecognized format."""
        from app.monitors.domain_monitor import _parse_registro_br_expiry

        result = _parse_registro_br_expiry("some random text without expiry")
        assert result is None

    @patch("app.monitors.domain_monitor.auto_resolve_alerts")
    @patch("app.monitors.domain_monitor.create_or_escalate_alert")
    @patch("app.monitors.domain_monitor.store_result")
    @patch("app.monitors.domain_monitor.get_domain_expiry")
    def test_domain_check_expiry_alert(self, mock_expiry, mock_store, mock_alert, mock_resolve):
        """Domain expiring in 25 days should trigger 30-day threshold alert."""
        from app.monitors.domain_monitor import _check_single_domain

        mock_expiry.return_value = {
            "expiry_date": "2026-04-15T00:00:00",
            "days_remaining": 25,
            "registrar": "Registro.br",
        }

        client = MagicMock(id=1)
        db = MagicMock()

        _check_single_domain(db, client, "empresa.com.br")

        mock_store.assert_called_once()
        assert _get_store_result_status(mock_store) == "warning"

        mock_alert.assert_called_once()
        alert_args, alert_kwargs = mock_alert.call_args
        assert alert_args[2] == "domain_expiry_30d"
        assert "30 dias" in alert_kwargs["title"]


# ---------- Blacklist Monitor Tests ----------

class TestBlacklistMonitor:
    """Tests for backend/app/monitors/blacklist.py"""

    @patch("app.monitors.blacklist.auto_resolve_alerts")
    @patch("app.monitors.blacklist.create_or_escalate_alert")
    @patch("app.monitors.blacklist.store_result")
    @patch("app.monitors.blacklist._check_ip_with_dnsbl")
    def test_blacklist_clean_ip(self, mock_dnsbl, mock_store, mock_alert, mock_resolve):
        """Clean IP should store 'clean', auto-resolve, not alert."""
        from app.monitors.blacklist import _check_single_ip

        mock_result = MagicMock()
        mock_result.blacklisted = False
        mock_result.detected_by = []
        mock_dnsbl.return_value = mock_result

        client = MagicMock(id=1)
        checker = MagicMock()
        db = MagicMock()

        _check_single_ip(db, checker, client, "1.2.3.4")

        mock_store.assert_called_once()
        assert _get_store_result_status(mock_store) == "clean"

        mock_alert.assert_not_called()
        mock_resolve.assert_called_once()

    @patch("app.monitors.blacklist.auto_resolve_alerts")
    @patch("app.monitors.blacklist.create_or_escalate_alert")
    @patch("app.monitors.blacklist.store_result")
    @patch("app.monitors.blacklist._check_ip_with_dnsbl")
    def test_blacklist_listed_ip(self, mock_dnsbl, mock_store, mock_alert, mock_resolve):
        """Listed IP should create 'listado em blacklist' alert."""
        from app.monitors.blacklist import _check_single_ip

        mock_result = MagicMock()
        mock_result.blacklisted = True
        mock_result.detected_by = [MagicMock(__str__=lambda s: "zen.spamhaus.org")]
        mock_dnsbl.return_value = mock_result

        client = MagicMock(id=1)
        checker = MagicMock()
        db = MagicMock()

        _check_single_ip(db, checker, client, "5.6.7.8")

        mock_store.assert_called_once()
        assert _get_store_result_status(mock_store) == "listed"

        mock_alert.assert_called_once()
        alert_kwargs = mock_alert.call_args[1]
        assert "listado em blacklist" in alert_kwargs["title"]
        assert "5.6.7.8" in alert_kwargs["title"]

        mock_resolve.assert_not_called()

    @patch("app.monitors.blacklist._check_single_ip")
    @patch("app.monitors.blacklist.resolve_domain_ips", return_value=["1.2.3.4"])
    @patch("app.monitors.blacklist.should_check_client", return_value=False)
    @patch("app.monitors.blacklist.get_all_clients_with_relations")
    @patch("app.monitors.blacklist.get_sync_db")
    @patch("app.monitors.blacklist.DNSBLIpChecker")
    def test_blacklist_skips_recently_checked_client(self, mock_checker_cls, mock_db, mock_clients, mock_should, mock_resolve, mock_check):
        """When should_check_client returns False, no IPs should be checked."""
        from app.monitors.blacklist import check_all_ips

        db_mock = MagicMock()
        mock_db.return_value.__enter__ = MagicMock(return_value=db_mock)
        mock_db.return_value.__exit__ = MagicMock(return_value=False)

        client = MagicMock(id=1, domains=[MagicMock(domain="example.com")])
        mock_clients.return_value = [client]

        check_all_ips()

        mock_should.assert_called_once_with(db_mock, 1, "blacklist")
        mock_check.assert_not_called()
