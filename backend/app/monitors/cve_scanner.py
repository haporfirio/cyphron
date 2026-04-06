"""CVE scanner monitor: fingerprint client sites and lookup CVEs.

VULN-01: Query NVD for CVEs matching detected technologies.
VULN-02: Classify findings by CVSS severity.
VULN-03: HIGH and CRITICAL CVEs trigger alerts via existing alert pipeline.
TECH-01: Fingerprint client sites by analyzing HTTP headers, HTML content, and probing known paths.
TECH-02: Store detected technologies in the technologies table.

Per D-13: Weekly scan via Beat schedule + manual single-client trigger.
"""
import datetime
import logging

import redis
from sqlalchemy import select

from app.celery_app import celery_app
from app.config import settings
from app.database_sync import get_sync_db
from app.models.technology import Technology
from app.models.cve_finding import CveFinding
from app.monitors.base import store_result, get_all_clients_with_relations
from app.services.fingerprint_service import fingerprint_site
from app.services.cve_service import search_cves_for_technology
from app.services.monitor_service import (
    create_or_escalate_alert,
    should_check_client,
)

logger = logging.getLogger(__name__)

# Redis lock TTL: prevents parallel scans for the same client (5 min max)
_CVE_LOCK_TTL = 300
_redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)


def _cve_lock_key(client_id: int) -> str:
    return f"cyphron:cve_scan_lock:{client_id}"


def is_cve_scan_running(client_id: int) -> bool:
    """Check if a CVE scan is currently running for a client."""
    return _redis_client.exists(_cve_lock_key(client_id)) == 1


@celery_app.task(name="app.monitors.cve_scanner.scan_all_cves")
def scan_all_cves():
    """Weekly CVE scan: fingerprint all client sites, lookup CVEs for detected technologies."""
    with get_sync_db() as db:
        clients = get_all_clients_with_relations(db)
        scanned = 0
        for client in clients:
            try:
                if not should_check_client(db, client.id, "cve"):
                    continue
                if is_cve_scan_running(client.id):
                    logger.info(f"CVE scan skipped for client {client.id}: already running")
                    continue
                _scan_client_cves(db, client)
                scanned += 1
            except Exception as e:
                logger.error("Monitor cve failed for client %d: %s", client.id, e)
                continue
        logger.info(f"CVE scan complete: {scanned}/{len(clients)} clients scanned")


@celery_app.task(name="app.monitors.cve_scanner.scan_single_client")
def scan_single_client(client_id: int):
    """Manual scan trigger for a single client (per D-13). Uses Redis lock to prevent parallel runs."""
    lock_key = _cve_lock_key(client_id)
    acquired = _redis_client.set(lock_key, "1", nx=True, ex=_CVE_LOCK_TTL)
    if not acquired:
        logger.info(f"CVE scan skipped for client {client_id}: already running")
        return

    try:
        with get_sync_db() as db:
            from app.models.client import Client
            result = db.execute(select(Client).where(Client.id == client_id))
            client = result.scalar_one_or_none()
            if not client:
                logger.warning(f"CVE scan: client {client_id} not found")
                return
            _scan_client_cves(db, client)
            logger.info(f"CVE manual scan complete for client {client_id}")
    finally:
        _redis_client.delete(lock_key)


def _scan_client_cves(db, client):
    """Fingerprint all domains for a client, then lookup CVEs for detected technologies."""
    now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    all_techs = []

    # Step 1: Fingerprint all domains
    for domain in client.domains:
        url = f"https://{domain.domain}"
        try:
            detected = fingerprint_site(url)
        except Exception as e:
            logger.error(f"Fingerprint failed for {url}: {e}")
            detected = []

        # Upsert each detected technology (sync DB operations)
        for tech_data in detected:
            tech = _upsert_technology_sync(
                db,
                client_id=client.id,
                name=tech_data["name"],
                version=tech_data["version"],
                category=tech_data["category"],
                source=tech_data["source"],
                now=now,
            )
            all_techs.append(tech)

    # Step 2: Get all technologies for this client
    result = db.execute(
        select(Technology).where(Technology.client_id == client.id)
    )
    client_techs = list(result.scalars().all())

    # Step 3: For each technology, lookup CVEs
    total_findings = 0
    new_high_critical = []

    for tech in client_techs:
        if not tech.name:
            continue

        cves = search_cves_for_technology(tech.name, tech.version)

        for cve_data in cves:
            finding, is_new = _upsert_cve_finding_sync(
                db,
                client_id=client.id,
                technology_id=tech.id,
                cve_data=cve_data,
                now=now,
            )
            total_findings += 1

            # Step 4: Alert on HIGH/CRITICAL new findings
            if is_new and finding.cvss_severity in ("HIGH", "CRITICAL"):
                new_high_critical.append((finding, tech))

    # Create alerts for new HIGH/CRITICAL CVEs
    for finding, tech in new_high_critical:
        severity_label = finding.cvss_severity.lower()
        alert_type = f"cve_{severity_label}"
        severity_pt = "critico" if finding.cvss_severity == "CRITICAL" else "alto"

        create_or_escalate_alert(
            db,
            client_id=client.id,
            alert_type=alert_type,
            target=finding.cve_id,
            title=f"CVE {severity_pt} encontrado: {finding.cve_id}",
            description=(
                f"Vulnerabilidade {finding.cvss_severity} (CVSS {finding.cvss_score}) "
                f"em {tech.name} {tech.version or ''}. {finding.description}."
            ),
            recommended_action=(
                f"Atualizar {tech.name} para a versao mais recente. "
                f"Consultar {finding.nvd_url} para detalhes e patches."
            ),
            technical_data={
                "cve_id": finding.cve_id,
                "cvss_score": finding.cvss_score,
                "technology": tech.name,
                "version": tech.version,
                "nvd_url": finding.nvd_url,
            },
        )

    # Step 5: Store monitor result
    status = "critical" if any(f.cvss_severity == "CRITICAL" for f, _ in new_high_critical) else \
             "warning" if any(f.cvss_severity == "HIGH" for f, _ in new_high_critical) else \
             "ok"

    store_result(
        db,
        client_id=client.id,
        monitor_type="cve",
        target=f"client:{client.id}",
        status=status,
        details={
            "technologies_detected": len(client_techs),
            "total_cve_findings": total_findings,
            "new_high_critical": len(new_high_critical),
        },
    )


def _upsert_technology_sync(db, client_id, name, version, category, source, now):
    """Sync upsert for technology (used in Celery worker context)."""
    result = db.execute(
        select(Technology).where(
            Technology.client_id == client_id,
            Technology.name == name,
            Technology.version == version,
        )
    )
    existing = result.scalar_one_or_none()

    if existing:
        existing.last_seen = now
        existing.source = source
        existing.category = category
        return existing

    tech = Technology(
        client_id=client_id,
        name=name,
        version=version,
        category=category,
        source=source,
        detected_at=now,
        last_seen=now,
    )
    db.add(tech)
    db.flush()
    return tech


def _upsert_cve_finding_sync(db, client_id, technology_id, cve_data, now):
    """Sync upsert for CVE finding. Returns (finding, is_new)."""
    result = db.execute(
        select(CveFinding).where(
            CveFinding.client_id == client_id,
            CveFinding.cve_id == cve_data["cve_id"],
        )
    )
    existing = result.scalar_one_or_none()

    if existing:
        existing.last_checked = now
        existing.cvss_score = cve_data.get("cvss_score")
        existing.cvss_severity = cve_data.get("cvss_severity")
        existing.description = cve_data.get("description", existing.description)
        return existing, False

    try:
        finding = CveFinding(
            client_id=client_id,
            technology_id=technology_id,
            cve_id=cve_data["cve_id"],
            description=cve_data.get("description", ""),
            cvss_score=cve_data.get("cvss_score"),
            cvss_severity=cve_data.get("cvss_severity"),
            published=cve_data.get("published"),
            nvd_url=cve_data.get("nvd_url", ""),
            found_at=now,
            last_checked=now,
        )
        db.add(finding)
        db.flush()
        return finding, True
    except Exception:
        db.rollback()
        # Re-fetch after conflict (duplicate from another technology lookup)
        result = db.execute(
            select(CveFinding).where(
                CveFinding.client_id == client_id,
                CveFinding.cve_id == cve_data["cve_id"],
            )
        )
        existing = result.scalar_one_or_none()
        if existing:
            existing.last_checked = now
            return existing, False
        raise
