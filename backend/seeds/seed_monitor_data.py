"""Seed sample monitor data for dashboard visual testing.

Populates monitor_results with realistic entries for all 4 monitor types
(uptime, SSL, domain, blacklist) and creates associated alerts.

Usage: cd backend && python -m seeds.seed_monitor_data
"""

import datetime
import random
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import select, func

from app.database_sync import get_sync_db, sync_engine
from app.models.base import Base
from app.models.monitor_result import MonitorResult
from app.models.monitor_config import MonitorConfig
from app.models.client import Client, Domain, Endpoint
from app.models.alert import Alert, AlertSeverity, AlertStatus


def _utcnow() -> datetime.datetime:
    """Timezone-naive UTC now (project convention)."""
    return datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)


DEMO_CLIENT = {
    "name": "Demo Corp",
    "contact_email": "admin@demo.com.br",
    "domains": ["demo.com.br", "app.demo.com.br"],
    "endpoints": ["https://demo.com.br/api/health"],
}


def _ensure_demo_client(session) -> int:
    """Create the demo client if it does not exist. Returns client_id."""
    existing = session.execute(
        select(Client).where(Client.name == DEMO_CLIENT["name"])
    ).scalar_one_or_none()

    if existing:
        print(f"Client '{DEMO_CLIENT['name']}' already exists (id={existing.id}).")
        return existing.id

    client = Client(
        name=DEMO_CLIENT["name"],
        contact_email=DEMO_CLIENT["contact_email"],
    )
    session.add(client)
    session.flush()

    for d in DEMO_CLIENT["domains"]:
        session.add(Domain(client_id=client.id, domain=d))
    for e in DEMO_CLIENT["endpoints"]:
        session.add(Endpoint(client_id=client.id, url=e))

    session.flush()
    print(f"Created demo client: {DEMO_CLIENT['name']} (id={client.id})")
    return client.id


def _has_existing_data(session, client_id: int) -> bool:
    """Return True if monitor_results already has records for client."""
    count = session.execute(
        select(func.count()).select_from(MonitorResult).where(
            MonitorResult.client_id == client_id
        )
    ).scalar()
    return count > 0


def _seed_uptime_results(session, client_id: int) -> None:
    """Create ~480 uptime checks over 24h (every 3 min)."""
    now = _utcnow()
    target = "https://demo.com.br/api/health"
    entries = []

    # Decide a few "down" moments and one slow moment
    down_indices = {60, 61, 180, 300}  # scattered down events
    slow_index = 200  # one notably slow response

    for i in range(480):
        ts = now - datetime.timedelta(minutes=3 * (480 - i))

        if i in down_indices:
            entries.append(MonitorResult(
                client_id=client_id,
                monitor_type="uptime",
                target=target,
                status="down",
                response_time_ms=None,
                status_code=503,
                details={"error": "Connection refused"},
                checked_at=ts,
            ))
        elif i == slow_index:
            entries.append(MonitorResult(
                client_id=client_id,
                monitor_type="uptime",
                target=target,
                status="up",
                response_time_ms=round(random.uniform(2000, 3500), 1),
                status_code=200,
                details={"slow": True},
                checked_at=ts,
            ))
        else:
            entries.append(MonitorResult(
                client_id=client_id,
                monitor_type="uptime",
                target=target,
                status="up",
                response_time_ms=round(random.uniform(80, 300), 1),
                status_code=200,
                details=None,
                checked_at=ts,
            ))

    session.add_all(entries)
    session.flush()
    print(f"  Uptime: {len(entries)} results (4 down, 1 slow, rest healthy)")


def _seed_ssl_result(session, client_id: int) -> None:
    """Create 1 SSL check result: healthy, 42 days remaining."""
    now = _utcnow()
    expiry = now + datetime.timedelta(days=42)

    session.add(MonitorResult(
        client_id=client_id,
        monitor_type="ssl",
        target="demo.com.br",
        status="ok",
        details={
            "days_remaining": 42,
            "issuer": "Let's Encrypt",
            "expiry_date": expiry.isoformat(),
            "subject": "demo.com.br",
        },
        checked_at=now - datetime.timedelta(hours=1),
    ))
    session.flush()
    print("  SSL: 1 result (ok, 42 days remaining, Let's Encrypt)")


def _seed_domain_result(session, client_id: int) -> None:
    """Create 1 domain WHOIS result: healthy, 128 days remaining."""
    now = _utcnow()
    expiry = now + datetime.timedelta(days=128)

    session.add(MonitorResult(
        client_id=client_id,
        monitor_type="domain",
        target="demo.com.br",
        status="ok",
        details={
            "days_remaining": 128,
            "registrar": "Registro.br",
            "expiry_date": expiry.isoformat(),
        },
        checked_at=now - datetime.timedelta(hours=2),
    ))
    session.flush()
    print("  Domain: 1 result (ok, 128 days remaining, Registro.br)")


def _seed_blacklist_result(session, client_id: int) -> None:
    """Create 1 blacklist check result: clean."""
    now = _utcnow()

    session.add(MonitorResult(
        client_id=client_id,
        monitor_type="blacklist",
        target="demo.com.br",
        status="clean",
        details={
            "listed_on": [],
            "lists_checked": 15,
        },
        checked_at=now - datetime.timedelta(hours=1),
    ))
    session.flush()
    print("  Blacklist: 1 result (clean, 15 lists checked)")


def _seed_alerts(session, client_id: int) -> None:
    """Create sample alerts tied to seeded monitor events."""
    now = _utcnow()

    alerts = [
        # Resolved uptime alert: was down, auto-resolved after 6 min
        Alert(
            client_id=client_id,
            severity=AlertSeverity.HIGH,
            status=AlertStatus.RESOLVED,
            alert_type="uptime_down",
            title="Endpoint fora do ar",
            description=(
                "https://demo.com.br/api/health retornou status 503 por 6 minutos. "
                "Servico restaurado automaticamente."
            ),
            technical_data={
                "url": "https://demo.com.br/api/health",
                "status_code": 503,
                "downtime_minutes": 6,
            },
            recommended_action=(
                "Verificar logs do servidor para identificar causa da queda. "
                "Possivel reinicio automatico do servico."
            ),
            created_at=now - datetime.timedelta(hours=10),
            read_at=now - datetime.timedelta(hours=9),
            resolved_at=now - datetime.timedelta(hours=9, minutes=54),
        ),
        # Active high-severity slow response alert
        Alert(
            client_id=client_id,
            severity=AlertSeverity.HIGH,
            status=AlertStatus.UNREAD,
            alert_type="uptime_slow",
            title="Tempo de resposta elevado",
            description=(
                "https://demo.com.br/api/health apresentou tempo de resposta > 2000ms. "
                "Investigar possivel degradacao de performance."
            ),
            technical_data={
                "url": "https://demo.com.br/api/health",
                "response_time_ms": 2847,
                "threshold_ms": 2000,
            },
            recommended_action=(
                "Verificar utilizacao de CPU e memoria do servidor. "
                "Checar queries lentas no banco de dados."
            ),
            created_at=now - datetime.timedelta(hours=4),
        ),
        # SSL warning for second domain (30 days)
        Alert(
            client_id=client_id,
            severity=AlertSeverity.INFO,
            status=AlertStatus.UNREAD,
            alert_type="ssl_expiring",
            title="Certificado SSL expira em 30 dias",
            description=(
                "O certificado SSL de app.demo.com.br expira em 30 dias. "
                "Renovacao recomendada."
            ),
            technical_data={
                "domain": "app.demo.com.br",
                "days_remaining": 30,
                "issuer": "Let's Encrypt",
            },
            recommended_action=(
                "Verificar auto-renovacao do Let's Encrypt. "
                "Se manual, iniciar processo de renovacao."
            ),
            created_at=now - datetime.timedelta(hours=1),
        ),
    ]

    for alert in alerts:
        # Idempotent check: skip if alert with same title+client exists
        existing = session.execute(
            select(Alert).where(
                Alert.client_id == client_id,
                Alert.title == alert.title,
            )
        ).scalar_one_or_none()

        if existing:
            print(f"  Alert '{alert.title}' already exists, skipping.")
            continue

        session.add(alert)
        print(f"  Alert: [{alert.severity.value.upper()}] {alert.title}")

    session.flush()


def _ensure_monitor_config(session, client_id: int) -> None:
    """Ensure default MonitorConfig exists for the demo client."""
    existing = session.execute(
        select(MonitorConfig).where(MonitorConfig.client_id == client_id)
    ).scalar_one_or_none()

    if existing:
        print(f"  MonitorConfig already exists for client_id={client_id}")
        return

    config = MonitorConfig(
        client_id=client_id,
        uptime_interval_minutes=3,
        blacklist_interval_minutes=60,
        telegram_muted=False,
    )
    session.add(config)
    session.flush()
    print(f"  MonitorConfig created for client_id={client_id}")


def seed_monitor_data() -> None:
    """Main entry point: seed monitor data for the demo client."""
    with get_sync_db() as session:
        client_id = _ensure_demo_client(session)

        if _has_existing_data(session, client_id):
            print(f"Monitor data already exists for client_id={client_id}, skipping.")
            print("To re-seed, delete existing monitor_results first.")
            return

        print(f"\nSeeding monitor data for client_id={client_id}...")
        _seed_uptime_results(session, client_id)
        _seed_ssl_result(session, client_id)
        _seed_domain_result(session, client_id)
        _seed_blacklist_result(session, client_id)

        print("\nSeeding alerts...")
        _seed_alerts(session, client_id)

        print("\nEnsuring monitor config...")
        _ensure_monitor_config(session, client_id)

    print("\nMonitor data seed complete.")


if __name__ == "__main__":
    seed_monitor_data()
