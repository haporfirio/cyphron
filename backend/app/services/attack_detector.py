"""Attack detection pipeline — regex-based pattern detection for security log analysis.

Each detector is a pure function: detect_X(entry, config) -> dict | None
Returns a structured detection dict or None if no attack detected.

DETECTORS list contains single-entry detectors only.
detect_brute_force and detect_geo_anomaly are separate (need aggregated data / geo resolution).
"""

from __future__ import annotations

import re

# ---------------------------------------------------------------------------
# SQLi patterns (OWASP CRS inspired)
# ---------------------------------------------------------------------------
SQLI_PATTERNS = [
    re.compile(r"union\s+(all\s+)?select", re.IGNORECASE),
    re.compile(r"select\s+.+\s+from\s+.+\s+where", re.IGNORECASE),
    re.compile(r"insert\s+into\s+.+\s+values", re.IGNORECASE),
    re.compile(r"delete\s+from", re.IGNORECASE),
    re.compile(r"drop\s+(table|database)", re.IGNORECASE),
    re.compile(r";\s*(select|insert|update|delete|drop|alter|create|exec)", re.IGNORECASE),
    re.compile(r"['\"]\s*(or|and)\s+['\"]?\d*['\"]?\s*=\s*['\"]?\d*['\"]?", re.IGNORECASE),
    re.compile(r"(--|#|/\*)", re.IGNORECASE),
    re.compile(r"(benchmark|sleep|waitfor\s+delay)\s*\(", re.IGNORECASE),
]

# ---------------------------------------------------------------------------
# XSS patterns
# ---------------------------------------------------------------------------
XSS_PATTERNS = [
    re.compile(r"<\s*script", re.IGNORECASE),
    re.compile(r"javascript\s*:", re.IGNORECASE),
    re.compile(r"on\w+\s*=\s*[\"']", re.IGNORECASE),
    re.compile(r"document\.cookie", re.IGNORECASE),
    re.compile(r"String\.fromCharCode", re.IGNORECASE),
]

# ---------------------------------------------------------------------------
# Path traversal patterns
# ---------------------------------------------------------------------------
TRAVERSAL_PATTERNS = [
    re.compile(r"\.\./"),
    re.compile(r"\.\.\\"),
    re.compile(r"/etc/(passwd|shadow|hosts)"),
    re.compile(r"/proc/self"),
    re.compile(r"/windows/system32", re.IGNORECASE),
    re.compile(r"\.(bak|env|git|htaccess|htpasswd)(\s|$|[?#])"),
    re.compile(r"wp-config\.php", re.IGNORECASE),
]

# ---------------------------------------------------------------------------
# SSRF patterns — internal/metadata IPs in URL params
# ---------------------------------------------------------------------------
SSRF_PATTERNS = [
    re.compile(r"169\.254\.169\.254"),
    re.compile(r"127\.0\.0\.1"),
    re.compile(r"localhost", re.IGNORECASE),
    re.compile(r"(^|[=&?])url=.*https?://(10\.\d{1,3}\.\d{1,3}\.\d{1,3})"),
    re.compile(r"(^|[=&?])url=.*https?://(172\.(1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})"),
    re.compile(r"(^|[=&?])url=.*https?://(192\.168\.\d{1,3}\.\d{1,3})"),
]

# ---------------------------------------------------------------------------
# Malicious user-agent strings
# ---------------------------------------------------------------------------
MALICIOUS_UA_LIST = [
    "sqlmap", "nikto", "nmap", "masscan", "dirbuster", "gobuster",
    "wpscan", "hydra", "nuclei", "acunetix", "nessus", "w3af",
    "arachni", "zgrab", "censys",
]

_MALICIOUS_UA_RE = re.compile(
    r"|".join(re.escape(ua) for ua in MALICIOUS_UA_LIST),
    re.IGNORECASE,
)


# ---------------------------------------------------------------------------
# Detection result builder
# ---------------------------------------------------------------------------
def _make_detection(
    *,
    type: str,
    severity: str,
    source_ip: str,
    path: str = "",
    description: str = "",
    matched_pattern: str = "",
) -> dict:
    return {
        "type": type,
        "severity": severity,
        "source_ip": source_ip,
        "path": path,
        "description": description,
        "matched_pattern": matched_pattern,
    }


# ---------------------------------------------------------------------------
# Individual detectors
# ---------------------------------------------------------------------------

def detect_sqli(entry: dict, config: dict) -> dict | None:
    """Detect SQL injection patterns in request path."""
    path = entry.get("path", "")
    for pattern in SQLI_PATTERNS:
        m = pattern.search(path)
        if m:
            return _make_detection(
                type="sqli",
                severity="high",
                source_ip=entry.get("remote_addr", ""),
                path=path,
                description=f"SQL injection pattern detected: {m.group()}",
                matched_pattern=pattern.pattern,
            )
    return None


def detect_xss(entry: dict, config: dict) -> dict | None:
    """Detect XSS patterns in request path."""
    path = entry.get("path", "")
    for pattern in XSS_PATTERNS:
        m = pattern.search(path)
        if m:
            return _make_detection(
                type="xss",
                severity="high",
                source_ip=entry.get("remote_addr", ""),
                path=path,
                description=f"XSS pattern detected: {m.group()}",
                matched_pattern=pattern.pattern,
            )
    return None


def detect_traversal(entry: dict, config: dict) -> dict | None:
    """Detect path traversal patterns in request path."""
    path = entry.get("path", "")
    for pattern in TRAVERSAL_PATTERNS:
        m = pattern.search(path)
        if m:
            return _make_detection(
                type="traversal",
                severity="high",
                source_ip=entry.get("remote_addr", ""),
                path=path,
                description=f"Path traversal pattern detected: {m.group()}",
                matched_pattern=pattern.pattern,
            )
    return None


def detect_ssrf(entry: dict, config: dict) -> dict | None:
    """Detect SSRF patterns (internal IPs, metadata endpoints) in request path."""
    path = entry.get("path", "")
    for pattern in SSRF_PATTERNS:
        m = pattern.search(path)
        if m:
            return _make_detection(
                type="ssrf",
                severity="high",
                source_ip=entry.get("remote_addr", ""),
                path=path,
                description=f"SSRF pattern detected: {m.group()}",
                matched_pattern=pattern.pattern,
            )
    return None


def detect_malicious_ua(entry: dict, config: dict) -> dict | None:
    """Detect known malicious user-agent strings."""
    ua = entry.get("user_agent", "")
    if not ua:
        return None
    m = _MALICIOUS_UA_RE.search(ua)
    if m:
        return _make_detection(
            type="malicious_ua",
            severity="info",
            source_ip=entry.get("remote_addr", ""),
            path=entry.get("path", ""),
            description=f"Malicious user-agent detected: {m.group()}",
            matched_pattern=m.group(),
        )
    return None


def detect_brute_force(entries: list[dict], config: dict) -> dict | None:
    """Detect brute force attempts from aggregated failed auth entries.

    Operates on a list of entries (not single entry).
    Config keys: threshold (int), window_minutes (int).
    """
    threshold = config.get("threshold", 10)
    if len(entries) < threshold:
        return None

    # All entries should be from the same IP (caller filters)
    source_ip = entries[0].get("remote_addr", "") if entries else ""

    return _make_detection(
        type="brute_force",
        severity="critical",
        source_ip=source_ip,
        path=entries[0].get("path", "") if entries else "",
        description=f"Brute force detected: {len(entries)} failed attempts (threshold: {threshold})",
        matched_pattern=f">={threshold} 401s",
    )


def detect_geo_anomaly(entry: dict, config: dict) -> dict | None:
    """Detect geographic anomaly — access from unexpected country.

    Returns None if no expected_countries configured.
    """
    expected = config.get("expected_countries")
    if not expected:
        return None

    country = entry.get("country_code", "")
    if not country or country in expected:
        return None

    return _make_detection(
        type="geo_anomaly",
        severity="info",
        source_ip=entry.get("remote_addr", ""),
        path=entry.get("path", ""),
        description=f"Access from unexpected country: {country} (expected: {', '.join(expected)})",
        matched_pattern=country,
    )


# ---------------------------------------------------------------------------
# Detector registry — single-entry detectors only
# ---------------------------------------------------------------------------
DETECTORS = [detect_sqli, detect_xss, detect_traversal, detect_ssrf, detect_malicious_ua]


def analyze_log_entry(entry: dict, config: dict) -> list[dict]:
    """Run all single-entry DETECTORS on an entry, return list of detections."""
    results = []
    for detector in DETECTORS:
        detection = detector(entry, config)
        if detection is not None:
            results.append(detection)
    return results
