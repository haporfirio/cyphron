"""Cloudflare monitor: periodic pull of security data for all configured clients.

CFIR-01: Pull WAF events, DDoS stats, bot scores, and bandwidth data.
CFIR-02: Store as CloudflareSnapshot in DB for dashboard consumption.
D-16: Skip clients without Cloudflare token/zone configured.
"""
import logging
from datetime import datetime, timedelta, timezone

from app.celery_app import celery_app
from app.database_sync import get_sync_db
from app.models.cloudflare_snapshot import CloudflareSnapshot
from app.monitors.base import get_all_clients_with_relations
from app.services.cloudflare_service import (
    get_waf_events,
    get_ddos_stats,
    get_bot_scores,
    get_bandwidth_stats,
)

logger = logging.getLogger(__name__)


@celery_app.task(name="app.monitors.cloudflare_monitor.pull_all_cloudflare_data")
def pull_all_cloudflare_data():
    """Pull CF data for all clients with CF token configured."""
    with get_sync_db() as db:
        clients = get_all_clients_with_relations(db)
        for client in clients:
            try:
                if not client.cloudflare_token or not client.cloudflare_zone_id:
                    continue  # D-16: skip clients without CF
                _pull_client_cf_data(db, client)
            except Exception as e:
                logger.error("Monitor cloudflare failed for client %d: %s", client.id, e)
                continue


def _pull_client_cf_data(db, client):
    """Pull all 4 Cloudflare data types for a single client.

    If any call fails, log warning but continue with others
    (partial data is better than none).
    """
    token = client.cloudflare_token
    zone_id = client.cloudflare_zone_id
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    period_start = (now - timedelta(hours=1))
    period_end = now

    data_pulls = [
        ("waf", get_waf_events),
        ("ddos", get_ddos_stats),
        ("bots", get_bot_scores),
        ("bandwidth", get_bandwidth_stats),
    ]

    for snap_type, fetch_fn in data_pulls:
        try:
            data = fetch_fn(token, zone_id, since_hours=1)
            snapshot = CloudflareSnapshot(
                client_id=client.id,
                snapshot_type=snap_type,
                data=data,
                period_start=period_start,
                period_end=period_end,
            )
            db.add(snapshot)
            logger.info(
                f"Cloudflare {snap_type} snapshot stored for client {client.name}"
            )
        except Exception as e:
            logger.warning(
                f"Failed to pull Cloudflare {snap_type} for client {client.name}: {e}"
            )
