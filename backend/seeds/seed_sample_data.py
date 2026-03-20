"""Seed script for sample clients, domains, endpoints, and alerts.

Seeds 2 operator users (via seed_operators), 3 clients with domains/endpoints,
and 6 alerts distributed across clients.

Usage:
    cd backend && python -m seeds.seed_sample_data
"""

import asyncio
import sys
import os
from datetime import datetime, timezone

# Ensure backend/ is on the path when run as a module
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import AsyncSessionLocal
from app.models.client import Client, Domain, Endpoint
from app.models.alert import Alert, AlertSeverity, AlertStatus
from seeds.seed_operators import seed_operators


def _utcnow() -> datetime:
    """Timezone-naive UTC now (consistent with project convention)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


CLIENTS_DATA = [
    {
        "name": "TechSolutions Ltda",
        "contact_email": "contato@techsolutions.com.br",
        "domains": ["techsolutions.com.br", "app.techsolutions.com.br"],
        "endpoints": [
            "https://techsolutions.com.br",
            "https://app.techsolutions.com.br/api/health",
        ],
    },
    {
        "name": "Loja Digital",
        "contact_email": "ti@lojadigital.com.br",
        "domains": ["lojadigital.com.br"],
        "endpoints": ["https://lojadigital.com.br"],
    },
    {
        "name": "Advocacia Silva e Associados",
        "contact_email": "silva@advocaciasilva.com.br",
        "domains": ["advocaciasilva.com.br"],
        "endpoints": ["https://advocaciasilva.com.br"],
    },
]


def _build_alerts(client_map: dict[str, int]) -> list[dict]:
    """Build alert data referencing client IDs from the database."""
    now = _utcnow()
    ts_id = client_map["TechSolutions Ltda"]
    ld_id = client_map["Loja Digital"]
    adv_id = client_map["Advocacia Silva e Associados"]

    return [
        {
            "client_id": ts_id,
            "severity": AlertSeverity.CRITICAL,
            "alert_type": "ssl_expiring",
            "title": "Certificado SSL expira em 7 dias",
            "description": (
                "O certificado SSL de techsolutions.com.br expira em 2026-03-26. "
                "Renovacao urgente necessaria."
            ),
            "recommended_action": (
                "Renovar certificado SSL junto ao provedor. "
                "Verificar auto-renovacao do Let's Encrypt."
            ),
            "status": AlertStatus.UNREAD,
        },
        {
            "client_id": ts_id,
            "severity": AlertSeverity.HIGH,
            "alert_type": "uptime_down",
            "title": "Endpoint fora do ar",
            "description": (
                "https://app.techsolutions.com.br/api/health retornou status 503 "
                "por 15 minutos."
            ),
            "technical_data": {
                "url": "https://app.techsolutions.com.br/api/health",
                "status_code": 503,
                "response_time_ms": 30000,
                "downtime_minutes": 15,
            },
            "recommended_action": (
                "Verificar logs do servidor de aplicacao. "
                "Possivel sobrecarga ou deploy com erro."
            ),
            "status": AlertStatus.READ,
            "read_at": now,
        },
        {
            "client_id": ts_id,
            "severity": AlertSeverity.INFO,
            "alert_type": "blacklist_clear",
            "title": "IP removido de blacklist",
            "description": "IP 203.0.113.10 foi removido da DNSBL Spamhaus.",
            "status": AlertStatus.RESOLVED,
            "read_at": now,
            "resolved_at": now,
        },
        {
            "client_id": ld_id,
            "severity": AlertSeverity.CRITICAL,
            "alert_type": "uptime_down",
            "title": "Site principal fora do ar",
            "description": (
                "https://lojadigital.com.br retornou status 500 por 45 minutos."
            ),
            "technical_data": {
                "url": "https://lojadigital.com.br",
                "status_code": 500,
                "response_time_ms": None,
                "downtime_minutes": 45,
            },
            "status": AlertStatus.UNREAD,
        },
        {
            "client_id": ld_id,
            "severity": AlertSeverity.HIGH,
            "alert_type": "domain_expiring",
            "title": "Dominio expira em 14 dias",
            "description": "O dominio lojadigital.com.br expira em 2026-04-02.",
            "recommended_action": "Renovar dominio no Registro.br.",
            "status": AlertStatus.UNREAD,
        },
        {
            "client_id": adv_id,
            "severity": AlertSeverity.INFO,
            "alert_type": "ssl_renewed",
            "title": "Certificado SSL renovado",
            "description": (
                "Certificado SSL de advocaciasilva.com.br foi renovado automaticamente."
            ),
            "status": AlertStatus.READ,
            "read_at": now,
        },
    ]


async def seed_sample_data(session: AsyncSession | None = None) -> None:
    """Seed sample clients, domains, endpoints, and alerts. Idempotent."""
    own_session = session is None
    if own_session:
        session = AsyncSessionLocal()

    try:
        # Step 1: Seed operators
        print("--- Seeding operators ---")
        await seed_operators(session)

        # Step 2: Seed clients with domains and endpoints
        print("\n--- Seeding clients ---")
        client_map: dict[str, int] = {}

        for client_data in CLIENTS_DATA:
            result = await session.execute(
                select(Client).where(Client.name == client_data["name"])
            )
            existing = result.scalar_one_or_none()

            if existing:
                print(f"Client '{client_data['name']}' already exists, skipping.")
                client_map[client_data["name"]] = existing.id
                continue

            client = Client(
                name=client_data["name"],
                contact_email=client_data["contact_email"],
            )
            session.add(client)
            await session.flush()  # Get the auto-generated ID

            # Add domains
            for domain_name in client_data["domains"]:
                domain = Domain(client_id=client.id, domain=domain_name)
                session.add(domain)

            # Add endpoints
            for endpoint_url in client_data["endpoints"]:
                endpoint = Endpoint(client_id=client.id, url=endpoint_url)
                session.add(endpoint)

            client_map[client_data["name"]] = client.id
            print(
                f"Created client: {client_data['name']} "
                f"({len(client_data['domains'])} domains, "
                f"{len(client_data['endpoints'])} endpoints)"
            )

        await session.commit()

        # Step 3: Seed alerts
        print("\n--- Seeding alerts ---")
        alerts_data = _build_alerts(client_map)

        for alert_data in alerts_data:
            # Check if alert with same title and client already exists
            result = await session.execute(
                select(Alert).where(
                    Alert.client_id == alert_data["client_id"],
                    Alert.title == alert_data["title"],
                )
            )
            existing = result.scalar_one_or_none()

            if existing:
                print(f"Alert '{alert_data['title']}' already exists, skipping.")
                continue

            alert = Alert(**alert_data)
            session.add(alert)
            print(
                f"Created alert: [{alert_data['severity'].value.upper()}] "
                f"{alert_data['title']}"
            )

        await session.commit()
        print("\nSample data seed complete.")

    finally:
        if own_session:
            await session.close()


if __name__ == "__main__":
    asyncio.run(seed_sample_data())
