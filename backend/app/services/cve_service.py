"""CVE lookup service: queries NVD API for known vulnerabilities.

VULN-01: Query NVD for CVEs matching detected technologies.
VULN-02: Classify findings by CVSS severity (LOW/MEDIUM/HIGH/CRITICAL).

Uses nvdlib for NVD API interaction. Respects rate limiting based on API key presence.
"""
import logging

import nvdlib

from app.config import settings

logger = logging.getLogger(__name__)

# Maximum CVEs to return per technology lookup
MAX_RESULTS = 50


def _classify_severity(score: float | None) -> str:
    """Map CVSS score to severity label per NVD specification."""
    if score is None:
        return "UNKNOWN"
    if score >= 9.0:
        return "CRITICAL"
    if score >= 7.0:
        return "HIGH"
    if score >= 4.0:
        return "MEDIUM"
    if score > 0.0:
        return "LOW"
    return "NONE"


def _extract_cvss(cve) -> tuple[float | None, str | None]:
    """Extract CVSS v3.1 or v3.0 score and severity from an nvdlib CVE object."""
    # Try v31 first, then v30
    score = getattr(cve, "v31score", None) or getattr(cve, "v30score", None)
    severity = getattr(cve, "v31severity", None) or getattr(cve, "v30severity", None)

    # If nvdlib provided severity, use it; otherwise classify from score
    if score is not None and severity is None:
        severity = _classify_severity(score)

    return score, severity


def _extract_description(cve) -> str:
    """Extract first English description from CVE object."""
    descriptions = getattr(cve, "descriptions", [])
    for desc in descriptions:
        lang = getattr(desc, "lang", "")
        value = getattr(desc, "value", "")
        if lang == "en" and value:
            return value
    # Fallback: return first available
    if descriptions:
        first = descriptions[0]
        return getattr(first, "value", "No description available")
    return "No description available"


def search_cves_for_technology(name: str, version: str | None = None) -> list[dict]:
    """Search NVD for CVEs matching a technology name and optional version.

    Returns list of dicts with: cve_id, description, cvss_score, cvss_severity,
    published, nvd_url.
    """
    keyword = f"{name} {version}" if version else name
    api_key = settings.NVD_API_KEY or None

    try:
        # NVD rate limits: 0.6s with key, 6s without (nvdlib default)
        # nvdlib rejects delay param when key is None, so only pass it with a valid key
        kwargs = {"keywordSearch": keyword}
        if api_key:
            kwargs["key"] = api_key
            kwargs["delay"] = 0.6
        results = nvdlib.searchCVE(**kwargs)
    except Exception as e:
        logger.error(f"NVD API error searching '{keyword}': {e}")
        return []

    cve_list: list[dict] = []
    for cve in results:
        if len(cve_list) >= MAX_RESULTS:
            break

        score, severity = _extract_cvss(cve)
        cve_id = getattr(cve, "id", "UNKNOWN")
        published = getattr(cve, "published", None)
        if published:
            published = str(published)

        cve_list.append({
            "cve_id": cve_id,
            "description": _extract_description(cve),
            "cvss_score": score,
            "cvss_severity": severity or _classify_severity(score),
            "published": published,
            "nvd_url": f"https://nvd.nist.gov/vuln/detail/{cve_id}",
        })

    logger.info(f"NVD returned {len(cve_list)} CVEs for '{keyword}'")
    return cve_list
