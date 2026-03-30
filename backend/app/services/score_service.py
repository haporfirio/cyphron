"""Security score calculation service.

Implements weighted score formula per D-09 and penalty rules per D-10.
Score range: 0-100 integer with level classification.

Levels (D-11):
  - excellent: 90-100 (#22c55e)
  - good:      70-89  (#0066FF)
  - attention:  50-69  (#f59e0b)
  - critical:   0-49  (#ef4444)
"""

CATEGORY_WEIGHTS: dict[str, float] = {
    "cve": 0.25,
    "logs": 0.25,
    "uptime": 0.20,
    "ssl_domain": 0.15,
    "blacklist": 0.15,
}

CATEGORY_DISPLAY_NAMES: dict[str, str] = {
    "cve": "CVEs",
    "logs": "Logs",
    "uptime": "Uptime",
    "ssl_domain": "SSL / Domínio",
    "blacklist": "Blacklist",
}

SCORE_LEVELS: list[tuple[int, str]] = [
    (90, "excellent"),
    (70, "good"),
    (50, "attention"),
    (0, "critical"),
]

LEVEL_COLORS: dict[str, str] = {
    "excellent": "#22c55e",
    "good": "#0066FF",
    "attention": "#f59e0b",
    "critical": "#ef4444",
}


def _get_level(score: int) -> str:
    """Return level string based on score thresholds."""
    for threshold, level in SCORE_LEVELS:
        if score >= threshold:
            return level
    return "critical"


def calculate_score(
    category_scores: dict[str, int], penalties: list[dict]
) -> dict:
    """Compute weighted average from category scores, subtract penalties, floor at 0.

    Args:
        category_scores: Dict with keys matching CATEGORY_WEIGHTS (cve, logs,
            uptime, ssl_domain, blacklist), values 0-100.
        penalties: List of dicts with "points" (int) and "reason" (str).

    Returns:
        Dict with total (int), level (str), categories (list[dict]),
        penalties (list[dict]).
    """
    weighted = sum(
        category_scores.get(cat, 0) * weight
        for cat, weight in CATEGORY_WEIGHTS.items()
    )
    total_penalty = sum(p["points"] for p in penalties)
    total = max(0, round(weighted - total_penalty))

    level = _get_level(total)

    categories = {
        cat: {
            "name": CATEGORY_DISPLAY_NAMES.get(cat, cat),
            "score": category_scores.get(cat, 0),
            "weight": weight,
        }
        for cat, weight in CATEGORY_WEIGHTS.items()
    }

    return {
        "total": total,
        "level": level,
        "categories": categories,
        "penalties": penalties,
    }


def calculate_cve_score(cve_summary: dict, *, has_scan: bool = True) -> int:
    """Calculate CVE subcategory score.

    Formula: base=100, critical -25 each, high -15, medium -5, low -2.
    Floor at 0.  When no scan has been performed yet, returns 50
    ("unknown risk" rather than "no risk").

    Args:
        cve_summary: Dict with keys critical, high, medium, low (counts).
        has_scan: Whether at least one CVE scan has been completed.
    """
    if not has_scan:
        return 50

    base = 100
    base -= cve_summary.get("critical", 0) * 25
    base -= cve_summary.get("high", 0) * 15
    base -= cve_summary.get("medium", 0) * 5
    base -= cve_summary.get("low", 0) * 2
    return max(0, base)


def calculate_logs_score(detection_counts: dict, *, has_data: bool = True) -> int:
    """Calculate log analysis subcategory score.

    Formula:
      - No log collection yet: 50 (unknown risk)
      - No detections: 100
      - Critical > 0: max(0, 30 - critical*5)
      - High > 0: max(20, 70 - high*10)
      - Info only: max(60, 95 - info*2)

    Args:
        detection_counts: Dict with keys critical, high, info (counts).
        has_data: Whether the client has log collection configured.
    """
    if not has_data:
        return 50

    critical = detection_counts.get("critical", 0)
    high = detection_counts.get("high", 0)
    info = detection_counts.get("info", 0)

    if critical == 0 and high == 0 and info == 0:
        return 100

    if critical > 0:
        return max(0, 30 - critical * 5)

    if high > 0:
        return max(20, 70 - high * 10)

    return max(60, 95 - info * 2)


def calculate_uptime_score(uptime_pct: float) -> int:
    """Calculate uptime subcategory score.

    Thresholds:
      >= 99.9%: 100
      >= 99.5%: 95
      >= 99.0%: 85
      >= 95.0%: 60
      >= 90.0%: 30
      < 90.0%:  0

    Args:
        uptime_pct: Uptime percentage (0-100).
    """
    if uptime_pct >= 99.9:
        return 100
    if uptime_pct >= 99.5:
        return 95
    if uptime_pct >= 99.0:
        return 85
    if uptime_pct >= 95.0:
        return 60
    if uptime_pct >= 90.0:
        return 30
    return 0


def calculate_ssl_domain_score(
    ssl_days: int | None, domain_days: int | None
) -> int:
    """Calculate SSL and domain expiry subcategory score.

    SSL deductions: expired -50, <7d -30, <14d -15, <30d -5.
    Domain deductions: expired -50, <14d -30, <30d -10, <60d -5.
    Floor at 0.

    Args:
        ssl_days: Days until SSL certificate expiry (None = unknown/not checked).
        domain_days: Days until domain expiry (None = unknown/not checked).
    """
    base = 100

    if ssl_days is not None:
        if ssl_days <= 0:
            base -= 50
        elif ssl_days < 7:
            base -= 30
        elif ssl_days < 14:
            base -= 15
        elif ssl_days < 30:
            base -= 5
    else:
        # SSL not checked yet — unknown risk
        base -= 10

    if domain_days is not None:
        if domain_days <= 0:
            base -= 50
        elif domain_days < 14:
            base -= 30
        elif domain_days < 30:
            base -= 10
        elif domain_days < 60:
            base -= 5
    else:
        # Domain WHOIS not checked yet — unknown risk
        base -= 10

    return max(0, base)


def calculate_blacklist_score(any_ip_listed: bool) -> int:
    """Calculate blacklist subcategory score.

    Binary: listed = 0, clean = 100.

    Args:
        any_ip_listed: True if any IP is on a blacklist.
    """
    return 0 if any_ip_listed else 100


def detect_penalties(
    uptime_pct: float, ssl_days: int | None
) -> list[dict]:
    """Detect active penalties based on current state (D-10).

    Penalties:
      - Endpoint down (uptime < 90%): -10pts
      - SSL expiring < 7 days: -10pts

    Note: Critical CVEs are NOT penalised here because the CVE sub-score
    (calculate_cve_score) already deducts -25 per critical CVE, which
    feeds into the weighted average.  Adding a separate penalty would
    double-count.

    Args:
        uptime_pct: Current uptime percentage.
        ssl_days: Days until SSL expiry (None = unknown).

    Returns:
        List of penalty dicts with "reason" and "points" keys.
    """
    penalties: list[dict] = []

    if uptime_pct < 90.0:
        penalties.append({"reason": "Endpoint fora do ar", "points": 10})

    if ssl_days is not None and ssl_days < 7:
        penalties.append(
            {"reason": "SSL expirando em menos de 7 dias", "points": 10}
        )

    return penalties
