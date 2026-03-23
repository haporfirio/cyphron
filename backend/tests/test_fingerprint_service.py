"""Tests for fingerprint_service: technology detection via HTTP probing."""
from unittest.mock import patch, MagicMock

import httpx
import pytest

from app.services.fingerprint_service import (
    fingerprint_site,
    _analyze_headers,
    _analyze_meta_tags,
    _analyze_js_patterns,
    _deduplicate,
)


def _make_response(
    status_code: int = 200,
    headers: dict | None = None,
    text: str = "",
    url: str = "https://example.com",
) -> httpx.Response:
    """Create a mock httpx.Response."""
    resp = httpx.Response(
        status_code=status_code,
        headers=headers or {},
        text=text,
        request=httpx.Request("GET", url),
    )
    return resp


class TestAnalyzeHeaders:
    def test_detects_nginx(self):
        headers = httpx.Headers({"server": "nginx/1.24.0"})
        result = _analyze_headers(headers)
        assert any(t["name"] == "nginx" and t["version"] == "1.24.0" for t in result)

    def test_detects_apache(self):
        headers = httpx.Headers({"server": "Apache/2.4.57"})
        result = _analyze_headers(headers)
        assert any(t["name"] == "Apache" and t["version"] == "2.4.57" for t in result)

    def test_detects_php(self):
        headers = httpx.Headers({"x-powered-by": "PHP/8.2.1"})
        result = _analyze_headers(headers)
        assert any(t["name"] == "PHP" and t["version"] == "8.2.1" for t in result)

    def test_detects_cloudflare(self):
        headers = httpx.Headers({"server": "cloudflare"})
        result = _analyze_headers(headers)
        assert any(t["name"] == "Cloudflare" for t in result)

    def test_no_match_returns_empty(self):
        headers = httpx.Headers({"content-type": "text/html"})
        result = _analyze_headers(headers)
        assert result == []


class TestAnalyzeMetaTags:
    def test_detects_wordpress(self):
        html = '<meta name="generator" content="WordPress 6.4.2">'
        result = _analyze_meta_tags(html)
        assert any(t["name"] == "WordPress" and t["version"] == "6.4.2" for t in result)

    def test_detects_joomla(self):
        html = '<meta name="generator" content="Joomla! 4.3">'
        result = _analyze_meta_tags(html)
        assert any(t["name"] == "Joomla" and t["version"] == "4.3" for t in result)

    def test_detects_drupal_no_version(self):
        html = '<meta name="generator" content="Drupal">'
        result = _analyze_meta_tags(html)
        assert any(t["name"] == "Drupal" and t["version"] is None for t in result)


class TestAnalyzeJsPatterns:
    def test_detects_jquery(self):
        html = '<script src="/js/jquery-3.7.1.min.js"></script>'
        result = _analyze_js_patterns(html)
        assert any(t["name"] == "jQuery" and t["version"] == "3.7.1" for t in result)

    def test_detects_react(self):
        html = '<script src="/js/react-dom-18.2.0.production.min.js"></script>'
        result = _analyze_js_patterns(html)
        assert any(t["name"] == "React" and t["version"] == "18.2.0" for t in result)

    def test_detects_bootstrap(self):
        html = '<link href="/css/bootstrap-5.3.2.min.css">'
        result = _analyze_js_patterns(html)
        assert any(t["name"] == "Bootstrap" and t["version"] == "5.3.2" for t in result)


class TestDeduplicate:
    def test_removes_duplicates_keeps_highest_priority(self):
        items = [
            {"name": "WordPress", "version": "6.4", "category": "cms", "source": "path_probe"},
            {"name": "WordPress", "version": "6.4", "category": "cms", "source": "html_meta"},
        ]
        result = _deduplicate(items)
        assert len(result) == 1
        assert result[0]["source"] == "html_meta"  # higher priority

    def test_keeps_different_versions(self):
        items = [
            {"name": "jQuery", "version": "3.7.1", "category": "js_lib", "source": "js_detection"},
            {"name": "jQuery", "version": "2.1.0", "category": "js_lib", "source": "js_detection"},
        ]
        result = _deduplicate(items)
        assert len(result) == 2


class TestFingerprintSite:
    @patch("app.services.fingerprint_service.httpx.get")
    def test_wordpress_site(self, mock_get):
        """Test full fingerprint of a WordPress site."""
        # Main page response
        main_response = _make_response(
            headers={
                "server": "nginx/1.24.0",
                "x-powered-by": "PHP/8.2.1",
            },
            text='''
            <html>
            <head>
                <meta name="generator" content="WordPress 6.4.2">
                <script src="/wp-includes/js/jquery/jquery-3.7.1.min.js"></script>
            </head>
            <body>Hello</body>
            </html>
            ''',
        )
        # Path probe responses: wp-admin returns 302, others 404
        probe_302 = _make_response(status_code=302)
        probe_404 = _make_response(status_code=404)

        def side_effect(url, **kwargs):
            if "/wp-admin/" in url:
                return probe_302
            if "/wp-" in url or "/wp-content/" in url:
                return probe_404
            if any(p in url for p in ["/administrator/", "/components/", "/core/", "/sites/",
                                       "/skin/", "/js/mage/", "/vendor/"]):
                return probe_404
            return main_response

        mock_get.side_effect = side_effect

        result = fingerprint_site("https://example.com")

        names = {t["name"] for t in result}
        assert "nginx" in names
        assert "PHP" in names
        assert "WordPress" in names
        assert "jQuery" in names

    @patch("app.services.fingerprint_service.httpx.get")
    def test_connection_error_returns_empty(self, mock_get):
        """Test graceful handling of connection errors."""
        mock_get.side_effect = httpx.ConnectError("Connection refused")
        result = fingerprint_site("https://unreachable.example.com")
        assert result == []

    @patch("app.services.fingerprint_service.httpx.get")
    def test_timeout_returns_empty(self, mock_get):
        """Test graceful handling of timeout."""
        mock_get.side_effect = httpx.TimeoutException("Timed out")
        result = fingerprint_site("https://slow.example.com")
        assert result == []
