# Phase 2: Simple Monitors - Research

**Researched:** 2026-03-21
**Domain:** Backend task scheduling (Celery), network monitoring (SSL/WHOIS/DNSBL/HTTP), frontend data visualization (sparklines), notification delivery (Telegram)
**Confidence:** HIGH

## Summary

Phase 2 transforms Cyphron from a static dashboard into an active monitoring system. The core architecture is straightforward: Celery Beat schedules periodic tasks that run in Celery workers, each task performs a specific check (HTTP health, SSL expiry, domain expiry, DNSBL lookup), stores results in PostgreSQL, and creates Alert records when thresholds are crossed. The Telegram notification channel is a simple HTTP POST to the Bot API -- no framework needed since we only send messages, never receive them.

The backend stack is already partially in place: `celery[redis]` and `redis` are in requirements.txt, Redis is in docker-compose.yml, and `REDIS_URL` is configured in settings. What remains is creating the Celery app instance, defining tasks, and wiring up Beat scheduling. The critical architectural decision is that Celery workers run synchronously -- they need a separate sync SQLAlchemy engine (`psycopg` driver) distinct from FastAPI's async engine (`asyncpg` driver).

The frontend work centers on replacing placeholder health indicators with live data and adding sparkline visualizations. Recharts is the standard choice -- it composes well with the existing React/shadcn stack and its `LineChart` component with hidden axes produces clean sparklines inside `ResponsiveContainer`.

**Primary recommendation:** Use Celery Beat with static schedule in `celery_app.py`, sync SQLAlchemy sessions in workers via `psycopg`, Python stdlib `ssl`+`socket` for SSL checks, `python-whois` for domain expiry with fallback parsing for .com.br, `pydnsbl` for DNSBL lookups, raw `httpx` POST for Telegram (no bot framework), and Recharts for frontend sparklines.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** Alerta com escalacao automatica -- primeira falha gera alerta HIGH, escala para CRITICAL apos periodo de downtime continuo
- **D-02:** Auto-resolve -- quando endpoint volta ao normal, sistema marca alerta como "resolvido" automaticamente e registra tempo total de downtime
- **D-03:** Anti-flapping por incidente -- quedas proximas sao agrupadas num unico alerta com contador (ex: "Endpoint X instavel -- 3 quedas nos ultimos 10min"). Detalhes de cada queda ficam no `technical_data` do alerta
- **D-04:** Alertas INFO nao existem para monitors simples -- so HIGH e CRITICAL para manter noise baixo (alert fatigue e o risco #1)
- **D-05:** Card colapsado mostra status + metrica chave por indicador: Uptime "99.8%" | SSL "42 dias" | Dominio "128 dias" | Blacklist "Limpo"
- **D-06:** Card expandido mostra metricas + mini historico: sparkline de response time 24h (uptime), data exata de expiracao (SSL/dominio), quantidade de listas checadas + resultado (blacklist)
- **D-07:** Sparkline de Uptime plota response time ao longo de 24h (mostra picos de latencia)
- **D-08:** Thresholds de cor -- SSL: verde >30d, amarelo 14-30d, vermelho <14d. Dominio: verde >60d, amarelo 14-60d, vermelho <14d. Blacklist: qualquer listagem = vermelho imediato
- **D-09:** Thresholds de response time para Uptime ficam na discretion do Claude (valores sensatos para PMEs brasileiras)
- **D-10:** Telegram entra na Phase 2 -- bot envia DM individual para cada operador (nao grupo, nao canal)
- **D-11:** Mensagem inclui: resumo do alerta + acao recomendada + link direto pro alerta no dashboard
- **D-12:** So HIGH e CRITICAL disparam Telegram
- **D-13:** Configuravel por cliente -- operador pode silenciar Telegram para clientes especificos (ex: cliente em manutencao)
- **D-14:** Intervalos default por natureza do monitor: Uptime a cada 3 minutos, SSL/Dominio 1x por dia, Blacklist a cada 1 hora
- **D-15:** Intervalos configuraveis por cliente -- operador ajusta na pagina de edicao do cliente, secao "Configuracoes de monitoramento"

### Claude's Discretion
- Janela de tempo para escalacao HIGH->CRITICAL (recomendacao: 10 minutos de downtime continuo)
- Thresholds de response time para cores verde/amarelo/vermelho do Uptime (recomendacao: verde <500ms, amarelo 500ms-2000ms, vermelho >2000ms)
- Implementacao exata dos sparklines (recomendacao: Recharts LineChart sem eixos)
- Quais DNSBLs consultar e quantas (recomendacao: lista curada de ~15 DNSBLs confiaveis)
- Tratamento de WHOIS para dominios .com.br (recomendacao: fallback regex para Registro.br)
- Horario ideal para checks diarios de SSL/Dominio (recomendacao: 03:00 UTC -- baixa carga)
- Design da secao "Configuracoes de monitoramento" na pagina do cliente (recomendacao: accordion/collapsible abaixo dos campos existentes)
- Configuracao do bot Telegram (recomendacao: token em env var, chat_id por operador em settings table)

### Deferred Ideas (OUT OF SCOPE)
- Thresholds customizaveis por cliente (ex: response time aceitavel diferente por cliente) -- backlog, default global e suficiente no MVP
- Alertas por email para operadores -- backlog, Telegram + dashboard e suficiente
- Historico de uptime com SLA % mensal -- Phase 4 (relatorios)
- Dashboard com WebSocket para updates real-time -- complexidade alta, polling e suficiente pra 2 operadores
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| UPTM-01 | Sistema verifica HTTP health de endpoints cadastrados a cada 1-5 minutos | Celery Beat with `timedelta(minutes=3)` default; httpx for HTTP requests; sync worker with psycopg driver |
| UPTM-02 | Sistema registra response time e HTTP status code de cada check | New `monitor_results` table stores each check result; dashboard API aggregates for sparklines |
| UPTM-03 | Sistema gera alerta quando endpoint esta down ou response time excede threshold | Alert creation via existing AlertRepository; escalation logic HIGH->CRITICAL after continuous downtime |
| CERT-01 | Sistema verifica expiracao de certificado SSL de cada dominio cadastrado | Python stdlib `ssl` + `socket` modules -- no external dependency needed |
| CERT-02 | Sistema gera alerta 30, 14 e 7 dias antes da expiracao do SSL | Daily crontab check at 03:00 UTC; threshold comparison with alert deduplication |
| DOMN-01 | Sistema verifica expiracao de dominio via WHOIS lookup | `python-whois` library with fallback parsing for .com.br (Registro.br) |
| DOMN-02 | Sistema gera alerta 60, 30 e 14 dias antes da expiracao do dominio | Same daily check as SSL; wider threshold windows per D-08 |
| BLST-01 | Sistema verifica IPs dos clientes contra DNSBLs | `pydnsbl` async library with curated provider list (~15 reliable DNSBLs) |
| BLST-02 | Sistema gera alerta quando IP e detectado em blacklist | Any listing = immediate HIGH alert per D-08 |
| ALRT-01 | Operador recebe notificacao interna (dashboard + opcional Telegram) quando evento HIGH ou CRITICAL | Dashboard alerts via existing system; Telegram via httpx POST to Bot API; per-client muting support |
</phase_requirements>

## Standard Stack

### Core (Backend -- New Dependencies)

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| psycopg[binary] | >=3.3.3 | Sync PostgreSQL driver for Celery workers | Modern psycopg v3 -- SQLAlchemy's recommended sync PG driver; workers cannot use asyncpg |
| pydnsbl | >=1.1.7 | Async DNSBL blacklist checking | Checks 50+ lists in <1 second via aiodns; MIT license; maintained (Mar 2025) |
| python-whois | >=0.9.4 | WHOIS domain expiry lookup | Parses expiration_date for popular TLDs; includes .br regex pattern |

### Core (Backend -- Already Installed)

| Library | Version | Purpose | Already In |
|---------|---------|---------|------------|
| celery[redis] | >=5.5.3 | Distributed task queue + Beat scheduler | requirements.txt |
| redis | >=6.2.0 | Celery broker and result backend | requirements.txt |
| httpx | >=0.28.1 | HTTP client for uptime checks AND Telegram API calls | requirements.txt |

### Core (Frontend -- New Dependency)

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| recharts | >=3.8.0 | Sparkline charts for response time visualization | React-native charting; composes with existing stack; ResponsiveContainer for fluid sizing |

### Core (Frontend -- Already Installed)

| Library | Version | Purpose | Already In |
|---------|---------|---------|------------|
| @tanstack/react-query | >=5.91.2 | Data fetching + polling for live dashboard | package.json |
| date-fns | >=4.1.0 | Date formatting for expiry display | package.json |
| lucide-react | >=0.577.0 | Icons for status indicators | package.json |

### Core (Backend -- Standard Library, No Install)

| Module | Purpose | Notes |
|--------|---------|-------|
| ssl | SSL certificate retrieval and parsing | `ssl.get_server_certificate()` + `ssl.PEM_cert_to_DER_cert()` |
| socket | TCP connection for SSL handshake | Used with ssl module for certificate fetching |
| struct | Not needed -- ssl module handles parsing | - |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| python-whois | whois (pip) | Different package, less maintained; python-whois has more TLD coverage |
| pydnsbl | Manual DNS queries with aiodns | pydnsbl abstracts provider management and result parsing; no reason to rewrite |
| Recharts | Tremor SparkChart | Tremor adds Recharts as dependency anyway; Recharts directly is lighter and more flexible |
| Recharts | react-sparklines | react-sparklines is unmaintained (last update 2019); Recharts is actively maintained |
| httpx (Telegram) | aiogram | Overkill -- aiogram is a full bot framework; we only POST messages, never receive |
| httpx (Telegram) | python-telegram-bot | Same -- full framework; httpx POST is 5 lines of code |
| psycopg[binary] | psycopg2-binary | psycopg2 is legacy; psycopg v3 is the modern SQLAlchemy-recommended driver |

**Installation (backend):**
```bash
pip install "psycopg[binary]>=3.3.3" "pydnsbl>=1.1.7" "python-whois>=0.9.4"
```

**Installation (frontend):**
```bash
npm install recharts
```

## Architecture Patterns

### Recommended Project Structure (New Files)
```
backend/
  app/
    celery_app.py          # Celery app instance + beat_schedule config
    database_sync.py       # Sync engine + session factory for Celery workers
    monitors/
      __init__.py
      base.py              # Base monitor class with alert creation logic
      uptime.py            # HTTP health check task
      ssl_monitor.py       # SSL certificate expiry check task
      domain_monitor.py    # WHOIS domain expiry check task
      blacklist.py         # DNSBL blacklist check task
    services/
      telegram_service.py  # Telegram Bot API notification sender
      monitor_service.py   # Shared monitor logic (dedup, escalation, resolve)
    models/
      monitor_result.py    # MonitorResult model for check history
      monitor_config.py    # Per-client monitoring config (intervals, muting)
      operator_settings.py # Operator Telegram chat_id and preferences

frontend/
  src/
    components/features/dashboard/
      UptimeSparkline.tsx   # Recharts sparkline for response time
      MonitorMetric.tsx     # Metric display for SSL/Domain/Blacklist
    types/
      monitor.ts            # Monitor result types
```

### Pattern 1: Celery App with Beat Schedule
**What:** Single celery_app.py file defining the app instance and all periodic schedules
**When to use:** Always -- this is the entry point for `celery -A app.celery_app worker` and `celery -A app.celery_app beat`
**Example:**
```python
# backend/app/celery_app.py
from celery import Celery
from celery.schedules import crontab
from datetime import timedelta

from app.config import settings

celery_app = Celery(
    "cyphron",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
)

celery_app.conf.update(
    timezone="UTC",
    enable_utc=True,
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    task_track_started=True,
    worker_hijack_root_logger=False,
)

celery_app.conf.beat_schedule = {
    "check-uptime-every-3-minutes": {
        "task": "app.monitors.uptime.check_all_endpoints",
        "schedule": timedelta(minutes=3),
    },
    "check-blacklist-every-hour": {
        "task": "app.monitors.blacklist.check_all_ips",
        "schedule": timedelta(hours=1),
    },
    "check-ssl-daily": {
        "task": "app.monitors.ssl_monitor.check_all_certificates",
        "schedule": crontab(hour=3, minute=0),  # 03:00 UTC
    },
    "check-domains-daily": {
        "task": "app.monitors.domain_monitor.check_all_domains",
        "schedule": crontab(hour=3, minute=30),  # 03:30 UTC
    },
}

# Import tasks so Celery discovers them
celery_app.autodiscover_tasks(["app.monitors"])
```

### Pattern 2: Sync Database Session for Celery Workers
**What:** Separate sync engine using psycopg driver, distinct from FastAPI's async engine
**When to use:** Every Celery task that touches the database
**Example:**
```python
# backend/app/database_sync.py
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

from app.config import settings

# Convert async URL to sync: postgresql+asyncpg:// -> postgresql+psycopg://
SYNC_DATABASE_URL = settings.DATABASE_URL.replace("+asyncpg", "+psycopg")

sync_engine = create_engine(
    SYNC_DATABASE_URL,
    pool_size=5,
    max_overflow=10,
    pool_pre_ping=True,
)

SyncSessionLocal = sessionmaker(bind=sync_engine, class_=Session, expire_on_commit=False)


def get_sync_db():
    """Context manager for sync database sessions in Celery tasks."""
    session = SyncSessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
```

### Pattern 3: Monitor Task with Alert Deduplication
**What:** Each monitor task iterates clients, performs check, stores result, creates/updates alerts with dedup logic
**When to use:** All four monitor types follow this pattern
**Example:**
```python
# backend/app/monitors/uptime.py
import httpx
from app.celery_app import celery_app
from app.database_sync import get_sync_db
from app.models.monitor_result import MonitorResult
from app.models.alert import Alert, AlertSeverity, AlertStatus
from app.models.client import Client, Endpoint

@celery_app.task(name="app.monitors.uptime.check_all_endpoints")
def check_all_endpoints():
    """Check HTTP health of all registered endpoints."""
    db = next(get_sync_db())
    try:
        clients = db.query(Client).all()
        for client in clients:
            for endpoint in client.endpoints:
                _check_single_endpoint(db, client, endpoint)
        db.commit()
    finally:
        db.close()


def _check_single_endpoint(db, client, endpoint):
    """Check one endpoint and record result."""
    try:
        response = httpx.get(
            endpoint.url,
            timeout=10.0,
            follow_redirects=True,
        )
        status_code = response.status_code
        response_time_ms = response.elapsed.total_seconds() * 1000
        is_up = 200 <= status_code < 400
    except httpx.RequestError:
        status_code = 0
        response_time_ms = 0
        is_up = False

    # Store result
    result = MonitorResult(
        client_id=client.id,
        monitor_type="uptime",
        target=endpoint.url,
        status="up" if is_up else "down",
        response_time_ms=response_time_ms,
        status_code=status_code,
        details={"url": endpoint.url},
    )
    db.add(result)

    # Alert logic: create/escalate/resolve
    if not is_up:
        _handle_downtime(db, client, endpoint, status_code)
    else:
        _handle_recovery(db, client, endpoint, response_time_ms)
```

### Pattern 4: SSL Certificate Check with stdlib
**What:** Using Python's built-in ssl + socket modules to fetch and parse certificate expiry
**When to use:** CERT-01, CERT-02 checks
**Example:**
```python
# backend/app/monitors/ssl_monitor.py
import ssl
import socket
import datetime

def get_ssl_expiry(hostname: str, port: int = 443) -> datetime.datetime | None:
    """Fetch SSL certificate expiry date for a hostname."""
    context = ssl.create_default_context()
    try:
        with socket.create_connection((hostname, port), timeout=10) as sock:
            with context.wrap_socket(sock, server_hostname=hostname) as ssock:
                cert = ssock.getpeercert()
                if cert and "notAfter" in cert:
                    expiry_str = cert["notAfter"]
                    # Format: 'Jan  5 09:33:21 2027 GMT'
                    return datetime.datetime.strptime(
                        expiry_str, "%b %d %H:%M:%S %Y %Z"
                    )
    except (socket.timeout, socket.error, ssl.SSLError, OSError):
        return None
    return None
```

### Pattern 5: Telegram Notification via httpx (No Framework)
**What:** Direct HTTP POST to Telegram Bot API -- no bot framework needed
**When to use:** ALRT-01 -- sending notifications to operators
**Example:**
```python
# backend/app/services/telegram_service.py
import httpx
import logging

from app.config import settings

logger = logging.getLogger(__name__)

TELEGRAM_API_URL = "https://api.telegram.org/bot{token}/sendMessage"

def send_telegram_alert(chat_id: str, text: str, alert_id: int | None = None) -> bool:
    """Send a Telegram message to an operator. Returns True on success."""
    token = settings.TELEGRAM_BOT_TOKEN
    if not token:
        logger.warning("TELEGRAM_BOT_TOKEN not configured, skipping notification")
        return False

    url = TELEGRAM_API_URL.format(token=token)
    dashboard_link = ""
    if alert_id:
        dashboard_link = f"\n\n[Ver no Dashboard]({settings.FRONTEND_URL}/alertas/{alert_id})"

    payload = {
        "chat_id": chat_id,
        "text": text + dashboard_link,
        "parse_mode": "Markdown",
        "disable_web_page_preview": True,
    }

    try:
        response = httpx.post(url, json=payload, timeout=10.0)
        response.raise_for_status()
        return True
    except httpx.HTTPError as e:
        logger.error(f"Telegram notification failed: {e}")
        return False
```

### Pattern 6: Dashboard API with Real Monitor Data
**What:** Replace hardcoded HEALTH_INDICATORS with queries to monitor_results table
**When to use:** Updating the existing dashboard endpoint
**Example:**
```python
# In dashboard.py -- replace HEALTH_INDICATORS with computed values
def compute_health_status(session, client_id):
    """Compute health status for all 4 indicators from latest monitor results."""
    # Uptime: latest check status + 24h uptime percentage
    uptime_result = get_latest_result(session, client_id, "uptime")
    uptime_pct = get_uptime_percentage(session, client_id, hours=24)

    # SSL: days until earliest expiry
    ssl_result = get_latest_result(session, client_id, "ssl")
    ssl_days = ssl_result.details.get("days_remaining") if ssl_result else None

    # Domain: days until earliest expiry
    domain_result = get_latest_result(session, client_id, "domain")
    domain_days = domain_result.details.get("days_remaining") if domain_result else None

    # Blacklist: latest check result
    bl_result = get_latest_result(session, client_id, "blacklist")
    bl_clean = bl_result and not bl_result.details.get("blacklisted", False)

    return {
        "Uptime": _uptime_indicator(uptime_pct),
        "SSL": _ssl_indicator(ssl_days),
        "CVE": {"status": "pending", "label": "Aguardando"},  # Phase 3
        "Blacklist": _blacklist_indicator(bl_clean, bl_result),
    }
```

### Pattern 7: Recharts Sparkline (No Axes, Responsive)
**What:** Minimal LineChart using Recharts with no axes, no grid, no legend
**When to use:** D-07 -- sparkline of response time in expanded client view
**Example:**
```tsx
// frontend/src/components/features/dashboard/UptimeSparkline.tsx
import { ResponsiveContainer, LineChart, Line, Tooltip } from "recharts";

interface SparklineProps {
  data: { time: string; ms: number }[];
}

export function UptimeSparkline({ data }: SparklineProps) {
  if (!data.length) return <span className="text-xs text-[#94a3b8]">Sem dados</span>;

  return (
    <div className="h-10 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data}>
          <Line
            type="monotone"
            dataKey="ms"
            stroke="#3b82f6"
            strokeWidth={1.5}
            dot={false}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: "#1e293b",
              border: "1px solid #334155",
              borderRadius: "0.375rem",
              fontSize: "0.75rem",
            }}
            labelStyle={{ color: "#94a3b8" }}
            formatter={(value: number) => [`${value}ms`, "Response Time"]}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
```

### Anti-Patterns to Avoid
- **Running async code inside Celery tasks:** Celery workers are synchronous. Do NOT use `asyncio.run()` or async sessions in tasks. Use the sync engine with psycopg driver.
- **Sharing database connections between workers:** Each worker process needs its own connection pool. Use `pool_pre_ping=True` and create the engine at module level.
- **Running multiple Beat instances:** Beat is NOT safe to run as multiple instances. Always run exactly one `celery beat` process. Duplicate schedules will fire duplicate tasks.
- **Creating alerts on every check failure:** This causes alert flood. Use deduplication: check for existing unresolved alert before creating a new one.
- **Using `whois` command-line tool directly:** Platform-dependent, unreliable. Use the `python-whois` library which handles parsing internally.
- **Polling dashboard every few seconds:** Wasteful for 2 operators. Use React Query's `refetchInterval` of 30-60 seconds, not real-time.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| DNSBL IP checking | Custom DNS reverse-lookup + query per list | pydnsbl | Handles 50+ providers, async batching, result parsing, error handling for unresponsive lists |
| WHOIS parsing | Raw socket + regex per TLD | python-whois | TLD-specific parsers already maintained; date normalization across formats |
| SSL certificate retrieval | OpenSSL subprocess | Python stdlib ssl + socket | Built-in, cross-platform, no binary dependency |
| Periodic task scheduling | Custom cron/timer threads | Celery Beat | Handles missed beats, timezone awareness, single-instance safety |
| Chart rendering | SVG by hand or canvas drawing | Recharts | Responsive, React-native, tooltip support, battle-tested |
| Telegram message sending | Full bot framework (aiogram/python-telegram-bot) | httpx.post to Bot API | We only send messages; a framework is massive overhead for a single POST endpoint |
| Alert deduplication | Ad-hoc per-monitor logic | Shared monitor_service.py | Dedup, escalation, auto-resolve, anti-flapping are cross-cutting concerns |

**Key insight:** The monitoring checks themselves are simple (HTTP GET, SSL handshake, DNS query, WHOIS lookup). The complexity lives in the alert lifecycle (deduplication, escalation, auto-resolve, anti-flapping). Invest engineering time in a solid `monitor_service.py`, not in the checks themselves.

## Common Pitfalls

### Pitfall 1: Celery Workers Using Async Database Engine
**What goes wrong:** Import error or event loop crash when Celery task tries to use `AsyncSession` from FastAPI's database.py
**Why it happens:** Celery workers run in a synchronous process. asyncpg requires an event loop. There is no running event loop in a Celery worker.
**How to avoid:** Create a separate `database_sync.py` with `create_engine` (not `create_async_engine`) and `psycopg` driver (not `asyncpg`). Convert the connection string: `postgresql+asyncpg://` -> `postgresql+psycopg://`
**Warning signs:** `RuntimeError: no running event loop` or `SyntaxError: await outside async function`

### Pitfall 2: Alert Flood (Alert Fatigue)
**What goes wrong:** Every failed check creates a new alert. Operator sees 200 alerts for one outage.
**Why it happens:** No deduplication logic -- check fails every 3 minutes, creates alert each time.
**How to avoid:** Before creating a new alert, query for existing unresolved alert of same type + same target. If found, increment the flap counter in `technical_data` instead of creating new. Only create new alert when no active alert exists.
**Warning signs:** Alert count growing linearly with check frequency during an outage.

### Pitfall 3: Multiple Beat Instances
**What goes wrong:** Tasks fire 2x or 3x their scheduled rate, causing duplicate alerts and wasted resources.
**Why it happens:** Developer runs `celery beat` in multiple terminals, or both worker and beat in same process without realizing it.
**How to avoid:** Run beat as a single process: `celery -A app.celery_app beat --loglevel=info`. In development, use `celery -A app.celery_app worker --beat --loglevel=info` (combined mode is fine for dev only).
**Warning signs:** Alert timestamps exactly N seconds apart matching the schedule interval, but appearing in pairs/triples.

### Pitfall 4: WHOIS Rate Limiting and .com.br Parsing
**What goes wrong:** WHOIS lookups fail or return garbled data for Brazilian domains.
**Why it happens:** (1) Registro.br rate-limits WHOIS queries aggressively. (2) python-whois parser may not correctly extract `expiration_date` from Registro.br's response format. (3) Some WHOIS servers block automated queries.
**How to avoid:** (1) Throttle WHOIS checks -- once per day is sufficient. (2) Add fallback regex parsing for .br domains: look for `expires:` line in raw WHOIS text. (3) Catch exceptions and store "check failed" result rather than crashing. (4) Log raw WHOIS response on first .br check to validate parser.
**Warning signs:** `expiration_date` returning `None` for .com.br domains that clearly have expiry dates.

### Pitfall 5: SSL Check Failing on SNI-Required Hosts
**What goes wrong:** ssl.getpeercert() returns wrong certificate or connection fails.
**Why it happens:** Server requires Server Name Indication (SNI) to select the correct certificate. Without `server_hostname` in `wrap_socket()`, the default/wrong cert is returned.
**How to avoid:** Always pass `server_hostname=hostname` to `context.wrap_socket()`. The code example in Pattern 4 already does this.
**Warning signs:** Certificate `notAfter` date doesn't match what the browser shows for the same domain.

### Pitfall 6: Celery Task Importing FastAPI Dependencies
**What goes wrong:** Circular imports or FastAPI app initialization inside Celery worker.
**Why it happens:** Task file imports from `app.api.deps` or `app.main`, triggering FastAPI app creation inside the Celery worker process.
**How to avoid:** Celery tasks should only import from: `app.celery_app`, `app.database_sync`, `app.models.*`, `app.config`. Never import from `app.api.*` or `app.main`.
**Warning signs:** Celery worker startup log shows FastAPI/uvicorn initialization messages.

### Pitfall 7: Recharts Bundle Size
**What goes wrong:** Recharts adds ~200KB gzipped to the frontend bundle.
**Why it happens:** Full Recharts includes all chart types (Bar, Pie, Radar, etc.) even when only LineChart is used.
**How to avoid:** Import only the components you need: `import { LineChart, Line, ResponsiveContainer, Tooltip } from "recharts"`. Recharts supports tree-shaking when using named imports. Verify with `npm run build` that the bundle size is acceptable.
**Warning signs:** Build output showing recharts chunk >300KB.

## Code Examples

### MonitorResult Model (Database Schema)
```python
# backend/app/models/monitor_result.py
import datetime
from sqlalchemy import String, ForeignKey, Float, Integer, JSON, func, Index
from sqlalchemy.orm import Mapped, mapped_column
from .base import Base

class MonitorResult(Base):
    __tablename__ = "monitor_results"
    __table_args__ = (
        Index("ix_monitor_results_lookup", "client_id", "monitor_type", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id", ondelete="CASCADE"))
    monitor_type: Mapped[str] = mapped_column(String(50))  # uptime, ssl, domain, blacklist
    target: Mapped[str] = mapped_column(String(2048))  # URL, domain, or IP
    status: Mapped[str] = mapped_column(String(50))  # up/down, valid/expiring/expired, clean/listed
    response_time_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    status_code: Mapped[int | None] = mapped_column(Integer, nullable=True)
    details: Mapped[dict | None] = mapped_column(type_=JSON, nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(server_default=func.now())
```

### MonitorConfig Model (Per-Client Settings)
```python
# backend/app/models/monitor_config.py
import datetime
from sqlalchemy import String, ForeignKey, Integer, Boolean, func
from sqlalchemy.orm import Mapped, mapped_column
from .base import Base

class MonitorConfig(Base):
    __tablename__ = "monitor_configs"

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id", ondelete="CASCADE"), unique=True)
    uptime_interval_minutes: Mapped[int] = mapped_column(Integer, default=3)
    ssl_check_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    domain_check_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    blacklist_interval_minutes: Mapped[int] = mapped_column(Integer, default=60)
    telegram_muted: Mapped[bool] = mapped_column(Boolean, default=False)
    updated_at: Mapped[datetime.datetime | None] = mapped_column(
        onupdate=func.now(), nullable=True
    )
```

### DNSBL Check with pydnsbl
```python
# backend/app/monitors/blacklist.py
import pydnsbl
from pydnsbl.providers import Provider

# Curated list of reliable DNSBLs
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
    Provider("cbl.abuseat.org"),
    Provider("dnsbl.dronebl.org"),
    Provider("access.redhawk.org"),
    Provider("rbl.interserver.net"),
]

def check_ip_blacklist(ip: str) -> dict:
    """Check an IP against curated DNSBL providers."""
    checker = pydnsbl.DNSBLIpChecker(providers=DNSBL_PROVIDERS)
    result = checker.check(ip)
    return {
        "ip": result.addr,
        "blacklisted": result.blacklisted,
        "detected_by": [str(p) for p in result.detected_by],
        "checked_count": len(DNSBL_PROVIDERS),
        "failed_providers": [str(p) for p in result.failed_providers],
    }
```

### WHOIS with .com.br Fallback
```python
# backend/app/monitors/domain_monitor.py
import re
import datetime
import logging
import whois

logger = logging.getLogger(__name__)

def get_domain_expiry(domain: str) -> datetime.datetime | None:
    """Get domain expiration date with fallback for .br domains."""
    try:
        w = whois.whois(domain)
        expiry = w.expiration_date

        # Handle list (some TLDs return multiple dates)
        if isinstance(expiry, list):
            expiry = expiry[0]

        if isinstance(expiry, datetime.datetime):
            return expiry

        # Fallback for .br domains: parse raw text
        if domain.endswith(".br") and hasattr(w, "text"):
            return _parse_br_expiry(w.text)

    except Exception as e:
        logger.warning(f"WHOIS lookup failed for {domain}: {e}")

    return None


def _parse_br_expiry(raw_text: str) -> datetime.datetime | None:
    """Parse Registro.br WHOIS response for expiry date."""
    # Registro.br format: "expires:     20270315"  or "expires:     2027-03-15"
    patterns = [
        r"expires:\s+(\d{4}-?\d{2}-?\d{2})",
        r"expiration.*?:\s+(\d{4}-?\d{2}-?\d{2})",
    ]
    for pattern in patterns:
        match = re.search(pattern, raw_text, re.IGNORECASE)
        if match:
            date_str = match.group(1).replace("-", "")
            try:
                return datetime.datetime.strptime(date_str, "%Y%m%d")
            except ValueError:
                continue
    return None
```

### Dashboard Sparkline Data Endpoint
```python
# New endpoint to serve sparkline data for a client's uptime
@router.get("/{client_id}/sparkline")
async def get_uptime_sparkline(
    client_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get last 24h of uptime response times for sparkline chart."""
    cutoff = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) - datetime.timedelta(hours=24)
    result = await session.execute(
        select(MonitorResult.created_at, MonitorResult.response_time_ms)
        .where(
            MonitorResult.client_id == client_id,
            MonitorResult.monitor_type == "uptime",
            MonitorResult.created_at >= cutoff,
        )
        .order_by(MonitorResult.created_at.asc())
    )
    rows = result.all()
    return [
        {"time": row.created_at.isoformat(), "ms": round(row.response_time_ms or 0, 1)}
        for row in rows
    ]
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| psycopg2 for sync PG | psycopg v3 (psycopg) | 2023+ | Modern driver; SQLAlchemy recommends it; better typing support |
| django-celery-beat (DB-stored schedules) | Static beat_schedule in config | Always for non-Django | No DB dependency for schedule; config-driven; simpler |
| pyOpenSSL for cert parsing | stdlib ssl module | Python 3.4+ | No C extension dependency; getpeercert() returns parsed dict |
| python-telegram-bot sync | httpx POST (or aiohttp) | When you only send | Full bot frameworks are for bots that receive + process commands |
| D3.js for charts | Recharts (React wrapper for D3) | 2019+ | Component-based API; no imperative D3 code |
| react-sparklines | Recharts LineChart (axes hidden) | 2023+ | react-sparklines unmaintained since 2019; Recharts is actively developed |

**Deprecated/outdated:**
- `psycopg2`: Legacy driver, use psycopg v3 instead
- `react-sparklines`: Last npm publish 2019, not compatible with React 19
- `pyOpenSSL` for simple cert checking: overkill, stdlib ssl is sufficient

## Open Questions

1. **pydnsbl async in sync Celery context**
   - What we know: pydnsbl is async-native (uses aiodns). Celery tasks are synchronous.
   - What's unclear: Whether pydnsbl's `checker.check()` method transparently handles the async/sync boundary, or if it requires an event loop.
   - Recommendation: Test in implementation. If pydnsbl requires async, wrap with `asyncio.run()` inside the Celery task (acceptable since DNS queries are I/O-bound and fast). The library README examples show `checker.check()` being called without await, suggesting it handles this internally.

2. **Registro.br WHOIS rate limits**
   - What we know: Registro.br has undocumented rate limits and may block automated queries.
   - What's unclear: Exact rate limit thresholds. Whether python-whois handles .com.br natively or needs fallback.
   - Recommendation: Daily checks (once per 24h per domain) should stay well under any reasonable rate limit. Add error handling and log raw response on first .br check for validation.

3. **MonitorResult table growth**
   - What we know: At 3-minute intervals, 5 clients with 3 endpoints each = ~7,200 rows/day = ~2.6M rows/year.
   - What's unclear: Performance impact on dashboard sparkline queries over time.
   - Recommendation: Add composite index on (client_id, monitor_type, created_at). Consider data retention policy (delete results older than 90 days) in a future phase. For now, 2.6M rows is well within PostgreSQL's capability with proper indexing.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 8.3.5 + pytest-asyncio 0.26.0 |
| Config file | `backend/pyproject.toml` ([tool.pytest.ini_options]) |
| Quick run command | `cd backend && python -m pytest tests/ -x --timeout=30` |
| Full suite command | `cd backend && python -m pytest tests/ --timeout=30 -v` |

### Phase Requirements -> Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| UPTM-01 | Celery task checks endpoints periodically | unit | `python -m pytest tests/test_monitors.py::test_uptime_check -x` | Wave 0 |
| UPTM-02 | MonitorResult records response time and status code | unit | `python -m pytest tests/test_monitors.py::test_monitor_result_stored -x` | Wave 0 |
| UPTM-03 | Alert created when endpoint is down | unit | `python -m pytest tests/test_monitors.py::test_uptime_alert_on_down -x` | Wave 0 |
| CERT-01 | SSL expiry date retrieved for domain | unit | `python -m pytest tests/test_monitors.py::test_ssl_expiry_check -x` | Wave 0 |
| CERT-02 | Alert at 30/14/7 day thresholds | unit | `python -m pytest tests/test_monitors.py::test_ssl_threshold_alerts -x` | Wave 0 |
| DOMN-01 | WHOIS expiry date retrieved | unit | `python -m pytest tests/test_monitors.py::test_domain_expiry_check -x` | Wave 0 |
| DOMN-02 | Alert at 60/30/14 day thresholds | unit | `python -m pytest tests/test_monitors.py::test_domain_threshold_alerts -x` | Wave 0 |
| BLST-01 | IP checked against DNSBLs | unit | `python -m pytest tests/test_monitors.py::test_blacklist_check -x` | Wave 0 |
| BLST-02 | Alert when IP is blacklisted | unit | `python -m pytest tests/test_monitors.py::test_blacklist_alert -x` | Wave 0 |
| ALRT-01 | Telegram notification sent for HIGH/CRITICAL | unit | `python -m pytest tests/test_monitors.py::test_telegram_notification -x` | Wave 0 |

### Sampling Rate
- **Per task commit:** `cd backend && python -m pytest tests/ -x --timeout=30`
- **Per wave merge:** `cd backend && python -m pytest tests/ --timeout=30 -v`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `tests/test_monitors.py` -- covers UPTM-01..03, CERT-01..02, DOMN-01..02, BLST-01..02, ALRT-01
- [ ] `tests/test_monitor_service.py` -- covers alert deduplication, escalation, auto-resolve, anti-flapping
- [ ] `tests/conftest.py` -- needs new fixtures: `sample_monitor_result`, `sample_monitor_config` (extend existing conftest)
- [ ] Mock fixtures for external services: httpx responses, ssl.getpeercert, whois.whois, pydnsbl.check, Telegram API

## Sources

### Primary (HIGH confidence)
- [Celery official docs - Periodic Tasks](https://docs.celeryq.dev/en/main/userguide/periodic-tasks.html) - beat_schedule config, crontab/timedelta syntax
- [Python ssl module docs](https://docs.python.org/3/library/ssl.html) - getpeercert(), get_server_certificate()
- [pydnsbl GitHub](https://github.com/dmippolitov/pydnsbl) - API usage, provider customization, result structure
- [python-whois PyPI](https://pypi.org/project/python-whois/) - Version 0.9.6, expiration_date parsing
- [Telegram Bot API](https://core.telegram.org/bots/api) - sendMessage endpoint, parse_mode parameter
- [Recharts GitHub](https://github.com/recharts/recharts) - v3.8.0, component-based API, ResponsiveContainer

### Secondary (MEDIUM confidence)
- [Celery School - SQLAlchemy Session Handling](https://celery.school/sqlalchemy-session-celery-tasks) - sync session pattern in Celery workers
- [TestDriven.io - FastAPI and Celery](https://testdriven.io/blog/fastapi-and-celery/) - integration architecture
- [alexwlchan.net - SSL certificate expiry](https://alexwlchan.net/til/2024/expiry-date-of-https-certificate/) - stdlib ssl usage patterns
- [Tremor SparkChart docs](https://www.tremor.so/docs/visualizations/spark-chart) - sparkline component patterns (decided Recharts directly instead)

### Tertiary (LOW confidence)
- python-whois .com.br support: Not explicitly confirmed in docs, needs runtime validation
- pydnsbl sync/async boundary: README examples suggest sync API exists but needs testing in Celery context

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - all packages verified on PyPI/npm with current versions; Celery/Redis already in project
- Architecture: HIGH - Celery + sync workers is industry-standard pattern; code patterns verified against official docs
- Pitfalls: HIGH - async/sync mismatch is well-documented; alert dedup is a known domain problem
- WHOIS .com.br: MEDIUM - library has .br regex patterns but Registro.br specifics need runtime validation
- pydnsbl in sync context: MEDIUM - library API suggests sync usage but not explicitly documented for Celery

**Research date:** 2026-03-21
**Valid until:** 2026-04-21 (stable domain -- monitoring patterns and library APIs change slowly)
