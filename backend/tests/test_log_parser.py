"""Tests for log parser service — nginx, Apache, Cloudflare formats."""

from app.services.log_parser import (
    parse_log_line,
    parse_nginx_line,
    parse_apache_line,
    parse_cloudflare_json,
)


class TestNginxParser:
    def test_parse_standard_get(self):
        line = '93.184.216.34 - - [10/Oct/2024:13:55:36 +0000] "GET /index.html HTTP/1.1" 200 2326 "-" "Mozilla/5.0"'
        result = parse_nginx_line(line)
        assert result is not None
        assert result["remote_addr"] == "93.184.216.34"
        assert result["method"] == "GET"
        assert result["path"] == "/index.html"
        assert result["status"] == 200
        assert result["body_bytes_sent"] == 2326
        assert result["user_agent"] == "Mozilla/5.0"

    def test_parse_post_with_user_agent(self):
        line = '10.0.0.1 - admin [10/Oct/2024:14:00:00 +0000] "POST /api/data HTTP/1.1" 201 512 "https://example.com" "curl/7.68.0"'
        result = parse_nginx_line(line)
        assert result is not None
        assert result["remote_addr"] == "10.0.0.1"
        assert result["method"] == "POST"
        assert result["path"] == "/api/data"
        assert result["status"] == 201
        assert result["body_bytes_sent"] == 512
        assert result["user_agent"] == "curl/7.68.0"
        assert result["referer"] == "https://example.com"

    def test_parse_invalid_line(self):
        result = parse_nginx_line("this is garbage")
        assert result is None

    def test_parse_empty_string(self):
        result = parse_nginx_line("")
        assert result is None


class TestApacheParser:
    def test_parse_standard(self):
        line = '93.184.216.34 - - [10/Oct/2024:13:55:36 +0000] "POST /login HTTP/1.1" 401 512 "-" "curl/7.68.0"'
        result = parse_apache_line(line)
        assert result is not None
        assert result["method"] == "POST"
        assert result["status"] == 401
        assert result["remote_addr"] == "93.184.216.34"

    def test_parse_invalid(self):
        result = parse_apache_line("not a log line")
        assert result is None


class TestCloudflareParser:
    def test_parse_json(self):
        line = '{"ClientIP":"1.2.3.4","ClientRequestMethod":"GET","ClientRequestURI":"/api","EdgeResponseStatus":200,"ClientRequestUserAgent":"Bot"}'
        result = parse_cloudflare_json(line)
        assert result is not None
        assert result["remote_addr"] == "1.2.3.4"
        assert result["method"] == "GET"
        assert result["path"] == "/api"
        assert result["status"] == 200
        assert result["user_agent"] == "Bot"

    def test_parse_invalid_json(self):
        result = parse_cloudflare_json("not json")
        assert result is None

    def test_parse_missing_fields(self):
        result = parse_cloudflare_json('{"ClientIP":"1.2.3.4"}')
        # Should handle gracefully — return what it can or None
        assert result is None or isinstance(result, dict)


class TestParseLogLine:
    def test_dispatch_nginx(self):
        line = '93.184.216.34 - - [10/Oct/2024:13:55:36 +0000] "GET /index.html HTTP/1.1" 200 2326 "-" "Mozilla/5.0"'
        result = parse_log_line(line, format="nginx")
        assert result is not None
        assert result["remote_addr"] == "93.184.216.34"

    def test_dispatch_apache(self):
        line = '93.184.216.34 - - [10/Oct/2024:13:55:36 +0000] "GET / HTTP/1.1" 200 1024 "-" "Mozilla/5.0"'
        result = parse_log_line(line, format="apache")
        assert result is not None

    def test_dispatch_cloudflare(self):
        line = '{"ClientIP":"1.2.3.4","ClientRequestMethod":"GET","ClientRequestURI":"/","EdgeResponseStatus":200,"ClientRequestUserAgent":"Bot"}'
        result = parse_log_line(line, format="cloudflare")
        assert result is not None

    def test_garbage_input(self):
        result = parse_log_line("garbage", format="nginx")
        assert result is None

    def test_unknown_format(self):
        result = parse_log_line("anything", format="unknown")
        assert result is None
