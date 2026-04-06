"""Uptime monitor: HTTP health check for all registered endpoints.

UPTM-01: Check HTTP health every 1-5 minutes (default 3 min via Beat schedule).
UPTM-02: Record response_time_ms and status_code per check.
UPTM-03: Alert when endpoint is down or response time exceeds 2000ms.

Per D-01: First failure = HIGH. Escalate to CRITICAL after 10 min continuous downtime.
Per D-02: Auto-resolve when endpoint recovers.
Per D-09: Response time thresholds: green <500ms, amber 500-2000ms, red >2000ms.
Per D-15: Per-client intervals honored via should_check_client() guard.
"""
import logging
import httpx
from app.celery_app import celery_app
from app.database_sync import get_sync_db
from app.monitors.base import store_result, get_all_clients_with_relations, get_client_with_relations
from app.services.monitor_service import (
    create_or_escalate_alert, auto_resolve_alerts, should_check_client,
)

logger = logging.getLogger(__name__)

RESPONSE_TIME_THRESHOLD_MS = 2000  # D-09: red threshold


@celery_app.task(name="app.monitors.uptime.check_all_endpoints")
def check_all_endpoints():
    """Check HTTP health of all registered endpoints."""
    with get_sync_db() as db:
        clients = get_all_clients_with_relations(db)
        for client in clients:
            try:
                # D-15: Skip client if checked more recently than their configured interval
                if not should_check_client(db, client.id, "uptime"):
                    continue
                for endpoint in client.endpoints:
                    _check_single_endpoint(db, client, endpoint)
            except Exception as e:
                logger.error("Monitor uptime failed for client %d: %s", client.id, e)
                continue


@celery_app.task(name="app.monitors.uptime.check_client_endpoints")
def check_client_endpoints(client_id: int):
    """Check HTTP health of a single client's endpoints (used for initial scans)."""
    with get_sync_db() as db:
        client = get_client_with_relations(db, client_id)
        if not client:
            logger.warning(f"check_client_endpoints: client {client_id} not found")
            return
        for endpoint in client.endpoints:
            _check_single_endpoint(db, client, endpoint)


def _check_single_endpoint(db, client, endpoint):
    """Check one endpoint: GET request with 10s timeout, record result, manage alerts.
    Note: create_or_escalate_alert internally dispatches Telegram notifications (ALRT-01)."""
    headers = {"User-Agent": "Cyphron-Monitor/1.0 (+https://cyphron.com)"}
    try:
        response = httpx.get(
            endpoint.url,
            timeout=10.0,
            follow_redirects=True,
            headers=headers,
        )
        status_code = response.status_code
        response_time_ms = response.elapsed.total_seconds() * 1000
        is_up = status_code > 0 and status_code < 500
    except httpx.TimeoutException as e:
        logger.warning(f"Uptime check timeout for {endpoint.url}: {e}")
        status_code = 0
        response_time_ms = 0.0
        is_up = False
    except httpx.RequestError as e:
        logger.warning(f"Uptime check failed for {endpoint.url}: {e}")
        status_code = 0
        response_time_ms = 0.0
        is_up = False

    # UPTM-02: Store result
    status = "up" if is_up else "down"
    store_result(
        db,
        client_id=client.id,
        monitor_type="uptime",
        target=endpoint.url,
        status=status,
        response_time_ms=response_time_ms,
        status_code=status_code,
        details={"url": endpoint.url, "is_up": is_up},
    )

    # UPTM-03: Alert logic (create_or_escalate_alert also sends Telegram per ALRT-01)
    if not is_up:
        # Endpoint down
        desc = (
            f"Endpoint retornou status {status_code} ou nao respondeu. Verificar disponibilidade do servidor."
            if status_code
            else "Endpoint nao respondeu. Verificar disponibilidade do servidor."
        )
        create_or_escalate_alert(
            db,
            client_id=client.id,
            alert_type="uptime_down",
            target=endpoint.url,
            title=f"{endpoint.url} fora do ar",
            description=desc,
            recommended_action="Verificar disponibilidade do servidor e logs de aplicacao.",
            technical_data={"url": endpoint.url, "status_code": status_code, "response_time_ms": response_time_ms},
        )
    elif response_time_ms > RESPONSE_TIME_THRESHOLD_MS:
        # Response time too high
        create_or_escalate_alert(
            db,
            client_id=client.id,
            alert_type="uptime_slow",
            target=endpoint.url,
            title=f"{endpoint.url} lento",
            description=f"Tempo de resposta de {int(response_time_ms)}ms excede o limite de {RESPONSE_TIME_THRESHOLD_MS}ms. Verificar carga do servidor.",
            recommended_action="Verificar carga do servidor, conexoes de banco e recursos de memoria.",
            technical_data={"url": endpoint.url, "status_code": status_code, "response_time_ms": response_time_ms},
        )
    else:
        # D-02: Endpoint is healthy -- auto-resolve any active alerts
        auto_resolve_alerts(db, client.id, "uptime_down", endpoint.url,
            resolution_detail=f"Endpoint voltou ao normal. Response time: {int(response_time_ms)}ms")
        auto_resolve_alerts(db, client.id, "uptime_slow", endpoint.url,
            resolution_detail=f"Response time normalizado: {int(response_time_ms)}ms")
