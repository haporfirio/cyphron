"""Log parser service — parses nginx combined, Apache combined, and Cloudflare JSON formats.

All parsers return a normalized dict with keys:
  remote_addr, method, path, status (int), body_bytes_sent (int),
  user_agent, referer, logged_at (str or None)
"""

from __future__ import annotations

import json
import re

# Nginx combined and Apache combined share the same format:
# $remote_addr - $remote_user [$time_local] "$request" $status $body_bytes_sent "$referer" "$user_agent"
_COMBINED_RE = re.compile(
    r'(?P<remote_addr>\S+) - (?P<remote_user>\S+) '
    r'\[(?P<time_local>[^\]]+)\] '
    r'"(?P<method>\S+) (?P<path>\S+) (?P<protocol>\S+)" '
    r'(?P<status>\d{3}) (?P<body_bytes_sent>\d+) '
    r'"(?P<referer>[^"]*)" '
    r'"(?P<user_agent>[^"]*)"'
)

# Cloudflare JSON field mapping to normalized keys
_CF_FIELD_MAP = {
    "ClientIP": "remote_addr",
    "ClientRequestMethod": "method",
    "ClientRequestURI": "path",
    "EdgeResponseStatus": "status",
    "ClientRequestUserAgent": "user_agent",
}

# Required Cloudflare fields for a valid entry
_CF_REQUIRED = {"ClientIP", "ClientRequestMethod", "ClientRequestURI", "EdgeResponseStatus", "ClientRequestUserAgent"}


def parse_nginx_line(line: str) -> dict | None:
    """Parse an nginx combined log line into a normalized dict."""
    return _parse_combined(line)


def parse_apache_line(line: str) -> dict | None:
    """Parse an Apache combined log line into a normalized dict."""
    return _parse_combined(line)


def parse_cloudflare_json(line: str) -> dict | None:
    """Parse a Cloudflare JSON log line into a normalized dict."""
    try:
        data = json.loads(line)
    except (json.JSONDecodeError, TypeError):
        return None

    if not _CF_REQUIRED.issubset(data.keys()):
        return None

    return {
        "remote_addr": data["ClientIP"],
        "method": data["ClientRequestMethod"],
        "path": data["ClientRequestURI"],
        "status": int(data["EdgeResponseStatus"]),
        "body_bytes_sent": int(data.get("EdgeResponseBytes", 0)),
        "user_agent": data["ClientRequestUserAgent"],
        "referer": data.get("ClientRequestReferer", "-"),
        "logged_at": data.get("EdgeStartTimestamp"),
    }


def parse_log_line(line: str, format: str) -> dict | None:
    """Dispatch to the correct parser based on format.

    Supported formats: 'nginx', 'apache', 'cloudflare'.
    Returns None for unknown formats or invalid lines.
    """
    parsers = {
        "nginx": parse_nginx_line,
        "apache": parse_apache_line,
        "cloudflare": parse_cloudflare_json,
    }
    parser = parsers.get(format)
    if parser is None:
        return None
    return parser(line)


def _parse_combined(line: str) -> dict | None:
    """Parse a combined (nginx/Apache) log line."""
    if not line:
        return None
    m = _COMBINED_RE.match(line)
    if not m:
        return None
    return {
        "remote_addr": m.group("remote_addr"),
        "remote_user": m.group("remote_user"),
        "method": m.group("method"),
        "path": m.group("path"),
        "protocol": m.group("protocol"),
        "status": int(m.group("status")),
        "body_bytes_sent": int(m.group("body_bytes_sent")),
        "referer": m.group("referer"),
        "user_agent": m.group("user_agent"),
        "logged_at": m.group("time_local"),
    }
