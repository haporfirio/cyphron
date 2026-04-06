"""SSL certificate monitor: checks expiry via TLS handshake.

CERT-01: Check SSL certificate expiry for each registered domain.
CERT-02: Alert at 30, 14, and 7 day thresholds.

Per D-08: SSL thresholds: green >30d, amber 14-30d, red <14d.
Per D-14: Runs daily at 03:00 UTC via Beat crontab.
"""
import ssl
import socket
import datetime
import logging
from app.celery_app import celery_app
from app.database_sync import get_sync_db
from app.monitors.base import store_result, get_all_clients_with_relations, get_client_with_relations
from app.services.monitor_service import create_or_escalate_alert, auto_resolve_alerts

logger = logging.getLogger(__name__)

SSL_ALERT_THRESHOLDS = [
    (7, "critical", "SSL de {domain} expira em 7 dias", "Certificado expira em {date}. Risco de indisponibilidade iminente.", "Renovar certificado SSL imediatamente."),
    (14, "high", "SSL de {domain} expira em 14 dias", "Certificado expira em {date}. Renovacao urgente recomendada.", "Renovar certificado SSL com urgencia."),
    (30, "high", "SSL de {domain} expira em 30 dias", "Certificado expira em {date}. Renovar com antecedencia para evitar interrupcoes.", "Agendar renovacao do certificado SSL."),
]


def get_ssl_expiry(hostname: str, port: int = 443) -> dict | None:
    """Fetch SSL certificate info for a hostname. Returns dict with expiry, issuer, days_remaining."""
    context = ssl.create_default_context()
    try:
        with socket.create_connection((hostname, port), timeout=10) as sock:
            with context.wrap_socket(sock, server_hostname=hostname) as ssock:
                cert = ssock.getpeercert()
                if cert and "notAfter" in cert:
                    expiry_str = cert["notAfter"]
                    expiry = datetime.datetime.strptime(expiry_str, "%b %d %H:%M:%S %Y %Z")
                    now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
                    days_remaining = (expiry - now).days
                    issuer_dict = dict(x[0] for x in cert.get("issuer", []))
                    issuer_name = issuer_dict.get("organizationName", issuer_dict.get("commonName", "Unknown"))
                    return {
                        "expiry_date": expiry.isoformat(),
                        "days_remaining": days_remaining,
                        "issuer": issuer_name,
                    }
    except (socket.timeout, socket.error, ssl.SSLError, OSError) as e:
        logger.warning(f"SSL check failed for {hostname}: {e}")
        return None
    return None


@celery_app.task(name="app.monitors.ssl_monitor.check_all_certificates")
def check_all_certificates():
    """Check SSL certificate expiry for all registered domains."""
    with get_sync_db() as db:
        clients = get_all_clients_with_relations(db)
        for client in clients:
            try:
                for domain_obj in client.domains:
                    _check_single_certificate(db, client, domain_obj.domain)
            except Exception as e:
                logger.error("Monitor ssl failed for client %d: %s", client.id, e)
                continue


@celery_app.task(name="app.monitors.ssl_monitor.check_client_certificates")
def check_client_certificates(client_id: int):
    """Check SSL certificate expiry for a single client's domains (used for initial scans)."""
    with get_sync_db() as db:
        client = get_client_with_relations(db, client_id)
        if not client:
            logger.warning(f"check_client_certificates: client {client_id} not found")
            return
        for domain_obj in client.domains:
            _check_single_certificate(db, client, domain_obj.domain)


def _check_single_certificate(db, client, domain: str):
    """Check one domain's SSL certificate and manage alerts."""
    info = get_ssl_expiry(domain)

    if info is None:
        store_result(db, client.id, "ssl", domain, "error", details={"error": "Could not fetch certificate"})
        return

    days = info["days_remaining"]
    status = "ok" if days > 30 else ("warning" if days > 14 else "critical")

    store_result(
        db, client.id, "ssl", domain, status,
        details={"days_remaining": days, "expiry_date": info["expiry_date"], "issuer": info["issuer"]},
    )

    # CERT-02: Check thresholds (process from most severe to least)
    alerted = False
    for threshold_days, severity_level, title_tmpl, desc_tmpl, action in SSL_ALERT_THRESHOLDS:
        if days <= threshold_days:
            from app.models.alert import AlertSeverity
            sev = AlertSeverity.CRITICAL if severity_level == "critical" else AlertSeverity.HIGH
            create_or_escalate_alert(
                db, client.id, f"ssl_expiry_{threshold_days}d", domain,
                title=title_tmpl.format(domain=domain),
                description=desc_tmpl.format(domain=domain, date=info["expiry_date"][:10]),
                recommended_action=action,
                technical_data=info,
            )
            alerted = True
            break  # Only the most severe applicable threshold

    if not alerted and days > 30:
        # Certificate is healthy -- auto-resolve any prior SSL alerts
        for threshold_days, _, _, _, _ in SSL_ALERT_THRESHOLDS:
            auto_resolve_alerts(db, client.id, f"ssl_expiry_{threshold_days}d", domain,
                resolution_detail=f"Certificado valido por mais {days} dias")
