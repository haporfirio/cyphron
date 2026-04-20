"""Seed a self-contained demo client for screenshotting the landing page.

Creates one tenant "Acme Security" with:
  - A Supabase Auth user demo@cyphrondemo.com (password: DemoCyphron2026!)
  - An active subscription on the cheapest plan (avoids SubscriptionInactive)
  - A healthy security score (87) + 30 days of trend snapshots
  - Fresh monitor_result entries for uptime / SSL / domain / DNSBL
  - 8 alerts across all severities (fresh + resolved)
  - 3 CVE findings so the Vulnerabilidades tab has content
  - Daily AI summary + monthly Advisor summary (pre-baked text)
  - Cloudflare snapshots with fake WAF / DDoS / bot / bandwidth numbers

Idempotent: running twice just skips the existing tenant.

Usage (LOCAL only, never on prod):

    cd backend
    python -m seeds.seed_demo_client

Then log in at http://localhost:5173/login with:

    email:    demo@cyphrondemo.com
    password: DemoCyphron2026!

Cleanup when you're done:

    python -m seeds.seed_demo_client --wipe
"""
from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import AsyncSessionLocal
from app.models.ai_summary import AiSummary
from app.models.alert import Alert, AlertSeverity, AlertStatus
from app.models.client import Client, Domain, Endpoint
from app.models.client_user import ClientUser
from app.models.cloudflare_snapshot import CloudflareSnapshot
from app.models.cve_finding import CveFinding
from app.models.monitor_result import MonitorResult
from app.models.plan import Plan
from app.models.security_score import SecurityScore
from app.models.subscription import Subscription
from app.models.technology import Technology
from app.services.supabase_service import create_client_signup, _get_supabase_admin

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

DEMO_COMPANY = "Acme Security"
DEMO_EMAIL = "demo@cyphrondemo.com"
DEMO_PASSWORD = "DemoCyphron2026!"
DEMO_NAME = "Equipe Acme"
DEMO_DOMAINS = ["acmesec.com.br", "app.acmesec.com.br", "api.acmesec.com.br"]
DEMO_ENDPOINTS = [
    "https://acmesec.com.br",
    "https://app.acmesec.com.br/api/health",
    "https://api.acmesec.com.br/v1/status",
]


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


async def _find_demo_client(db: AsyncSession) -> Client | None:
    row = await db.execute(select(Client).where(Client.name == DEMO_COMPANY))
    return row.scalar_one_or_none()


async def _cheapest_plan(db: AsyncSession) -> Plan | None:
    row = await db.execute(
        select(Plan).order_by(Plan.monthly_price_cents.asc()).limit(1)
    )
    return row.scalar_one_or_none()


async def _confirm_demo_email(db: AsyncSession) -> None:
    """Mark the demo user's email as confirmed so login works immediately.
    Real signups require inbox verification; the demo user doesn't get mail."""
    from supabase_auth.types import AdminUserAttributes

    cu_row = await db.execute(
        select(ClientUser).where(ClientUser.email == DEMO_EMAIL)
    )
    cu = cu_row.scalars().first()
    if not cu:
        return
    try:
        supabase = _get_supabase_admin()
        supabase.admin.update_user_by_id(
            cu.supabase_uid,
            AdminUserAttributes(email_confirm=True),
        )
        logger.info("Confirmed email for demo auth user.")
    except Exception as exc:
        logger.warning("Could not confirm email: %s", exc)


async def _ensure_client_and_user(db: AsyncSession) -> Client:
    existing = await _find_demo_client(db)
    if existing:
        logger.info("Demo client already exists (id=%d); reusing.", existing.id)
        await _confirm_demo_email(db)
        return existing

    logger.info("Creating demo client + Supabase auth user...")
    client, _ = await create_client_signup(
        email=DEMO_EMAIL,
        password=DEMO_PASSWORD,
        name=DEMO_NAME,
        company_name=DEMO_COMPANY,
        db=db,
    )
    client.setup_status = "active"
    await db.commit()
    await _confirm_demo_email(db)
    return client


async def _ensure_domains_endpoints(db: AsyncSession, client: Client) -> None:
    # Explicit queries — lazy relationships trip MissingGreenlet in async.
    domain_rows = await db.execute(
        select(Domain.domain).where(Domain.client_id == client.id)
    )
    existing_domains = set(domain_rows.scalars().all())
    for d in DEMO_DOMAINS:
        if d not in existing_domains:
            db.add(Domain(client_id=client.id, domain=d))

    endpoint_rows = await db.execute(
        select(Endpoint.url).where(Endpoint.client_id == client.id)
    )
    existing_endpoints = set(endpoint_rows.scalars().all())
    for url in DEMO_ENDPOINTS:
        if url not in existing_endpoints:
            db.add(Endpoint(client_id=client.id, url=url))
    await db.flush()


async def _ensure_subscription(db: AsyncSession, client: Client) -> None:
    row = await db.execute(
        select(Subscription).where(Subscription.client_id == client.id)
    )
    sub = row.scalar_one_or_none()
    if sub:
        sub.status = "active"
        sub.current_period_end = _utcnow() + timedelta(days=30)
        await db.flush()
        return
    plan = await _cheapest_plan(db)
    if not plan:
        logger.warning("No plan found — skipping subscription (app may show paywall).")
        return
    db.add(Subscription(
        client_id=client.id,
        plan_id=plan.id,
        stripe_customer_id=f"cus_demo_{client.id}",
        stripe_subscription_id=f"sub_demo_{client.id}",
        status="active",
        current_period_end=_utcnow() + timedelta(days=30),
    ))
    await db.flush()


async def _reset_monitoring_tables(db: AsyncSession, client_id: int) -> None:
    """Wipe existing monitor/score/alert/summary data for the demo tenant so
    re-running produces a clean snapshot without duplicates."""
    for model in (MonitorResult, SecurityScore, Alert, AiSummary,
                  CveFinding, CloudflareSnapshot):
        await db.execute(delete(model).where(model.client_id == client_id))
    await db.flush()


async def _seed_monitor_results(db: AsyncSession, client_id: int) -> None:
    now = _utcnow()
    # 30 days of uptime checks — 99.8% availability
    for i in range(30 * 12):  # every 2h for 30 days
        checked = now - timedelta(hours=i * 2)
        status = "up" if i % 500 != 0 else "down"
        db.add(MonitorResult(
            client_id=client_id,
            monitor_type="uptime",
            target="https://acmesec.com.br",
            status=status,
            response_time_ms=238.0 + (i % 60),
            status_code=200 if status == "up" else 503,
            checked_at=checked,
        ))
    # SSL — 312 days to expiry
    db.add(MonitorResult(
        client_id=client_id,
        monitor_type="ssl",
        target="acmesec.com.br",
        status="ok",
        details={"issuer": "Let's Encrypt", "days_to_expiry": 312,
                 "expires_at": (now + timedelta(days=312)).isoformat()},
        checked_at=now,
    ))
    # Domain registration — 180 days to expiry
    db.add(MonitorResult(
        client_id=client_id,
        monitor_type="domain",
        target="acmesec.com.br",
        status="ok",
        details={"registrar": "Registro.br", "days_to_expiry": 180,
                 "expires_at": (now + timedelta(days=180)).isoformat()},
        checked_at=now,
    ))
    # DNSBL — clean across 15 lists
    db.add(MonitorResult(
        client_id=client_id,
        monitor_type="blacklist",
        target="acmesec.com.br",
        status="clean",
        details={"lists_checked": 15, "listed_on": []},
        checked_at=now,
    ))
    await db.flush()


async def _seed_score_trend(db: AsyncSession, client_id: int) -> None:
    now = _utcnow()
    categories = {
        "uptime": 22,
        "ssl": 20,
        "dns": 15,
        "blacklist": 10,
        "access_anomaly": 10,
        "cloudflare": 10,
    }
    # 30 days of trend, oscillating 82-90 around the target of 87
    for days_ago in range(30, -1, -1):
        wobble = [0, 2, -1, 1, -2, 3, -1, 0, 2, 1][days_ago % 10]
        total = 85 + wobble
        level = "excellent" if total >= 80 else "warn" if total >= 50 else "critical"
        db.add(SecurityScore(
            client_id=client_id,
            total=total,
            level=level,
            categories=categories,
            penalties=[],
            calculated_at=now - timedelta(days=days_ago, hours=2),
        ))
    await db.flush()


async def _seed_alerts(db: AsyncSession, client_id: int) -> None:
    now = _utcnow()
    items: list[dict] = [
        dict(severity=AlertSeverity.HIGH, alert_type="uptime_down",
             title="api.acmesec.com.br indisponível",
             description="O endpoint retornou 503 por 4 verificações consecutivas (≈ 8 minutos). Um reboot automático foi acionado.",
             recommended_action="Verificar logs do serviço e métricas de CPU/memória no provedor.",
             status=AlertStatus.UNREAD, minutes_ago=45),
        dict(severity=AlertSeverity.HIGH, alert_type="response_time_degraded",
             title="Latência acima do normal em app.acmesec.com.br",
             description="Tempo médio de resposta subiu de 280ms para 1240ms nas últimas 2 horas.",
             recommended_action="Investigar carga do servidor, conexões de banco e recursos de memória.",
             status=AlertStatus.UNREAD, minutes_ago=140),
        dict(severity=AlertSeverity.CRITICAL, alert_type="ssl_expiring",
             title="SSL de api.acmesec.com.br expira em 9 dias",
             description="O certificado Let's Encrypt não foi renovado automaticamente nos últimos 3 ciclos.",
             recommended_action="Verificar o cron do certbot e forçar renovação manual se necessário.",
             status=AlertStatus.UNREAD, minutes_ago=240),
        dict(severity=AlertSeverity.INFO, alert_type="cve_disclosed",
             title="Nova CVE crítica publicada para nginx 1.24.0",
             description="CVE-2026-0341 permite bypass de autenticação via header malformado.",
             recommended_action="Atualizar para nginx 1.24.2 ou aplicar patch oficial.",
             status=AlertStatus.READ, minutes_ago=720),
        dict(severity=AlertSeverity.HIGH, alert_type="cf_ddos_spike",
             title="Pico de requisições bloqueadas pelo Cloudflare WAF",
             description="1.284 requisições bloqueadas nos últimos 15 minutos (baseline: ~20).",
             recommended_action="Revisar regras de WAF e geo-IPs bloqueados.",
             status=AlertStatus.READ, minutes_ago=1440),
        dict(severity=AlertSeverity.INFO, alert_type="monitor_added",
             title="Novo monitor ativado: api.acmesec.com.br",
             description="O endpoint foi adicionado ao pool de monitoramento. Primeiro relatório disponível em 24h.",
             recommended_action=None,
             status=AlertStatus.READ, minutes_ago=2880),
        dict(severity=AlertSeverity.HIGH, alert_type="dns_anomaly",
             title="Alteração suspeita de registro DNS",
             description="Registro A de acmesec.com.br foi alterado para IP desconhecido e revertido em 4min.",
             recommended_action="Verificar com o provedor de DNS e ativar 2FA se ainda não estiver.",
             status=AlertStatus.RESOLVED, minutes_ago=5760,
             resolved_minutes_ago=5700),
        dict(severity=AlertSeverity.CRITICAL, alert_type="breach_attempt",
             title="Tentativa de acesso não autorizado bloqueada",
             description="42 tentativas consecutivas de login contra /admin a partir de 3 IPs russos.",
             recommended_action="Cloudflare já bloqueou. Revisar logs e considerar ban permanente dos ASNs.",
             status=AlertStatus.RESOLVED, minutes_ago=10080,
             resolved_minutes_ago=10000),
    ]
    for a in items:
        created = now - timedelta(minutes=a["minutes_ago"])
        resolved = (now - timedelta(minutes=a["resolved_minutes_ago"])
                    if a["status"] == AlertStatus.RESOLVED else None)
        read = created + timedelta(minutes=10) if a["status"] != AlertStatus.UNREAD else None
        db.add(Alert(
            client_id=client_id,
            severity=a["severity"],
            status=a["status"],
            alert_type=a["alert_type"],
            title=a["title"],
            description=a["description"],
            recommended_action=a["recommended_action"],
            created_at=created,
            read_at=read,
            resolved_at=resolved,
        ))
    await db.flush()


async def _seed_cves(db: AsyncSession, client_id: int) -> None:
    """Seed 3 CVEs so the Vulnerabilidades tab has content.
    Attaches them to a single Technology row (created if absent)."""
    tech_row = await db.execute(
        select(Technology).where(Technology.client_id == client_id).limit(1)
    )
    tech = tech_row.scalar_one_or_none()
    if tech is None:
        tech = Technology(
            client_id=client_id,
            name="nginx",
            version="1.24.0",
            category="web_server",
            source="header",
        )
        db.add(tech)
        await db.flush()

    now = _utcnow()
    cves = [
        ("CVE-2026-0341", 9.1, "CRITICAL",
         "Authentication bypass in nginx core allowing remote attackers to skip WAF rules via malformed Upgrade header."),
        ("CVE-2025-4891", 7.2, "HIGH",
         "Use-after-free in HTTP/2 handler of nginx 1.24.x reachable by unauthenticated requests."),
        ("CVE-2025-3127", 5.4, "MEDIUM",
         "Information disclosure via verbose error messages when debug logging is enabled in production."),
    ]
    for cve_id, score, sev, desc in cves:
        db.add(CveFinding(
            client_id=client_id,
            technology_id=tech.id,
            cve_id=cve_id,
            description=desc,
            cvss_score=score,
            cvss_severity=sev,
            published=(now - timedelta(days=14)).date().isoformat(),
            nvd_url=f"https://nvd.nist.gov/vuln/detail/{cve_id}",
            found_at=now - timedelta(hours=6),
            last_checked=now,
        ))
    await db.flush()


async def _seed_ai_summaries(db: AsyncSession, client_id: int) -> None:
    now = _utcnow()
    daily = (
        "Visão Geral: o ambiente manteve disponibilidade estável de 99,8% nas últimas 24 horas, "
        "com um episódio curto de instabilidade em api.acmesec.com.br que foi auto-recuperado em menos de 8 minutos.\n\n"
        "Eventos Críticos: nenhuma violação de dados ou invasão confirmada. Duas tentativas de força bruta contra /admin "
        "foram bloqueadas pelo Cloudflare antes de atingir o servidor.\n\n"
        "Tendências: latência média subiu de 280ms para 312ms, ainda dentro do aceitável mas sugere pressão crescente no backend.\n\n"
        "Recomendações: renovar o certificado SSL de api.acmesec.com.br (9 dias para expirar) e avaliar aumento de capacidade "
        "se a tendência de latência persistir por mais 48h."
    )
    db.add(AiSummary(
        client_id=client_id,
        summary_type="daily",
        content=daily,
        model_used="meta-llama/llama-3.3-70b-instruct",
        generated_at=now - timedelta(hours=1),
    ))
    monthly = (
        "Resumo Executivo: nos últimos 30 dias a Acme Security manteve postura de segurança consistente com score médio de 87/100. "
        "O destaque positivo foi a estabilidade do uptime (99,81%) e a ausência de incidentes confirmados. "
        "O alerta principal é a proximidade da expiração de certificados SSL em dois endpoints críticos.\n\n"
        "Prioridades:\n"
        "1. Renovar SSL de api.acmesec.com.br antes de 28/05/2026.\n"
        "2. Revisar regras WAF após pico de 1.284 bloqueios no último incidente.\n"
        "3. Considerar ativar auto-scaling para absorver picos de tráfego sem degradar latência."
    )
    db.add(AiSummary(
        client_id=client_id,
        summary_type="on_demand",
        content=monthly,
        model_used="meta-llama/llama-3.3-70b-instruct",
        generated_at=now - timedelta(hours=2),
    ))
    await db.flush()


async def _seed_cloudflare_snapshots(db: AsyncSession, client_id: int) -> None:
    now = _utcnow()
    period_start = now - timedelta(hours=24)
    snapshots = [
        ("waf", {"events": [], "count": 1284, "top_rules": [
            {"rule": "SQLi protection", "hits": 412},
            {"rule": "Managed ruleset / XSS", "hits": 287},
            {"rule": "Rate limit /api", "hits": 181},
        ]}),
        ("ddos", {"mitigated": 3, "total_traffic_gb": 2.8,
                  "largest_attack_rps": 14200}),
        ("bots", {"total_requests": 184231, "auto_blocked": 0, "verified_bots": 4812,
                  "automated_pct": 0.0}),
        ("bandwidth", {"cached_bytes": 0, "uncached_bytes": 0, "total_bytes": 0,
                       "cache_hit_ratio": 0.0}),
    ]
    for snap_type, data in snapshots:
        db.add(CloudflareSnapshot(
            client_id=client_id,
            snapshot_type=snap_type,
            data=data,
            period_start=period_start,
            period_end=now,
            pulled_at=now,
        ))
    await db.flush()


async def seed() -> None:
    async with AsyncSessionLocal() as db:
        client = await _ensure_client_and_user(db)
        await _ensure_domains_endpoints(db, client)
        await _ensure_subscription(db, client)
        await _reset_monitoring_tables(db, client.id)
        await _seed_monitor_results(db, client.id)
        await _seed_score_trend(db, client.id)
        await _seed_alerts(db, client.id)
        await _seed_cves(db, client.id)
        await _seed_ai_summaries(db, client.id)
        await _seed_cloudflare_snapshots(db, client.id)
        await db.commit()

    print("\n" + "=" * 60)
    print("  Demo client seeded.")
    print("=" * 60)
    print(f"  Login URL:  http://localhost:5173/login")
    print(f"  Email:      {DEMO_EMAIL}")
    print(f"  Password:   {DEMO_PASSWORD}")
    print(f"  Tenant:     {DEMO_COMPANY}")
    print("=" * 60)
    print("  Run with --wipe to remove this demo user + data.")
    print("=" * 60 + "\n")


async def wipe() -> None:
    async with AsyncSessionLocal() as db:
        client = await _find_demo_client(db)
        if not client:
            logger.info("No demo client found — nothing to wipe.")
            return
        # Grab supabase_uid before we drop the client_user row
        cu_row = await db.execute(
            select(ClientUser).where(ClientUser.client_id == client.id)
        )
        cu = cu_row.scalars().first()
        supabase_uid = cu.supabase_uid if cu else None

        # Cascade on the Client row handles everything FK'd to it
        await db.delete(client)
        await db.commit()

    # Supabase Auth user isn't FK'd to our DB — delete separately
    if supabase_uid:
        try:
            supabase = _get_supabase_admin()
            supabase.admin.delete_user(supabase_uid)
            logger.info("Deleted Supabase auth user %s", supabase_uid)
        except Exception as exc:
            logger.warning("Could not delete Supabase auth user %s: %s", supabase_uid, exc)

    print(f"\n  Demo client and auth user removed.\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed demo client for landing screenshots.")
    parser.add_argument("--wipe", action="store_true", help="Remove the demo client instead of creating it.")
    args = parser.parse_args()
    asyncio.run(wipe() if args.wipe else seed())


if __name__ == "__main__":
    main()
