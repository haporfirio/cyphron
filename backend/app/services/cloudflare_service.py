"""Cloudflare API integration service.

CFIR-01: Pull WAF events, DDoS stats, bot scores, and bandwidth data.
CFIR-02: Store as snapshots for dashboard consumption.

Uses sync Cloudflare SDK (no async in Celery workers -- research pitfall 7).
"""
import logging
from datetime import datetime, timedelta, timezone

import httpx
from cloudflare import Cloudflare

logger = logging.getLogger(__name__)


def fetch_zones(api_token: str) -> list[dict]:
    """Return zones accessible by the token. Empty list on any failure.

    Used after validate_token() to figure out which zone_id to persist for
    the client — the monitor pulls data per zone, so we need at least one.
    """
    try:
        response = httpx.get(
            "https://api.cloudflare.com/client/v4/zones",
            headers={"Authorization": f"Bearer {api_token}"},
            params={"per_page": 50},
            timeout=10.0,
        )
        data = response.json()
        if not data.get("success"):
            logger.warning("Cloudflare zones fetch failed: %s", data.get("errors"))
            return []
        return data.get("result") or []
    except Exception as e:
        logger.warning(f"Cloudflare zones fetch error: {e}")
        return []


def validate_token(api_token: str) -> bool:
    """Validate a Cloudflare API token.

    Uses the official /user/tokens/verify endpoint rather than listing zones
    so tokens restricted to a specific zone (Zone Resources → Include →
    Specific zone) and tokens in the new cfut_/cfat_ scannable format both
    pass. zones.list() was returning 9109 "Invalid access token" for valid
    scoped tokens because the SDK hit a broader endpoint than the token's
    Zone Resources filter allows.
    """
    try:
        response = httpx.get(
            "https://api.cloudflare.com/client/v4/user/tokens/verify",
            headers={"Authorization": f"Bearer {api_token}"},
            timeout=10.0,
        )
        data = response.json()
        if not data.get("success"):
            logger.warning(
                "Cloudflare token verify failed: %s", data.get("errors")
            )
            return False
        # CF returns result.status="active" for a valid, non-disabled token
        status = (data.get("result") or {}).get("status", "")
        return status == "active"
    except Exception as e:
        logger.warning(f"Cloudflare token validation request failed: {e}")
        return False


def _graphql_query(api_token: str, query: str, variables: dict) -> dict | None:
    """Execute a Cloudflare GraphQL Analytics query."""
    try:
        response = httpx.post(
            "https://api.cloudflare.com/client/v4/graphql",
            headers={
                "Authorization": f"Bearer {api_token}",
                "Content-Type": "application/json",
            },
            json={"query": query, "variables": variables},
            timeout=30.0,
        )
        response.raise_for_status()
        data = response.json()
        if data.get("errors"):
            logger.warning(f"Cloudflare GraphQL errors: {data['errors']}")
            return None
        return data.get("data")
    except Exception as e:
        logger.error(f"Cloudflare GraphQL request failed: {e}")
        return None


def get_waf_events(api_token: str, zone_id: str, since_hours: int = 24) -> list[dict]:
    """Fetch WAF (firewall) events from Cloudflare GraphQL Analytics.

    Returns list of dicts with action, source_ip, country, user_agent,
    rule_id, source, and datetime fields.
    """
    now = datetime.now(timezone.utc)
    since = now - timedelta(hours=since_hours)

    query = """
    query($zoneTag: String!, $since: String!, $until: String!) {
      viewer {
        zones(filter: {zoneTag: $zoneTag}) {
          firewallEventsAdaptiveGroups(
            limit: 100,
            filter: {datetime_geq: $since, datetime_leq: $until}
            orderBy: [count_DESC]
          ) {
            count
            dimensions {
              action
              clientIP
              clientCountryName
              userAgent
              ruleId
              source
              datetime
            }
          }
        }
      }
    }
    """
    variables = {
        "zoneTag": zone_id,
        "since": since.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "until": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
    }

    try:
        data = _graphql_query(api_token, query, variables)
        if not data:
            return []

        zones = data.get("viewer", {}).get("zones", [])
        if not zones:
            return []

        events = []
        for group in zones[0].get("firewallEventsAdaptiveGroups", []):
            dims = group.get("dimensions", {})
            events.append({
                "action": dims.get("action", ""),
                "source_ip": dims.get("clientIP", ""),
                "country": dims.get("clientCountryName", ""),
                "user_agent": dims.get("userAgent", ""),
                "rule_id": dims.get("ruleId", ""),
                "source": dims.get("source", ""),
                "datetime": dims.get("datetime", ""),
                "count": group.get("count", 0),
            })
        return events
    except Exception as e:
        logger.error(f"Failed to fetch WAF events: {e}")
        return []


def get_ddos_stats(api_token: str, zone_id: str, since_hours: int = 24) -> dict:
    """Fetch DDoS mitigation statistics from Cloudflare GraphQL Analytics.

    Returns dict with mitigated_requests and attacks_count.
    """
    now = datetime.now(timezone.utc)
    since = now - timedelta(hours=since_hours)

    query = """
    query($zoneTag: String!, $since: String!, $until: String!) {
      viewer {
        zones(filter: {zoneTag: $zoneTag}) {
          httpRequestsAdaptiveGroups(
            limit: 10,
            filter: {
              datetime_geq: $since,
              datetime_leq: $until,
              requestAction_in: ["managed_challenge", "block", "js_challenge"]
            }
          ) {
            count
            dimensions {
              requestAction
            }
          }
        }
      }
    }
    """
    variables = {
        "zoneTag": zone_id,
        "since": since.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "until": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
    }

    try:
        data = _graphql_query(api_token, query, variables)
        if not data:
            return {"mitigated_requests": 0, "attacks_count": 0}

        zones = data.get("viewer", {}).get("zones", [])
        if not zones:
            return {"mitigated_requests": 0, "attacks_count": 0}

        groups = zones[0].get("httpRequestsAdaptiveGroups", [])
        mitigated = sum(g.get("count", 0) for g in groups)
        attacks_count = len(groups)

        return {"mitigated_requests": mitigated, "attacks_count": attacks_count}
    except Exception as e:
        logger.error(f"Failed to fetch DDoS stats: {e}")
        return {"mitigated_requests": 0, "attacks_count": 0}


def get_bot_scores(api_token: str, zone_id: str, since_hours: int = 24) -> dict:
    """Fetch bot score distribution from Cloudflare GraphQL Analytics.

    Score ranges: 1-29=automated, 30-49=likely_automated, 50-99=human.
    Returns dict with automated_pct, likely_automated_pct, human_pct.
    """
    now = datetime.now(timezone.utc)
    since = now - timedelta(hours=since_hours)

    query = """
    query($zoneTag: String!, $since: String!, $until: String!) {
      viewer {
        zones(filter: {zoneTag: $zoneTag}) {
          httpRequestsAdaptiveGroups(
            limit: 100,
            filter: {datetime_geq: $since, datetime_leq: $until}
            orderBy: [count_DESC]
          ) {
            count
            dimensions {
              botScore
            }
          }
        }
      }
    }
    """
    variables = {
        "zoneTag": zone_id,
        "since": since.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "until": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
    }

    try:
        data = _graphql_query(api_token, query, variables)
        if not data:
            return {"automated_pct": 0.0, "likely_automated_pct": 0.0, "human_pct": 0.0}

        zones = data.get("viewer", {}).get("zones", [])
        if not zones:
            return {"automated_pct": 0.0, "likely_automated_pct": 0.0, "human_pct": 0.0}

        automated = 0
        likely_automated = 0
        human = 0

        for group in zones[0].get("httpRequestsAdaptiveGroups", []):
            score = group.get("dimensions", {}).get("botScore", 50)
            count = group.get("count", 0)
            if score is None:
                score = 50
            if 1 <= score <= 29:
                automated += count
            elif 30 <= score <= 49:
                likely_automated += count
            else:
                human += count

        total = automated + likely_automated + human
        if total == 0:
            return {"automated_pct": 0.0, "likely_automated_pct": 0.0, "human_pct": 0.0}

        return {
            "automated_pct": round(automated / total * 100, 2),
            "likely_automated_pct": round(likely_automated / total * 100, 2),
            "human_pct": round(human / total * 100, 2),
        }
    except Exception as e:
        logger.error(f"Failed to fetch bot scores: {e}")
        return {"automated_pct": 0.0, "likely_automated_pct": 0.0, "human_pct": 0.0}


def get_bandwidth_stats(api_token: str, zone_id: str, since_hours: int = 24) -> dict:
    """Fetch bandwidth statistics from Cloudflare REST API.

    Returns dict with total_bytes, cached_bytes, cache_pct.
    """
    now = datetime.now(timezone.utc)
    since = now - timedelta(hours=since_hours)

    try:
        response = httpx.get(
            f"https://api.cloudflare.com/client/v4/zones/{zone_id}/analytics/dashboard",
            headers={
                "Authorization": f"Bearer {api_token}",
                "Content-Type": "application/json",
            },
            params={
                "since": since.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "until": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
            },
            timeout=30.0,
        )
        response.raise_for_status()
        data = response.json()

        if not data.get("success"):
            logger.warning(f"Cloudflare bandwidth API error: {data.get('errors')}")
            return {"total_bytes": 0, "cached_bytes": 0, "cache_pct": 0.0}

        totals = data.get("result", {}).get("totals", {}).get("bandwidth", {})
        total_bytes = totals.get("all", 0)
        cached_bytes = totals.get("cached", 0)
        cache_pct = round(cached_bytes / total_bytes * 100, 2) if total_bytes > 0 else 0.0

        return {
            "total_bytes": total_bytes,
            "cached_bytes": cached_bytes,
            "cache_pct": cache_pct,
        }
    except Exception as e:
        logger.error(f"Failed to fetch bandwidth stats: {e}")
        return {"total_bytes": 0, "cached_bytes": 0, "cache_pct": 0.0}
