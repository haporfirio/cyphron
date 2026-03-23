"""Technology fingerprinting service: active HTTP probing to detect technologies.

TECH-01: Fingerprint client sites by analyzing HTTP headers, HTML content, and probing known paths.
TECH-02: Store detected technologies with name, version, category, source.

Uses sync httpx for compatibility with Celery workers.
"""
import logging
import re

import httpx

logger = logging.getLogger(__name__)

KNOWN_PATHS: dict[str, list[str]] = {
    "WordPress": ["/wp-admin/", "/wp-login.php", "/wp-content/"],
    "Joomla": ["/administrator/", "/components/"],
    "Drupal": ["/core/misc/drupal.js", "/sites/default/"],
    "Magento": ["/skin/frontend/", "/js/mage/"],
    "Laravel": ["/vendor/laravel/"],
}

HEADER_SIGNATURES: dict[str, dict[re.Pattern, tuple[str, str]]] = {
    "X-Powered-By": {
        re.compile(r"PHP/(\S+)"): ("PHP", "language"),
        re.compile(r"ASP\.NET"): ("ASP.NET", "framework"),
        re.compile(r"Express"): ("Express", "framework"),
    },
    "Server": {
        re.compile(r"nginx/(\S+)"): ("nginx", "server"),
        re.compile(r"Apache/(\S+)"): ("Apache", "server"),
        re.compile(r"cloudflare", re.I): ("Cloudflare", "server"),
    },
    "X-Generator": {
        re.compile(r"WordPress\s*([\d.]+)?"): ("WordPress", "cms"),
        re.compile(r"Drupal\s*([\d.]+)?"): ("Drupal", "cms"),
    },
}

JS_PATTERNS: list[tuple[re.Pattern, str, str]] = [
    (re.compile(r"jquery[.-](\d+\.\d+\.\d+)", re.I), "jQuery", "js_lib"),
    (re.compile(r"react[.-](?:dom[.-])?(\d+\.\d+\.\d+)", re.I), "React", "js_lib"),
    (re.compile(r"vue[.-](\d+\.\d+\.\d+)", re.I), "Vue.js", "js_lib"),
    (re.compile(r"angular[.-](\d+\.\d+\.\d+)", re.I), "Angular", "js_lib"),
    (re.compile(r"bootstrap[.-](\d+\.\d+\.\d+)", re.I), "Bootstrap", "js_lib"),
]

META_PATTERNS: list[tuple[re.Pattern, str, str]] = [
    (re.compile(r'<meta\s+name="generator"\s+content="WordPress\s*([\d.]*)"', re.I), "WordPress", "cms"),
    (re.compile(r'<meta\s+name="generator"\s+content="Joomla!\s*([\d.]*)"', re.I), "Joomla", "cms"),
    (re.compile(r'<meta\s+name="generator"\s+content="Drupal\s*([\d.]*)"', re.I), "Drupal", "cms"),
]

# Source priority: higher index = higher confidence
_SOURCE_PRIORITY = {
    "path_probe": 0,
    "js_detection": 1,
    "html_meta": 2,
    "header": 3,
}


def fingerprint_site(url: str) -> list[dict]:
    """Actively probe a URL to detect technologies.

    Returns list of dicts: [{"name": str, "version": str|None, "category": str, "source": str}]
    """
    results: list[dict] = []

    try:
        response = httpx.get(url, timeout=15.0, follow_redirects=True)
    except httpx.HTTPError as e:
        logger.warning(f"Fingerprint HTTP error for {url}: {e}")
        return results

    # 1. Analyze headers
    results.extend(_analyze_headers(response.headers))

    # 2. Analyze HTML meta tags
    body = response.text
    results.extend(_analyze_meta_tags(body))

    # 3. Analyze JS library references
    results.extend(_analyze_js_patterns(body))

    # 4. Probe known paths
    base_url = _extract_base_url(url)
    results.extend(_probe_known_paths(base_url))

    # Deduplicate by (name, version), keeping highest-confidence source
    return _deduplicate(results)


def _analyze_headers(headers: httpx.Headers) -> list[dict]:
    """Extract technologies from HTTP response headers."""
    found: list[dict] = []
    for header_name, signatures in HEADER_SIGNATURES.items():
        value = headers.get(header_name, "")
        if not value:
            continue
        for pattern, (tech_name, category) in signatures.items():
            match = pattern.search(value)
            if match:
                version = match.group(1) if match.lastindex and match.lastindex >= 1 else None
                found.append({
                    "name": tech_name,
                    "version": version,
                    "category": category,
                    "source": "header",
                })
    return found


def _analyze_meta_tags(body: str) -> list[dict]:
    """Extract technologies from HTML meta generator tags."""
    found: list[dict] = []
    for pattern, tech_name, category in META_PATTERNS:
        match = pattern.search(body)
        if match:
            version = match.group(1) if match.group(1) else None
            found.append({
                "name": tech_name,
                "version": version,
                "category": category,
                "source": "html_meta",
            })
    return found


def _analyze_js_patterns(body: str) -> list[dict]:
    """Detect JS libraries from script src attributes and inline references."""
    found: list[dict] = []
    for pattern, tech_name, category in JS_PATTERNS:
        match = pattern.search(body)
        if match:
            version = match.group(1) if match.lastindex and match.lastindex >= 1 else None
            found.append({
                "name": tech_name,
                "version": version,
                "category": category,
                "source": "js_detection",
            })
    return found


def _probe_known_paths(base_url: str) -> list[dict]:
    """Probe known CMS/framework paths to detect technologies."""
    found: list[dict] = []
    for tech_name, paths in KNOWN_PATHS.items():
        for path in paths:
            try:
                resp = httpx.get(
                    f"{base_url}{path}",
                    timeout=5.0,
                    follow_redirects=True,
                )
                if resp.status_code in (200, 301, 302, 303, 307, 308):
                    found.append({
                        "name": tech_name,
                        "version": None,
                        "category": "cms",
                        "source": "path_probe",
                    })
                    break  # One hit is enough per technology
            except httpx.HTTPError:
                continue
    return found


def _extract_base_url(url: str) -> str:
    """Extract scheme + host from a URL."""
    from urllib.parse import urlparse
    parsed = urlparse(url)
    return f"{parsed.scheme}://{parsed.netloc}"


def _deduplicate(results: list[dict]) -> list[dict]:
    """Deduplicate by (name, version), keeping highest-confidence source."""
    seen: dict[tuple[str, str | None], dict] = {}
    for item in results:
        key = (item["name"], item["version"])
        if key not in seen:
            seen[key] = item
        else:
            existing_priority = _SOURCE_PRIORITY.get(seen[key]["source"], -1)
            new_priority = _SOURCE_PRIORITY.get(item["source"], -1)
            if new_priority > existing_priority:
                seen[key] = item
    return list(seen.values())
