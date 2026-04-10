"""Shared health indicator computation functions.

Extracted from backend/app/api/dashboard.py (Phase 10) so both operator
and client dashboard endpoints can compute indicators without duplication.
Threshold rules per D-08/D-09: see operator dashboard docstring.
"""
import logging

logger = logging.getLogger(__name__)


def compute_uptime_indicator(uptime_pct: float | None, avg_response_ms: float, has_data: bool) -> dict:
    """Compute uptime health indicator from metrics."""
    if not has_data or uptime_pct is None:
        return {"status": "pending", "label": "Aguardando", "value": None, "details": None}

    if uptime_pct == 0:
        return {
            "status": "crit",
            "label": "Fora do ar",
            "value": "Fora do ar",
            "details": {"avg_response_ms": avg_response_ms},
        }

    if uptime_pct >= 99.0:
        status = "ok"
    elif uptime_pct >= 95.0:
        status = "warn"
    else:
        status = "crit"

    return {
        "status": status,
        "label": f"{uptime_pct}%",
        "value": f"{uptime_pct}%",
        "details": {"avg_response_ms": avg_response_ms},
    }


def compute_ssl_indicator(result) -> dict:
    """Compute SSL health indicator from latest monitor result."""
    if result is None:
        return {"status": "pending", "label": "Aguardando", "value": None, "details": None}

    details = result.details or {}
    days = details.get("days_remaining")

    if days is None:
        return {"status": "pending", "label": "Aguardando", "value": None, "details": None}

    extra = {"days_remaining": days}
    if "expiry_date" in details:
        extra["expiry_date"] = details["expiry_date"]
    if "issuer" in details:
        extra["issuer"] = details["issuer"]

    if days < 0:
        return {
            "status": "crit",
            "label": "Expirado",
            "value": "Expirado",
            "details": extra,
        }
    elif days < 14:
        return {
            "status": "crit",
            "label": f"{days}d",
            "value": f"{days} dias",
            "details": extra,
        }
    elif days <= 30:
        return {
            "status": "warn",
            "label": f"{days}d",
            "value": f"{days} dias",
            "details": extra,
        }
    else:
        return {
            "status": "ok",
            "label": f"{days}d",
            "value": f"{days} dias",
            "details": extra,
        }


def compute_domain_indicator(result) -> dict:
    """Compute domain/WHOIS health indicator from latest monitor result."""
    if result is None:
        return {"status": "pending", "label": "Aguardando", "value": None, "details": None}

    details = result.details or {}
    days = details.get("days_remaining")

    if days is None:
        return {"status": "pending", "label": "Aguardando", "value": None, "details": None}

    extra = {"days_remaining": days}
    if "expiry_date" in details:
        extra["expiry_date"] = details["expiry_date"]
    if "registrar" in details:
        extra["registrar"] = details["registrar"]

    if days < 0:
        return {
            "status": "crit",
            "label": "Expirado",
            "value": "Expirado",
            "details": extra,
        }
    elif days < 14:
        return {
            "status": "crit",
            "label": f"{days}d",
            "value": f"{days} dias",
            "details": extra,
        }
    elif days <= 60:
        return {
            "status": "warn",
            "label": f"{days}d",
            "value": f"{days} dias",
            "details": extra,
        }
    else:
        return {
            "status": "ok",
            "label": f"{days}d",
            "value": f"{days} dias",
            "details": extra,
        }


def compute_blacklist_indicator(result) -> dict:
    """Compute blacklist health indicator from latest monitor result."""
    if result is None:
        return {"status": "pending", "label": "Aguardando", "value": None, "details": None}

    details = result.details or {}
    status_val = result.status  # "clean" or "listed"

    if status_val == "listed":
        return {
            "status": "crit",
            "label": "Listado",
            "value": "Listado",
            "details": {
                "listed_on": details.get("listed_on", []),
                "listed_count": details.get("listed_count", 0),
            },
        }
    else:
        return {
            "status": "ok",
            "label": "Limpo",
            "value": "Limpo",
            "details": {
                "lists_checked": details.get("lists_checked", 0),
            },
        }


def compute_cve_indicator(findings) -> dict:
    """Compute CVE health indicator per Phase 14 D-03 thresholds.

    Thresholds (locked in D-03):
    - crit if >= 1 critical OR >= 3 high
    - warn if 1-2 high OR >= 1 medium
    - ok otherwise (zero findings or only low)

    Args:
        findings: iterable of CveFinding-like objects (ORM rows, dataclasses)
            or plain dicts. Each item must expose a `cvss_severity` attribute
            or key; values are normalized to uppercase and unknown values
            are treated as "LOW".

    Returns:
        dict with shape matching other indicators:
            {"status": "ok"|"warn"|"crit", "label": str, "value": int}

        `value` holds the total finding count to align with the other
        indicators which expose a scalar summary.
    """

    def _sev(f) -> str:
        val = None
        if isinstance(f, dict):
            val = f.get("cvss_severity")
        else:
            val = getattr(f, "cvss_severity", None)
        return (val or "").upper()

    items = list(findings) if findings is not None else []
    critical = sum(1 for f in items if _sev(f) == "CRITICAL")
    high = sum(1 for f in items if _sev(f) == "HIGH")
    medium = sum(1 for f in items if _sev(f) == "MEDIUM")
    total = len(items)

    if critical >= 1 or high >= 3:
        status = "crit"
        label = f"{critical + high} vulnerabilidades graves"
    elif 1 <= high <= 2 or medium >= 1:
        status = "warn"
        label = f"{high + medium} vulnerabilidades a revisar"
    else:
        status = "ok"
        label = "Sem vulnerabilidades graves" if total == 0 else f"{total} vulnerabilidades baixas"

    return {"status": status, "label": label, "value": total}
