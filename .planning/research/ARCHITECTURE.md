# Architecture Patterns

**Domain:** Internal Security Monitoring / AIOps Platform
**Researched:** 2026-03-19
**Confidence:** MEDIUM (based on established patterns for security monitoring systems; web search unavailable for verification of latest trends)

## Recommended Architecture

### High-Level Overview

```
┌─────────────────────────────────────────────────────────┐
│                    OPERATOR BROWSER                      │
│              (Dashboard + Report Builder)                │
└───────────────────────┬─────────────────────────────────┘
                        │ HTTPS (REST API)
┌───────────────────────▼─────────────────────────────────┐
│                   API LAYER (FastAPI)                     │
│  ┌──────────┐ ┌──────────┐ ┌───────────┐ ┌───────────┐ │
│  │  Auth     │ │ Clients  │ │ Alerts    │ │ Reports   │ │
│  │  Router   │ │ Router   │ │ Router    │ │ Router    │ │
│  └──────────┘ └──────────┘ └───────────┘ └───────────┘ │
│  ┌──────────┐ ┌──────────┐ ┌───────────┐               │
│  │ Dashboard │ │ Monitors │ │ Findings  │               │
│  │ Router   │ │ Router   │ │ Router    │               │
│  └──────────┘ └──────────┘ └───────────┘               │
└───────────────────────┬─────────────────────────────────┘
                        │
          ┌─────────────┼─────────────┐
          ▼             ▼             ▼
┌──────────────┐ ┌────────────┐ ┌──────────────┐
│  PostgreSQL  │ │   Redis    │ │    Celery     │
│  (data store)│ │  (broker + │ │  (workers)    │
│              │ │   cache)   │ │               │
└──────────────┘ └────────────┘ └──────┬───────┘
                                       │
                        ┌──────────────┼──────────────┐
                        ▼              ▼              ▼
                 ┌────────────┐ ┌───────────┐ ┌────────────┐
                 │ Log Ingest │ │ CVE Scan  │ │ SSL/Domain │
                 │ + Anomaly  │ │ Worker    │ │ + Blacklist│
                 │ Detection  │ │           │ │ Worker     │
                 └────────────┘ └───────────┘ └────────────┘
                        │              │              │
                        ▼              ▼              ▼
                 ┌─────────────────────────────────────────┐
                 │           ALERT DISPATCHER              │
                 │   (email via SMTP + dashboard push)     │
                 └─────────────────────────────────────────┘
```

### Why This Shape

This is a **monolith with async workers** pattern -- the right fit for a 2-operator, 1-5 client internal tool. No microservices, no event bus, no Kubernetes. A single deployable API server plus Celery workers connected via Redis. This is the dominant pattern for Python-based monitoring tools at this scale (think: Sentry's early architecture, NetBox, Healthchecks.io).

Key architectural decision: **one API process, multiple specialized Celery workers, one database**. The workers are the heart of the system -- they do the actual monitoring. The API is mostly a thin layer for the dashboard and report generation.

## Component Boundaries

| Component | Responsibility | Communicates With | Build Phase |
|-----------|---------------|-------------------|-------------|
| **API Layer (FastAPI)** | HTTP endpoints, auth, request validation, serves dashboard data | PostgreSQL (read/write), Redis (cache), Celery (dispatch tasks) | Phase 1 |
| **Auth Module** | Operator login, session/token management | PostgreSQL (user table), API Layer | Phase 1 |
| **Client Manager** | CRUD for monitored clients/sites, configuration | PostgreSQL, triggers monitor reconfiguration | Phase 1 |
| **Celery Beat (Scheduler)** | Periodic task scheduling -- when each monitor runs | Redis (broker), Celery Workers | Phase 2 |
| **Log Ingestion Worker** | Pulls/receives access logs, parses, stores, runs anomaly detection | External log sources (client servers), PostgreSQL, Alert Dispatcher | Phase 2 |
| **CVE Scanner Worker** | Runs vulnerability scans against client sites, stores findings | External CVE databases (NVD API), client URLs, PostgreSQL, Alert Dispatcher | Phase 3 |
| **SSL/Domain Monitor Worker** | Checks certificate expiry, domain expiry, WHOIS data | External SSL endpoints, WHOIS APIs, PostgreSQL, Alert Dispatcher | Phase 2 |
| **Blacklist Checker Worker** | Queries DNS blacklists (DNSBLs) and IP reputation services | External DNSBL servers, PostgreSQL, Alert Dispatcher | Phase 2 |
| **Alert Dispatcher** | Evaluates findings against thresholds, sends email, creates dashboard notifications | SMTP server, PostgreSQL (alert log), Redis (deduplication) | Phase 2 |
| **Dashboard API** | Aggregates data for operator dashboard -- status overview, recent alerts, trends | PostgreSQL (reads), Redis (cached aggregations) | Phase 2 |
| **Report Generator** | Produces PDF reports from findings data, operator can customize before export | PostgreSQL (reads findings), template engine, PDF library | Phase 3 |
| **Frontend (SPA)** | Operator dashboard, client management UI, report builder UI | API Layer only (no direct DB access) | Phase 2 |

## Data Flow

### 1. Monitoring Data Flow (continuous, automated)

```
Celery Beat (cron schedule)
    │
    ├──► Log Ingestion Worker
    │       │── Fetch logs from client server (rsync/API/agent)
    │       │── Parse and normalize log entries
    │       │── Run anomaly detection (request spikes, geo anomalies, bad UAs)
    │       │── Store findings ──► PostgreSQL (findings table)
    │       └── If anomaly detected ──► Alert Dispatcher
    │
    ├──► SSL/Domain Monitor Worker
    │       │── TLS handshake to check cert expiry
    │       │── WHOIS lookup for domain expiry
    │       │── Store status ──► PostgreSQL
    │       └── If expiring soon ──► Alert Dispatcher
    │
    ├──► Blacklist Checker Worker
    │       │── Query DNSBLs (Spamhaus, Barracuda, etc.)
    │       │── Query IP reputation APIs
    │       │── Store results ──► PostgreSQL
    │       └── If blacklisted ──► Alert Dispatcher
    │
    └──► CVE Scanner Worker (less frequent -- daily/weekly)
            │── Run scan against client URLs (headers, known vuln signatures)
            │── Cross-reference with NVD/CVE database
            │── Store findings ──► PostgreSQL
            └── If critical CVE found ──► Alert Dispatcher
```

### 2. Alert Flow

```
Any Worker detects issue
    │
    ▼
Alert Dispatcher
    │── Check deduplication (Redis) -- don't spam same alert
    │── Evaluate severity threshold
    │── Store alert record ──► PostgreSQL (alerts table)
    │── Send email notification ──► SMTP (operator email)
    └── Push dashboard notification ──► Redis pub/sub or polling
```

### 3. Operator Interaction Flow

```
Operator opens dashboard
    │
    ▼
Frontend (SPA) ──► GET /api/dashboard/overview
    │                   └── Returns: client statuses, recent alerts, health scores
    │
    ├── View client detail ──► GET /api/clients/{id}/findings
    │                              └── Returns: all findings, filtered by type/date/severity
    │
    ├── Manage clients ──► POST/PUT/DELETE /api/clients/
    │                          └── CRUD operations, triggers monitor reconfiguration
    │
    └── Generate report ──► POST /api/reports/generate
                               │── Selects client + date range + finding types
                               │── Server compiles findings into report draft
                               │── Operator reviews/edits in UI
                               └── POST /api/reports/{id}/export-pdf
                                       └── Returns PDF file
```

### 4. Data Storage Model (simplified)

```
clients
  ├── id, name, domain, ip, config (JSON), created_at
  └── One client has many: findings, alerts, reports

findings
  ├── id, client_id, type (log_anomaly|cve|ssl|blacklist), severity
  ├── title, description, raw_data (JSON), detected_at
  └── Indexed by: client_id + type + detected_at

alerts
  ├── id, client_id, finding_id, severity, status (new|ack|resolved)
  ├── message, sent_email (bool), created_at, acknowledged_at
  └── Indexed by: client_id + status + created_at

reports
  ├── id, client_id, period_start, period_end, status (draft|final)
  ├── content (JSON -- structured report data), pdf_path
  └── created_at, finalized_at

monitor_runs
  ├── id, client_id, monitor_type, status (success|error), started_at, finished_at
  ├── error_message (nullable)
  └── Used for: operator visibility into monitor health ("is the system working?")

users (operators only)
  ├── id, email, password_hash, name, is_active
  └── 2 rows total in MVP
```

## Patterns to Follow

### Pattern 1: Task-Per-Monitor with Shared Alert Pipeline

**What:** Each monitoring type (logs, CVE, SSL, blacklist) is an independent Celery task. All share a common alert dispatcher.

**When:** Always -- this is the core pattern.

**Why:** Monitors fail independently. If the CVE scan API is down, SSL monitoring continues. The alert dispatcher handles deduplication and routing regardless of source.

```python
# Each monitor is a standalone Celery task
@celery_app.task(bind=True, max_retries=3)
def check_ssl_expiry(self, client_id: int):
    client = get_client(client_id)
    cert_info = fetch_ssl_cert(client.domain)

    finding = store_finding(
        client_id=client_id,
        type="ssl",
        severity=calculate_ssl_severity(cert_info),
        data=cert_info,
    )

    if finding.severity >= Severity.WARNING:
        dispatch_alert(finding)

# Celery Beat schedule -- each monitor on its own cadence
beat_schedule = {
    "ssl-check-all-clients": {
        "task": "monitors.check_ssl_expiry_all",
        "schedule": crontab(hour=6, minute=0),  # Daily at 6am
    },
    "blacklist-check-all-clients": {
        "task": "monitors.check_blacklist_all",
        "schedule": crontab(hour="*/4"),  # Every 4 hours
    },
    "log-analysis-all-clients": {
        "task": "monitors.analyze_logs_all",
        "schedule": crontab(minute="*/15"),  # Every 15 minutes
    },
    "cve-scan-all-clients": {
        "task": "monitors.scan_cves_all",
        "schedule": crontab(hour=2, day_of_week=1),  # Weekly Monday 2am
    },
}
```

### Pattern 2: Finding-Centric Data Model

**What:** All monitors produce "findings" -- a unified data type with a common schema. The dashboard, alerts, and reports all consume findings.

**When:** Always. This is what makes the system coherent.

**Why:** Without a unified finding model, you end up with 4 separate data silos (one per monitor type) and 4 separate UI views. A finding-centric model means one dashboard query, one alert pipeline, one report generator.

```python
class Finding(Base):
    __tablename__ = "findings"

    id = Column(Integer, primary_key=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False)
    monitor_type = Column(Enum("log_anomaly", "cve", "ssl_cert", "blacklist"), nullable=False)
    severity = Column(Enum("info", "low", "medium", "high", "critical"), nullable=False)
    title = Column(String, nullable=False)
    description = Column(Text)
    raw_data = Column(JSON)  # Monitor-specific data
    detected_at = Column(DateTime, default=utcnow)
    resolved_at = Column(DateTime, nullable=True)

    client = relationship("Client", back_populates="findings")
    alerts = relationship("Alert", back_populates="finding")
```

### Pattern 3: Configuration-Driven Monitors

**What:** Client monitoring config lives in the database, not in code. Each client has a JSON config blob specifying what to monitor and thresholds.

**When:** Always -- even with 1-5 clients.

**Why:** Operators need to add/remove clients and tweak thresholds without code changes. This is the difference between a tool and a script.

```python
# Client config example (stored as JSON in clients.config)
{
    "monitors": {
        "ssl": {"enabled": true, "warn_days_before_expiry": 30},
        "blacklist": {"enabled": true, "dnsbl_servers": ["zen.spamhaus.org", "b.barracudacentral.org"]},
        "log_analysis": {
            "enabled": true,
            "log_source": {"type": "url", "url": "https://client.com/access.log"},
            "anomaly_thresholds": {
                "request_spike_multiplier": 3.0,
                "suspicious_geo_countries": ["CN", "RU", "KP"]
            }
        },
        "cve_scan": {"enabled": true, "scan_depth": "headers_only"}
    },
    "alerting": {
        "email_recipients": ["henrique@example.com"],
        "min_severity": "medium"
    }
}
```

### Pattern 4: Idempotent Monitor Runs with Audit Trail

**What:** Every monitor execution is logged in a `monitor_runs` table. Monitors are idempotent -- running twice produces no duplicate findings.

**When:** Always.

**Why:** Operators need to see "is the system working?" at a glance. If a monitor fails silently, you lose trust. The audit trail also helps debug false positives/negatives.

## Anti-Patterns to Avoid

### Anti-Pattern 1: Microservices at This Scale

**What:** Splitting monitors, API, alerts into separate deployable services with message queues between them.

**Why bad:** For 2 operators and 1-5 clients, microservices add deployment complexity, network failure modes, and debugging difficulty for zero benefit. You don't need independent scaling of components. A single-process API + Celery workers gives you all the async processing benefits without the operational overhead.

**Instead:** Monolith with async workers. One codebase, one database, Celery for background processing. If you ever need to scale a specific monitor, Celery already supports dedicated worker queues per task type.

### Anti-Pattern 2: Real-Time Streaming Pipeline

**What:** Using Kafka, Apache Flink, or similar stream processing for log ingestion.

**Why bad:** Streaming infrastructure is designed for millions of events/second. With 1-5 clients, you're processing maybe 10,000 log lines per batch. Celery tasks polling/pulling logs on a schedule is perfectly adequate and 100x simpler to operate.

**Instead:** Periodic batch processing via Celery Beat. Pull logs every 15 minutes, process the batch, store findings.

### Anti-Pattern 3: Separate Database Per Monitor Type

**What:** Using different databases or schemas for different monitor types (e.g., Elasticsearch for logs, Postgres for CVEs, Redis for blacklist results).

**Why bad:** At this scale, PostgreSQL handles all data types fine. Multiple databases means multiple connection configs, multiple backup strategies, multiple failure modes, and complex joins for the dashboard.

**Instead:** Single PostgreSQL database. Use the JSON column type for monitor-specific data that varies by type. If log volume grows beyond PostgreSQL's comfort zone (unlikely at 1-5 clients), revisit then.

### Anti-Pattern 4: Building Your Own CVE Scanner From Scratch

**What:** Writing custom vulnerability scanning logic instead of wrapping existing tools.

**Why bad:** Vulnerability scanning is a deep, complex domain. Existing tools (OWASP ZAP API, Nuclei, or even just NVD API lookups against detected software versions) are maintained by security communities.

**Instead:** Wrap existing tools. The Celery worker should orchestrate existing scanners and normalize their output into findings. The team already uses OWASP ZAP -- expose its API and automate it.

### Anti-Pattern 5: Complex Role-Based Access Control

**What:** Building a full RBAC system with roles, permissions, resource-level access.

**Why bad:** There are 2 operators. Both need full access to everything. RBAC adds tables, middleware, UI complexity, and testing burden for zero value.

**Instead:** Simple auth -- login with email/password, JWT or session token. Both operators are admins. If you go multi-tenant later (v2), add RBAC then.

## Scalability Considerations

| Concern | At 1-5 clients (MVP) | At 20-50 clients (v2) | At 100+ clients (v3) |
|---------|----------------------|------------------------|----------------------|
| **Worker load** | Single Celery worker process handles all | Dedicated worker queues per monitor type | Horizontal worker scaling, priority queues |
| **Database** | Single PostgreSQL, no partitioning | Add indexes on findings by date, consider partitioning findings table | TimescaleDB or findings archival strategy |
| **Log storage** | Store raw logs in PostgreSQL JSON | Move raw logs to object storage (S3), keep only parsed findings in DB | Dedicated log storage (maybe Elasticsearch at this point) |
| **Alert volume** | Email per alert is fine | Digest emails (hourly summary), alert batching | Alert correlation, noise reduction ML |
| **Dashboard** | Direct DB queries, no caching | Redis-cached aggregations, materialized views | Pre-computed dashboards, WebSocket for real-time |
| **Reports** | Synchronous PDF generation | Async PDF generation (Celery task) | Templated bulk report generation |

**Critical note for MVP:** Do not pre-optimize for v2/v3 scale. Design clean interfaces between components (so you CAN refactor later), but implement the simplest thing that works for 1-5 clients.

## Suggested Build Order

The build order is driven by dependencies -- what must exist before other things can work.

```
Phase 1: Foundation (must exist for anything else to work)
├── Database schema + migrations (Alembic)
├── FastAPI project structure
├── Auth module (operator login)
├── Client CRUD (add/manage monitored sites)
└── Basic API tests

Phase 2: Core Monitoring Loop (the actual value)
├── Celery + Redis setup
├── Celery Beat scheduler
├── SSL/Domain monitor (simplest monitor -- good first target)
├── Blacklist checker (second simplest)
├── Log ingestion + anomaly detection (most complex monitor)
├── Alert dispatcher (email + dashboard notifications)
├── Dashboard API endpoints (overview, client detail, alerts)
└── Frontend MVP (dashboard views, client management)

Phase 3: Value Delivery (what makes clients pay)
├── CVE scanner integration (wrapping OWASP ZAP or Nuclei)
├── Report generator (findings → structured data → PDF)
├── Report builder UI (operator selects data, customizes, exports)
└── Monitor health visibility (operator sees "are monitors running?")

Phase 4: Polish (operational confidence)
├── Error handling + retry logic for all monitors
├── Alert deduplication refinement
├── Dashboard UX improvements
├── Deployment automation
└── Backup strategy
```

**Phase ordering rationale:**
- Phase 1 before 2: You cannot store findings without a database or clients to associate them with.
- SSL/Blacklist before Logs: SSL and blacklist monitors are stateless checks (hit an endpoint, get a result). Log analysis requires log ingestion infrastructure -- more moving parts. Ship value faster with simpler monitors first.
- Monitors before Reports: Reports consume findings. No findings = empty reports.
- CVE scanner in Phase 3: It requires wrapping external tools (ZAP/Nuclei) which adds complexity. The simpler monitors deliver value while CVE integration is built.

## Technology Fit Notes

| Component | Recommended | Why |
|-----------|-------------|-----|
| API Framework | FastAPI | Async support, auto-generated OpenAPI docs, Pydantic validation, Python ecosystem. Django is overkill ORM-wise; Flask lacks async and validation. |
| Task Queue | Celery + Redis | Already decided. Redis as broker is simpler than RabbitMQ for this scale. |
| Database | PostgreSQL | Relational data (clients, findings, alerts) with JSON support for flexible monitor-specific data. |
| Migrations | Alembic | Standard for SQLAlchemy. Auto-generates migration scripts. |
| ORM | SQLAlchemy 2.0 | Mature, well-documented, async support via asyncpg. |
| PDF Generation | WeasyPrint or ReportLab | WeasyPrint: HTML/CSS to PDF (easier to design). ReportLab: programmatic (more control). Recommend WeasyPrint for faster development. |
| Email | Python `smtplib` + `email` stdlib | No need for a library. Use a transactional email service (SendGrid free tier / AWS SES) in production. |
| SSL Checking | `ssl` + `cryptography` stdlib | Built into Python. No external dependency needed. |
| DNSBL Checking | `dnspython` | Standard Python DNS library. Query blacklists via DNS lookups. |
| Log Parsing | Custom + `re` or `apache-log-parser` | Access logs follow standard formats (Apache/Nginx combined log). Simple regex or lightweight parser. |
| Anomaly Detection | Statistical (z-score, IQR) initially | Do NOT start with ML. Simple statistical anomaly detection on request counts, geo distribution, UA distribution. ML is a v2 concern. |

## Sources

- Architecture patterns based on established patterns from Sentry (open-source error monitoring), Healthchecks.io (open-source cron monitoring), NetBox (open-source infrastructure management) -- all Python monoliths with async workers
- Celery + FastAPI integration is a well-documented pattern in the Python ecosystem
- Finding-centric data models are standard in security tools (similar to how Nuclei, OWASP ZAP, and commercial SIEMs structure their output)
- Note: Web search was unavailable during research; recommendations are based on training data for established architectural patterns. Confidence is MEDIUM -- these are well-known patterns but specific library versions should be verified during implementation.
