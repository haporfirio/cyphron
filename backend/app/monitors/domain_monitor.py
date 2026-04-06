"""Domain expiry monitor: WHOIS lookup for domain registration expiry.

DOMN-01: Check domain expiry via WHOIS lookup.
DOMN-02: Alert at 60, 30, and 14 day thresholds.

Per D-08: Domain thresholds: green >60d, amber 14-60d, red <14d.
Per D-14: Runs daily at 03:30 UTC via Beat crontab.
Special handling for .com.br (Registro.br) with fallback regex parsing.
"""
import datetime
import logging
import re
import whois
from app.celery_app import celery_app
from app.database_sync import get_sync_db
from app.monitors.base import store_result, get_all_clients_with_relations, get_client_with_relations
from app.services.monitor_service import create_or_escalate_alert, auto_resolve_alerts

logger = logging.getLogger(__name__)

DOMAIN_ALERT_THRESHOLDS = [
    (14, "critical", "Dominio {domain} expira em 14 dias", "Registro expira em {date}. Risco de perda do dominio.", "Renovar registro do dominio imediatamente."),
    (30, "high", "Dominio {domain} expira em 30 dias", "Registro expira em {date}. Renovacao recomendada.", "Renovar registro do dominio."),
    (60, "high", "Dominio {domain} expira em 60 dias", "Registro expira em {date}. Renovar para evitar perda do dominio.", "Agendar renovacao do registro."),
]


def get_domain_expiry(domain: str) -> dict | None:
    """Fetch domain registration expiry via WHOIS. Special handling for .com.br."""
    try:
        w = whois.whois(domain)
        expiry = w.expiration_date

        # Handle list of dates (some registrars return multiple)
        if isinstance(expiry, list):
            expiry = expiry[0]

        if expiry is None:
            # Fallback for .com.br: try parsing raw whois text
            if domain.endswith(".br") and hasattr(w, "text"):
                expiry = _parse_registro_br_expiry(w.text if isinstance(w.text, str) else str(w))
            if expiry is None:
                logger.warning(f"Could not determine expiry for {domain}")
                return None

        if isinstance(expiry, datetime.datetime):
            expiry_date = expiry.replace(tzinfo=None)
        else:
            expiry_date = datetime.datetime.combine(expiry, datetime.time())

        now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
        days_remaining = (expiry_date - now).days
        registrar = getattr(w, "registrar", None) or "Unknown"

        return {
            "expiry_date": expiry_date.isoformat(),
            "days_remaining": days_remaining,
            "registrar": registrar if isinstance(registrar, str) else str(registrar),
        }
    except Exception as e:
        logger.warning(f"WHOIS lookup failed for {domain}: {e}")
        return None


def _parse_registro_br_expiry(whois_text: str) -> datetime.datetime | None:
    """Parse expiry from Registro.br WHOIS text output.
    Format: 'expires:     20271215' or 'expires: 2027-12-15'
    """
    patterns = [
        r"expires:\s*(\d{8})",           # 20271215
        r"expires:\s*(\d{4}-\d{2}-\d{2})",  # 2027-12-15
        r"expiration:\s*(\d{8})",
        r"expiration:\s*(\d{4}-\d{2}-\d{2})",
    ]
    for pattern in patterns:
        match = re.search(pattern, whois_text, re.IGNORECASE)
        if match:
            date_str = match.group(1)
            try:
                if "-" in date_str:
                    return datetime.datetime.strptime(date_str, "%Y-%m-%d")
                else:
                    return datetime.datetime.strptime(date_str, "%Y%m%d")
            except ValueError:
                continue
    return None


@celery_app.task(name="app.monitors.domain_monitor.check_all_domains")
def check_all_domains():
    """Check domain registration expiry for all registered domains."""
    with get_sync_db() as db:
        clients = get_all_clients_with_relations(db)
        for client in clients:
            try:
                for domain_obj in client.domains:
                    _check_single_domain(db, client, domain_obj.domain)
            except Exception as e:
                logger.error("Monitor domain failed for client %d: %s", client.id, e)
                continue


@celery_app.task(name="app.monitors.domain_monitor.check_client_domains")
def check_client_domains(client_id: int):
    """Check domain expiry for a single client's domains (used for initial scans)."""
    with get_sync_db() as db:
        client = get_client_with_relations(db, client_id)
        if not client:
            logger.warning(f"check_client_domains: client {client_id} not found")
            return
        for domain_obj in client.domains:
            _check_single_domain(db, client, domain_obj.domain)


def _check_single_domain(db, client, domain: str):
    """Check one domain's registration expiry via WHOIS."""
    info = get_domain_expiry(domain)

    if info is None:
        store_result(db, client.id, "domain", domain, "error", details={"error": "WHOIS lookup failed"})
        return

    days = info["days_remaining"]
    status = "ok" if days > 60 else ("warning" if days > 14 else "critical")

    store_result(
        db, client.id, "domain", domain, status,
        details={"days_remaining": days, "expiry_date": info["expiry_date"], "registrar": info["registrar"]},
    )

    # DOMN-02: Check thresholds
    alerted = False
    for threshold_days, severity_level, title_tmpl, desc_tmpl, action in DOMAIN_ALERT_THRESHOLDS:
        if days <= threshold_days:
            from app.models.alert import AlertSeverity
            sev = AlertSeverity.CRITICAL if severity_level == "critical" else AlertSeverity.HIGH
            create_or_escalate_alert(
                db, client.id, f"domain_expiry_{threshold_days}d", domain,
                title=title_tmpl.format(domain=domain),
                description=desc_tmpl.format(domain=domain, date=info["expiry_date"][:10]),
                recommended_action=action,
                technical_data=info,
            )
            alerted = True
            break

    if not alerted and days > 60:
        for threshold_days, _, _, _, _ in DOMAIN_ALERT_THRESHOLDS:
            auto_resolve_alerts(db, client.id, f"domain_expiry_{threshold_days}d", domain,
                resolution_detail=f"Dominio valido por mais {days} dias")
