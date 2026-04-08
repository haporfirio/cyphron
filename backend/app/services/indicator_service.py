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
