"""Blacklist (DNSBL) monitor: checks client IPs against DNS-based blacklists.

BLST-01: Check IPs against curated DNSBL list (~15 providers).
BLST-02: Alert when any IP is listed on any DNSBL.

Per D-08: Any blacklist listing = immediate red / HIGH alert.
Per D-14: Runs every 1 hour via Beat schedule.
Per D-15: Per-client intervals honored via should_check_client() guard.

NOTE: pydnsbl is async-native (aiodns). If checker.check() requires an event loop,
wrap with asyncio.run(). See implementation notes in _check_ip_with_dnsbl.
"""
import socket
import logging
from pydnsbl import DNSBLIpChecker
from pydnsbl.providers import Provider
from app.celery_app import celery_app
from app.database_sync import get_sync_db
from app.monitors.base import store_result, get_all_clients_with_relations, get_client_with_relations
from app.services.monitor_service import (
    create_or_escalate_alert, auto_resolve_alerts, should_check_client,
)

logger = logging.getLogger(__name__)

# Curated DNSBL providers (reliable, low false-positive rate)
DNSBL_PROVIDERS = [
    Provider("zen.spamhaus.org"),
    Provider("b.barracudacentral.org"),
    Provider("bl.spamcop.net"),
    Provider("dnsbl.sorbs.net"),
    Provider("spam.dnsbl.sorbs.net"),
    Provider("dul.dnsbl.sorbs.net"),
    Provider("dnsbl-1.uceprotect.net"),
    Provider("dnsbl-2.uceprotect.net"),
    Provider("db.wpbl.info"),
    Provider("psbl.surriel.com"),
    Provider("drone.abuse.ch"),
    Provider("dnsbl.dronebl.org"),
    Provider("access.redhawk.org"),
    Provider("rbl.interserver.net"),
    Provider("ubl.unsubscore.com"),
]


def resolve_domain_ips(domain: str) -> list[str]:
    """Resolve a domain to its IP addresses."""
    try:
        results = socket.getaddrinfo(domain, None, socket.AF_INET)
        return list(set(r[4][0] for r in results))
    except socket.gaierror as e:
        logger.warning(f"DNS resolution failed for {domain}: {e}")
        return []


def _check_ip_with_dnsbl(checker: DNSBLIpChecker, ip: str):
    """Check IP against DNSBL, handling async/sync boundary.
    pydnsbl uses aiodns internally. If checker.check() fails with event loop error,
    fall back to asyncio.run()."""
    try:
        return checker.check(ip)
    except RuntimeError:
        # Fallback: pydnsbl needs an event loop in this context
        import asyncio
        loop = asyncio.new_event_loop()
        try:
            return loop.run_until_complete(checker.check_async(ip))
        finally:
            loop.close()


@celery_app.task(name="app.monitors.blacklist.check_all_ips")
def check_all_ips():
    """Check all client domain IPs against DNSBL blacklists."""
    import asyncio
    try:
        asyncio.get_event_loop()
    except RuntimeError:
        asyncio.set_event_loop(asyncio.new_event_loop())
    checker = DNSBLIpChecker(providers=DNSBL_PROVIDERS)
    with get_sync_db() as db:
        clients = get_all_clients_with_relations(db)
        for client in clients:
            try:
                # D-15: Skip client if checked more recently than their configured interval
                if not should_check_client(db, client.id, "blacklist"):
                    continue

                client_ips = set()
                for domain_obj in client.domains:
                    ips = resolve_domain_ips(domain_obj.domain)
                    client_ips.update(ips)

                for ip in client_ips:
                    _check_single_ip(db, checker, client, ip)
            except Exception as e:
                logger.error("Monitor blacklist failed for client %d: %s", client.id, e)
                continue


@celery_app.task(name="app.monitors.blacklist.check_client_ips")
def check_client_ips(client_id: int):
    """Check DNSBL blacklists for a single client's domain IPs (used for initial scans)."""
    import asyncio
    try:
        asyncio.get_event_loop()
    except RuntimeError:
        asyncio.set_event_loop(asyncio.new_event_loop())
    checker = DNSBLIpChecker(providers=DNSBL_PROVIDERS)
    with get_sync_db() as db:
        client = get_client_with_relations(db, client_id)
        if not client:
            logger.warning(f"check_client_ips: client {client_id} not found")
            return
        client_ips = set()
        for domain_obj in client.domains:
            ips = resolve_domain_ips(domain_obj.domain)
            client_ips.update(ips)
        for ip in client_ips:
            _check_single_ip(db, checker, client, ip)


def _check_single_ip(db, checker, client, ip: str):
    """Check one IP against all DNSBLs."""
    try:
        result = _check_ip_with_dnsbl(checker, ip)
        listed_on = [str(p) for p in result.detected_by] if result.blacklisted else []
        total_checked = len(DNSBL_PROVIDERS)
        is_listed = result.blacklisted
    except Exception as e:
        logger.warning(f"DNSBL check failed for {ip}: {e}")
        store_result(db, client.id, "blacklist", ip, "error", details={"error": str(e)})
        return

    status = "listed" if is_listed else "clean"
    store_result(
        db, client.id, "blacklist", ip, status,
        details={
            "ip": ip,
            "blacklisted": is_listed,
            "listed_on": listed_on,
            "lists_checked": total_checked,
            "listed_count": len(listed_on),
        },
    )

    if is_listed:
        # BLST-02: Immediate HIGH alert (per D-08)
        # create_or_escalate_alert also dispatches Telegram (ALRT-01)
        dnsbl_names = ", ".join(listed_on)
        create_or_escalate_alert(
            db, client.id, "blacklist_listed", ip,
            title=f"IP {ip} listado em blacklist",
            description=f"IP detectado em {len(listed_on)} lista(s): {dnsbl_names}. Verificar possivel comprometimento ou spam.",
            recommended_action="Verificar se o servidor esta comprometido ou enviando spam. Solicitar delisting nas listas afetadas.",
            technical_data={"ip": ip, "listed_on": listed_on, "lists_checked": total_checked},
        )
    else:
        # Auto-resolve any prior blacklist alerts
        auto_resolve_alerts(db, client.id, "blacklist_listed", ip,
            resolution_detail=f"IP {ip} nao consta mais em nenhuma lista verificada")
