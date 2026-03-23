# Phase 3: Deep Monitoring - Research

**Researched:** 2026-03-23
**Domain:** Log analysis, CVE scanning, technology fingerprinting, Cloudflare integration, AI summarization
**Confidence:** HIGH

## Summary

Phase 3 adds five major subsystems to the existing Cyphron monitoring platform: (1) log ingestion via API push with attack pattern detection, (2) technology fingerprinting of client sites, (3) CVE scanning via NVD API, (4) Cloudflare security data integration, and (5) AI-powered anomaly summaries via Claude API. All subsystems plug into the existing alert pipeline (monitor_service.py) and Celery Beat scheduler from Phase 2.

The existing codebase provides strong foundations: the monitor pattern (Celery task -> iterate clients -> store_result -> create_or_escalate_alert), the alert pipeline (dedup, escalation, auto-resolve, anti-flapping, Telegram), and the dashboard API. Phase 3 extends these patterns with new monitor_types, new alert_types, and new dashboard indicators.

**Primary recommendation:** Build each subsystem as independent Celery tasks following the Phase 2 monitor pattern. Use regex-based attack detection (not ML), nvdlib for CVE lookups, geoip2+GeoLite2 for geolocation, the official Cloudflare Python SDK for CF data, and the Anthropic Python SDK for AI summaries. Log parsing should be hand-rolled with regex (the domain is well-defined: nginx combined, Apache combined, CF JSON).

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** API push endpoint -- each client configures rsyslog/filebeat pointing to HTTP POST endpoint. Logs arrive automatically.
- **D-02:** Authentication by unique API key per client, generated at registration. Simple to configure, easy to revoke.
- **D-03:** Accepted formats: nginx access log (combined/custom), Apache access log (combined/common), Cloudflare JSON native.
- **D-04:** 90-day retention for raw logs. After 90 days, data is purged (generated summaries/alerts remain).
- **D-05:** Storage in PostgreSQL -- manageable volume with 1-5 clients. Monthly partitioning if needed.
- **D-06:** IPs stored normally without anonymization -- legal basis is legitimate interest (internal security tool, not public SaaS).
- **D-07:** 3 severity levels for log detections: INFO (mild rate spikes, suspicious geo), HIGH (individual attack patterns), CRITICAL (active brute force, multiple simultaneous patterns).
- **D-08:** Rate spikes via automatic baseline -- system learns normal volume in first 7 days per client. Alert when volume exceeds 3x historical average in 5-minute window.
- **D-09:** Suspicious geolocation via expected country list per client -- operator configures allowed countries in client edit. Access from outside the list generates alert.
- **D-10:** Same alert pipeline as Phase 2 -- new alert_types (sqli, xss, brute_force, traversal, ssrf, rate_spike, geo_anomaly, malicious_ua). Uses same dedup, escalation, auto-resolve, anti-flapping and Telegram.
- **D-11:** Active fingerprinting -- analyzes HTTP headers, HTML meta tags, JS libs, AND makes active requests to known paths (/wp-admin, /robots.txt, etc).
- **D-12:** CVE source: NVD API direct (NIST). Free, official, updated. Rate limit manageable with 1-5 clients.
- **D-13:** Scan frequency: 1x per week. Operator can force manual scan.
- **D-14:** Dashboard: collapsed card shows count by severity (e.g., "2 critical, 5 high"). Expanded card lists each CVE with CVSS score, affected technology and NVD link.
- **D-15:** Cloudflare data: WAF events, DDoS mitigation stats, bot scores, bandwidth/cache stats -- all 4 modules.
- **D-16:** Cloudflare section hidden for clients without CF configured -- no empty placeholder.
- **D-17:** API token per client -- operator registers read-only Cloudflare token in client edit page.
- **D-18:** Claude API (Haiku/Sonnet) via Anthropic SDK. Budget-friendly, good summary quality.
- **D-19:** Two modes: (1) on-demand per anomaly -- generates summary when attack/rate spike/critical CVE detected, appears in alert detail; (2) scheduled daily summary -- consolidates last 24h events per client, appears as dashboard card.
- **D-20:** Summaries available for inclusion in reports (Phase 4).

### Claude's Discretion
- Log parser implementation (nginx/Apache/Cloudflare)
- Regex patterns for SQLi, XSS, traversal, SSRF detection
- Brute force thresholds (failures per IP in time window)
- Known malicious user-agent list
- Known paths for active fingerprinting
- Prompt engineering for AI summaries (on-demand and daily)
- PostgreSQL table structure for logs (partitioning, indexes)
- Retry logic and error handling for NVD API and Cloudflare API
- Cloudflare data pull frequency
- GeoIP database/service for IP-to-country resolution

### Deferred Ideas (OUT OF SCOPE)
None -- discussion stayed within phase scope.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| LOGS-01 | Ingest and store access logs (nginx/Apache/Cloudflare JSON) | Log parser module + access_logs table + API push endpoint with API key auth |
| LOGS-02 | Detect abnormal request rate spikes | Baseline calculation (7-day rolling average) + 5-min window volume comparison |
| LOGS-03 | Detect suspicious geolocations | geoip2 + GeoLite2 Country DB + per-client allowed_countries config |
| LOGS-04 | Detect known malicious user-agents | Curated UA regex list (scanners, bots, exploit tools) |
| LOGS-05 | Generate dashboard alerts for detected anomalies | Plugs into existing create_or_escalate_alert with new alert_types |
| LOGS-06 | Detect SQL injection patterns | Regex patterns matching OWASP CRS SQLi signatures |
| LOGS-07 | Detect XSS patterns | Regex patterns matching script injection in URL params/body |
| LOGS-08 | Detect brute force (auth failure threshold per IP) | Sliding window counter: 10 failures per IP in 5-minute window |
| LOGS-09 | Detect directory traversal and fuzzing | Regex patterns for ../, /etc/passwd, common fuzzing paths |
| LOGS-10 | Detect SSRF patterns (internal/metadata endpoints) | Regex for 169.254.169.254, localhost, internal IPs in request params |
| VULN-01 | Scan client technologies against NVD/CVE database | nvdlib keywordSearch by detected technology name + version |
| VULN-02 | Classify vulnerabilities by CVSS severity | NVD API returns CVSS v3.1 scores; map to LOW/MEDIUM/HIGH/CRITICAL |
| VULN-03 | Alert for high/critical CVEs | create_or_escalate_alert with alert_type=cve_high/cve_critical |
| TECH-01 | Auto-detect CMS, frameworks, JS libs | httpx requests + header analysis + HTML parsing + known path probing |
| TECH-02 | Fingerprinting results feed CVE scan | Detected technologies stored in DB, consumed by CVE scan task |
| AISM-01 | Generate natural-language AI summaries of anomalies | Anthropic SDK with Claude Haiku for on-demand, daily consolidation |
| AISM-02 | Summaries available for reports | AI summaries stored in DB with client_id + date + type |
| CFIR-01 | Pull WAF events from Cloudflare API | Cloudflare SDK GraphQL analytics endpoint for firewall events |
| CFIR-02 | Pull DDoS stats and bot scores | Cloudflare SDK analytics for httpRequestsAdaptiveGroups + bot scores |
| CFIR-03 | Display Cloudflare data on client dashboard | New dashboard section conditionally rendered when CF token exists |
</phase_requirements>

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| nvdlib | 0.8.3 | NVD/CVE API wrapper | Only maintained Python wrapper for NVD API v2. Handles pagination, rate limiting, CPE matching |
| geoip2 | 5.2.0 | IP-to-country resolution | Official MaxMind Python SDK. Fast local DB lookup, no API calls per request |
| cloudflare | 4.3.1 | Cloudflare API integration | Official Cloudflare Python SDK. Type-safe, async support, covers all API endpoints |
| anthropic | >=0.86.0 | Claude API for AI summaries | Official Anthropic Python SDK. Sync client for Celery workers |
| httpx | >=0.28.1 | HTTP client for fingerprinting | Already in project. Used for active probing of client sites |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| maxminddb | 3.1.1 | GeoLite2 database reader | Transitive dependency of geoip2. Included for clarity |

### GeoLite2 Database (Not a pip package)

The GeoLite2 Country database (.mmdb file) must be downloaded from MaxMind. Requires a free MaxMind account and license key. The DB file (~5MB) is bundled in the backend directory, NOT committed to git. Download URL: `https://download.maxmind.com/app/geoip_download?edition_id=GeoLite2-Country&license_key=YOUR_KEY&suffix=tar.gz`

Update frequency: MaxMind updates GeoLite2 biweekly. For 1-5 clients, manual quarterly updates are sufficient.

**Installation:**
```bash
pip install nvdlib geoip2 cloudflare anthropic
```

## Architecture Patterns

### Recommended Project Structure (new files)
```
backend/app/
  monitors/
    log_analyzer.py        # Celery task: process_logs() -- parse + detect attacks
    cve_scanner.py         # Celery task: scan_all_cves() -- fingerprint + NVD lookup
    cloudflare_monitor.py  # Celery task: pull_cloudflare_data() -- WAF/DDoS/bots
    ai_summary.py          # Celery task: generate_daily_summaries()
  services/
    log_parser.py          # Parse nginx/Apache/CF log formats into structured dicts
    attack_detector.py     # Regex-based attack pattern detection (SQLi, XSS, etc.)
    fingerprint_service.py # Active tech fingerprinting (headers, HTML, known paths)
    cve_service.py         # NVD API wrapper using nvdlib
    cloudflare_service.py  # Cloudflare SDK wrapper
    ai_summary_service.py  # Claude API wrapper for summaries
    geoip_service.py       # GeoIP2 lookup wrapper (singleton reader)
  models/
    access_log.py          # AccessLog model (raw log storage)
    log_detection.py       # LogDetection model (attack/anomaly detections)
    technology.py          # Technology model (fingerprinted techs per client)
    cve_finding.py         # CveFinding model (CVE scan results)
    cloudflare_snapshot.py # CloudflareSnapshot model (CF data snapshots)
    ai_summary.py          # AiSummary model (generated summaries)
  api/
    log_ingest.py          # POST /api/logs/ingest -- API key auth, log push endpoint
```

### Pattern 1: Log Ingestion via API Push (D-01, D-02)
**What:** Dedicated endpoint authenticated by per-client API key (not session auth). Accepts bulk log lines, parses and stores them, then triggers async analysis.
**When to use:** For the log ingest endpoint only -- all other endpoints use session auth.
```python
# backend/app/api/log_ingest.py
from fastapi import APIRouter, Header, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db

router = APIRouter(prefix="/api/logs", tags=["logs"])

async def verify_api_key(
    x_api_key: str = Header(...),
    session: AsyncSession = Depends(get_db),
) -> int:
    """Verify API key and return client_id. Raises 401 if invalid."""
    # Query client by api_key field
    # Return client_id
    ...

@router.post("/ingest")
async def ingest_logs(
    payload: LogIngestPayload,
    client_id: int = Depends(verify_api_key),
    session: AsyncSession = Depends(get_db),
):
    """Accept bulk log lines. Store raw, trigger async processing."""
    # 1. Store raw log entries in access_logs table
    # 2. Dispatch Celery task for async analysis
    ...
```

### Pattern 2: Celery Monitor Task (existing pattern, extended)
**What:** Each subsystem follows the Phase 2 pattern: Celery task iterates clients, applies guards, performs work, stores results, creates alerts.
**When to use:** For all periodic tasks (log analysis, CVE scan, CF pull, AI summary).
```python
# Example: CVE scanner following existing monitor pattern
@celery_app.task(name="app.monitors.cve_scanner.scan_all_cves")
def scan_all_cves():
    with get_sync_db() as db:
        clients = get_all_clients_with_relations(db)
        for client in clients:
            if not should_check_client(db, client.id, "cve"):
                continue
            _scan_client_cves(db, client)
```

### Pattern 3: Attack Detection Pipeline
**What:** Log entries flow through a chain of detectors. Each detector is a pure function that takes a parsed log entry and returns a list of detections (or empty).
**When to use:** For all log-based attack detection (LOGS-06 through LOGS-10).
```python
# backend/app/services/attack_detector.py
DETECTORS = [
    detect_sqli,
    detect_xss,
    detect_brute_force,
    detect_traversal,
    detect_ssrf,
    detect_malicious_ua,
]

def analyze_log_entry(entry: dict, client_config: dict) -> list[Detection]:
    """Run all detectors on a parsed log entry."""
    detections = []
    for detector in DETECTORS:
        result = detector(entry, client_config)
        if result:
            detections.append(result)
    return detections
```

### Pattern 4: Service Layer Wrappers for External APIs
**What:** Thin wrapper services that isolate external API calls (NVD, Cloudflare, Anthropic) behind a clean interface. Makes testing trivial via mock.
**When to use:** For all external API integrations.

### Anti-Patterns to Avoid
- **Async in Celery workers:** Celery workers use sync psycopg driver. Do NOT use asyncpg or async Cloudflare client in Celery tasks. Use sync httpx and sync anthropic client.
- **Processing logs inline during ingest:** The POST /ingest endpoint should store raw logs and dispatch a Celery task. Never block the HTTP response with attack detection.
- **Global GeoIP reader:** Create one geoip2.database.Reader per worker process, not per request. Close it on worker shutdown.
- **Hardcoding detection thresholds:** All thresholds (rate spike multiplier, brute force window, etc.) should be constants at module level, easily adjustable.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| NVD/CVE API interaction | Custom HTTP client for NVD | nvdlib | Handles pagination (2000 result limit), rate limiting, CPE matching, API v2 compatibility |
| IP geolocation | HTTP calls to third-party geo API | geoip2 + GeoLite2 local DB | Local DB lookup is instant (~0.1ms). No API rate limits, no cost per lookup, works offline |
| Cloudflare API | Custom GraphQL/REST client | cloudflare SDK | Official SDK with types, auth handling, error handling, pagination |
| Claude API | Raw HTTP calls to Anthropic | anthropic SDK | Token counting, streaming, retry logic, model versioning, proper error types |
| Log format regex | Custom regex from scratch | Adapt OWASP ModSecurity CRS patterns | Battle-tested patterns for SQLi/XSS/traversal, maintained by security community |

**Key insight:** The attack detection regex is the one area where custom code is necessary (no good Python library does this as a standalone detector), but the patterns themselves should be derived from OWASP CRS -- not invented from scratch. The CRS project has years of tuning for false positive rates.

## Common Pitfalls

### Pitfall 1: NVD API Rate Limiting
**What goes wrong:** NVD API without API key allows only 5 requests per 30 seconds. With 1-5 clients and many detected technologies, you hit the limit immediately.
**Why it happens:** Each technology lookup is a separate API call. 10 technologies * 5 clients = 50 calls.
**How to avoid:** (1) Get a free NVD API key (50 req/30s). (2) Batch queries using keywordSearch where possible. (3) nvdlib has built-in delay parameter (default 6s without key, 0.6s with key). (4) CVE scan runs weekly (D-13), so rate limits are tolerable.
**Warning signs:** 403 responses from NVD API.

### Pitfall 2: Log Volume Overwhelming PostgreSQL
**What goes wrong:** A busy client site can generate 100K+ log lines per day. Without proper indexes and retention, queries become slow.
**Why it happens:** Access logs are write-heavy. Full-text queries on log fields without indexes kill performance.
**How to avoid:** (1) Index on (client_id, timestamp) for time-range queries. (2) Index on (client_id, source_ip) for brute force detection. (3) Implement D-04 retention: Celery Beat task purges logs older than 90 days. (4) Consider monthly partitioning if volume justifies it (likely unnecessary for 1-5 clients).
**Warning signs:** Dashboard API latency increasing, log ingest endpoint responding >500ms.

### Pitfall 3: False Positive Alert Fatigue
**What goes wrong:** Overly aggressive attack detection generates hundreds of INFO/HIGH alerts daily, making the dashboard useless.
**Why it happens:** Simple regex matching on URLs catches legitimate traffic (e.g., "SELECT" in a product name triggers SQLi detector).
**How to avoid:** (1) Use D-07 severity levels: most detections are INFO, only confirmed multi-pattern or high-confidence detections are HIGH. (2) Aggregate similar detections -- don't create one alert per log line. Batch 100 SQLi attempts from same IP into one alert with count. (3) Tune regex patterns to minimize false positives (require multiple SQL keywords, not just one).
**Warning signs:** More than 20 alerts per client per day in normal operation.

### Pitfall 4: GeoLite2 Database Missing
**What goes wrong:** geoip2 raises FileNotFoundError or maxminddb errors when the .mmdb file doesn't exist.
**Why it happens:** GeoLite2 is not a pip package -- it's a separate database download requiring a MaxMind account.
**How to avoid:** (1) Document the download step clearly. (2) geoip_service.py should gracefully handle missing DB (log warning, skip geo checks). (3) Add GEOIP_DB_PATH to settings.py with a sensible default.
**Warning signs:** Import errors or FileNotFoundError on first deployment.

### Pitfall 5: Cloudflare API Token Scope
**What goes wrong:** Cloudflare API returns 403 because the token lacks required permissions.
**Why it happens:** Different Cloudflare endpoints require different token scopes. WAF events need "Zone.Firewall Services:Read", analytics need "Zone.Analytics:Read".
**How to avoid:** Document required token permissions clearly: Zone:Read, Zone.Analytics:Read, Zone.Firewall Services:Read. Validate token on save with a test API call.
**Warning signs:** 403/401 from Cloudflare API on first pull.

### Pitfall 6: Anthropic API Costs
**What goes wrong:** Using Sonnet for every summary generates unexpected costs.
**Why it happens:** On-demand summaries fire for every detected anomaly. With many detections per day, costs add up.
**How to avoid:** (1) Use claude-3-5-haiku for on-demand summaries (cheapest: $0.25/1M input tokens). (2) Use claude-3-5-sonnet only for daily consolidated summaries. (3) Set max_tokens limit (500 for on-demand, 1500 for daily). (4) Add ANTHROPIC_API_KEY to settings.py with budget guard.
**Warning signs:** Anthropic bill exceeding expected budget.

### Pitfall 7: Sync vs Async in Celery Workers
**What goes wrong:** Using async httpx or async cloudflare client in Celery tasks causes "no running event loop" errors.
**Why it happens:** Celery workers run synchronously. Phase 2 established sync psycopg driver for this reason.
**How to avoid:** Use sync httpx.get() (not async httpx.AsyncClient), sync anthropic.Anthropic() (not AsyncAnthropic), and sync cloudflare.Cloudflare() in all Celery tasks. The Cloudflare SDK v4 supports sync by default.
**Warning signs:** RuntimeError about event loops in Celery worker logs.

## Code Examples

### Log Parser (nginx combined format)
```python
# backend/app/services/log_parser.py
import re
from datetime import datetime

NGINX_COMBINED = re.compile(
    r'(?P<remote_addr>\S+) - (?P<remote_user>\S+) '
    r'\[(?P<time_local>[^\]]+)\] '
    r'"(?P<method>\S+) (?P<path>\S+) (?P<protocol>\S+)" '
    r'(?P<status>\d{3}) (?P<body_bytes_sent>\d+) '
    r'"(?P<referer>[^"]*)" '
    r'"(?P<user_agent>[^"]*)"'
)

def parse_nginx_line(line: str) -> dict | None:
    match = NGINX_COMBINED.match(line)
    if not match:
        return None
    d = match.groupdict()
    d["status"] = int(d["status"])
    d["body_bytes_sent"] = int(d["body_bytes_sent"])
    return d
```

### SQLi Detection Patterns (derived from OWASP CRS)
```python
# backend/app/services/attack_detector.py
import re

SQLI_PATTERNS = [
    re.compile(r"(?:union\s+(?:all\s+)?select)", re.I),
    re.compile(r"(?:select\s+.+\s+from\s+.+\s+where)", re.I),
    re.compile(r"(?:insert\s+into\s+.+\s+values)", re.I),
    re.compile(r"(?:delete\s+from\s+.+\s+where)", re.I),
    re.compile(r"(?:drop\s+(?:table|database))", re.I),
    re.compile(r"(?:;\s*(?:select|insert|update|delete|drop|alter|create))", re.I),
    re.compile(r"(?:'\s*(?:or|and)\s+[\d'\"=])", re.I),
    re.compile(r"(?:--\s*$|/\*.*?\*/)", re.I),
    re.compile(r"(?:benchmark\s*\(|sleep\s*\(|waitfor\s+delay)", re.I),
]

def detect_sqli(entry: dict, config: dict) -> dict | None:
    """Check URL path + query for SQL injection patterns."""
    target = entry.get("path", "") + " " + entry.get("query_string", "")
    for pattern in SQLI_PATTERNS:
        if pattern.search(target):
            return {
                "type": "sqli",
                "severity": "high",
                "source_ip": entry["remote_addr"],
                "path": entry["path"],
                "matched_pattern": pattern.pattern,
            }
    return None
```

### GeoIP Lookup (singleton reader)
```python
# backend/app/services/geoip_service.py
import geoip2.database
import logging
from app.config import settings

logger = logging.getLogger(__name__)
_reader = None

def get_reader():
    global _reader
    if _reader is None:
        try:
            _reader = geoip2.database.Reader(settings.GEOIP_DB_PATH)
        except FileNotFoundError:
            logger.warning("GeoLite2 database not found at %s. Geo checks disabled.", settings.GEOIP_DB_PATH)
    return _reader

def lookup_country(ip: str) -> str | None:
    """Return ISO country code for IP, or None if unavailable."""
    reader = get_reader()
    if reader is None:
        return None
    try:
        response = reader.country(ip)
        return response.country.iso_code
    except Exception:
        return None
```

### NVD CVE Lookup
```python
# backend/app/services/cve_service.py
import nvdlib
import logging
from app.config import settings

logger = logging.getLogger(__name__)

def search_cves_for_technology(name: str, version: str | None = None) -> list[dict]:
    """Search NVD for CVEs matching a technology name and optional version."""
    try:
        results = nvdlib.searchCVE(
            keywordSearch=f"{name} {version}" if version else name,
            key=settings.NVD_API_KEY or None,
            delay=0.6 if settings.NVD_API_KEY else 6.0,
        )
        cves = []
        for cve in results:
            cvss_score = None
            cvss_severity = None
            if hasattr(cve, "v31score"):
                cvss_score = cve.v31score
                cvss_severity = cve.v31severity
            cves.append({
                "cve_id": cve.id,
                "description": cve.descriptions[0].value if cve.descriptions else "",
                "cvss_score": cvss_score,
                "cvss_severity": cvss_severity,
                "published": str(cve.published),
                "url": f"https://nvd.nist.gov/vuln/detail/{cve.id}",
            })
        return cves
    except Exception as e:
        logger.error(f"NVD API error searching for {name}: {e}")
        return []
```

### Cloudflare WAF Events
```python
# backend/app/services/cloudflare_service.py
from cloudflare import Cloudflare
import logging

logger = logging.getLogger(__name__)

def get_waf_events(api_token: str, zone_id: str, since_hours: int = 24) -> list[dict]:
    """Fetch recent WAF events from Cloudflare GraphQL Analytics API."""
    cf = Cloudflare(api_token=api_token)
    try:
        # Use GraphQL analytics for firewall events
        query = """
        query {
          viewer {
            zones(filter: {zoneTag: "%s"}) {
              firewallEventsAdaptiveGroups(
                limit: 100,
                filter: { datetime_gt: "%s" },
                orderBy: [datetime_DESC]
              ) {
                count
                dimensions {
                  action
                  clientIP
                  clientCountryName
                  userAgent
                  ruleId
                  source
                }
              }
            }
          }
        }
        """
        # Execute via cf.graphql.query() or httpx POST to CF GraphQL endpoint
        ...
    except Exception as e:
        logger.error(f"Cloudflare API error for zone {zone_id}: {e}")
        return []
```

### AI Summary Generation
```python
# backend/app/services/ai_summary_service.py
import anthropic
from app.config import settings

client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)

def generate_anomaly_summary(anomaly_data: dict) -> str:
    """Generate natural-language summary for a single anomaly (on-demand)."""
    response = client.messages.create(
        model="claude-3-5-haiku-20241022",
        max_tokens=500,
        messages=[{
            "role": "user",
            "content": f"""Voce e um analista de seguranca. Resuma esta anomalia detectada em linguagem clara e profissional para um relatorio de seguranca. Responda em portugues brasileiro.

Dados da anomalia:
{anomaly_data}

Inclua: o que foi detectado, nivel de risco, e acao recomendada."""
        }],
    )
    return response.content[0].text

def generate_daily_summary(events: list[dict], client_name: str) -> str:
    """Generate consolidated daily summary of all events for a client."""
    response = client.messages.create(
        model="claude-3-5-sonnet-20241022",
        max_tokens=1500,
        messages=[{
            "role": "user",
            "content": f"""Voce e um analista de seguranca. Gere um resumo executivo das ultimas 24 horas de monitoramento do cliente {client_name}. Responda em portugues brasileiro.

Eventos detectados:
{events}

Inclua: visao geral, eventos mais criticos, tendencias observadas, e recomendacoes."""
        }],
    )
    return response.content[0].text
```

## Database Schema Design

### access_logs table
```sql
CREATE TABLE access_logs (
    id BIGSERIAL PRIMARY KEY,
    client_id INTEGER NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    timestamp TIMESTAMP NOT NULL,
    source_ip VARCHAR(45) NOT NULL,  -- IPv4 or IPv6
    method VARCHAR(10),
    path TEXT,
    query_string TEXT,
    status_code INTEGER,
    body_bytes INTEGER,
    user_agent TEXT,
    referer TEXT,
    country_code VARCHAR(2),
    log_format VARCHAR(20) NOT NULL,  -- 'nginx', 'apache', 'cloudflare'
    raw_line TEXT,
    created_at TIMESTAMP DEFAULT NOW()
);
CREATE INDEX ix_access_logs_client_ts ON access_logs(client_id, timestamp);
CREATE INDEX ix_access_logs_client_ip ON access_logs(client_id, source_ip);
CREATE INDEX ix_access_logs_ts ON access_logs(timestamp);  -- for retention purge
```

### log_detections table
```sql
CREATE TABLE log_detections (
    id BIGSERIAL PRIMARY KEY,
    client_id INTEGER NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    detection_type VARCHAR(50) NOT NULL,  -- sqli, xss, brute_force, traversal, ssrf, rate_spike, geo_anomaly, malicious_ua
    severity VARCHAR(20) NOT NULL,  -- info, high, critical
    source_ip VARCHAR(45),
    path TEXT,
    details JSONB,
    log_id BIGINT REFERENCES access_logs(id) ON DELETE SET NULL,
    alert_id INTEGER REFERENCES alerts(id) ON DELETE SET NULL,
    detected_at TIMESTAMP DEFAULT NOW()
);
CREATE INDEX ix_log_detections_client_type ON log_detections(client_id, detection_type);
```

### technologies table
```sql
CREATE TABLE technologies (
    id SERIAL PRIMARY KEY,
    client_id INTEGER NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,  -- e.g., "WordPress", "jQuery", "nginx"
    version VARCHAR(100),
    category VARCHAR(100),  -- cms, framework, js_lib, server, analytics
    confidence FLOAT,  -- 0.0 to 1.0
    detected_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(client_id, name)
);
```

### cve_findings table
```sql
CREATE TABLE cve_findings (
    id SERIAL PRIMARY KEY,
    client_id INTEGER NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    technology_id INTEGER REFERENCES technologies(id) ON DELETE CASCADE,
    cve_id VARCHAR(50) NOT NULL,  -- e.g., CVE-2024-12345
    description TEXT,
    cvss_score FLOAT,
    cvss_severity VARCHAR(20),  -- LOW, MEDIUM, HIGH, CRITICAL
    nvd_url TEXT,
    status VARCHAR(20) DEFAULT 'open',  -- open, acknowledged, false_positive
    found_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(client_id, cve_id)
);
```

### cloudflare_snapshots table
```sql
CREATE TABLE cloudflare_snapshots (
    id SERIAL PRIMARY KEY,
    client_id INTEGER NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    snapshot_type VARCHAR(50) NOT NULL,  -- waf_events, ddos_stats, bot_scores, bandwidth
    data JSONB NOT NULL,
    period_start TIMESTAMP,
    period_end TIMESTAMP,
    fetched_at TIMESTAMP DEFAULT NOW()
);
CREATE INDEX ix_cf_snapshots_client_type ON cloudflare_snapshots(client_id, snapshot_type);
```

### ai_summaries table
```sql
CREATE TABLE ai_summaries (
    id SERIAL PRIMARY KEY,
    client_id INTEGER NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    summary_type VARCHAR(20) NOT NULL,  -- 'on_demand', 'daily'
    content TEXT NOT NULL,
    source_data JSONB,  -- the input data that was summarized
    alert_id INTEGER REFERENCES alerts(id) ON DELETE SET NULL,
    generated_at TIMESTAMP DEFAULT NOW()
);
CREATE INDEX ix_ai_summaries_client_type ON ai_summaries(client_id, summary_type);
```

### MonitorConfig extensions
```sql
-- Add columns to existing monitor_configs table
ALTER TABLE monitor_configs ADD COLUMN allowed_countries TEXT[];  -- D-09: expected country codes
ALTER TABLE monitor_configs ADD COLUMN cloudflare_api_token TEXT;  -- D-17
ALTER TABLE monitor_configs ADD COLUMN cloudflare_zone_id VARCHAR(50);  -- D-17
ALTER TABLE monitor_configs ADD COLUMN cve_scan_enabled BOOLEAN DEFAULT TRUE;
ALTER TABLE monitor_configs ADD COLUMN log_ingest_enabled BOOLEAN DEFAULT TRUE;
```

### Client API key
```sql
-- Add to clients table or separate table
ALTER TABLE clients ADD COLUMN api_key VARCHAR(64) UNIQUE;  -- D-02: generated on creation
```

## Celery Beat Schedule Additions

```python
# Add to celery_app.py beat_schedule
"process-logs-every-5-minutes": {
    "task": "app.monitors.log_analyzer.process_pending_logs",
    "schedule": timedelta(minutes=5),
},
"pull-cloudflare-every-hour": {
    "task": "app.monitors.cloudflare_monitor.pull_all_cloudflare_data",
    "schedule": timedelta(hours=1),
},
"generate-daily-summaries": {
    "task": "app.monitors.ai_summary.generate_daily_summaries",
    "schedule": crontab(hour=6, minute=0),  # 6 AM UTC daily
},
"scan-cves-weekly": {
    "task": "app.monitors.cve_scanner.scan_all_cves",
    "schedule": crontab(hour=4, minute=0, day_of_week=1),  # Monday 4 AM UTC
},
"purge-old-logs-daily": {
    "task": "app.monitors.log_analyzer.purge_old_logs",
    "schedule": crontab(hour=2, minute=0),  # 2 AM UTC daily
},
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| NVD API v1 (XML feeds) | NVD API v2 (REST/JSON) | 2023 | v1 deprecated. nvdlib 0.7+ uses v2 exclusively |
| python-cloudflare (old wrapper) | cloudflare (official SDK v4) | 2024 | Old package archived. New SDK has types, async, full API coverage |
| Wappalyzer open-source | Wappalyzer proprietary (2023) | 2023 | Open-source discontinued. python-Wappalyzer uses stale fingerprints. Better to hand-roll fingerprinting with httpx + custom signatures |
| Claude 3 Haiku | Claude 3.5 Haiku / Claude 4.5 Haiku | 2024-2025 | Better quality at same price point. Use claude-3-5-haiku-20241022 or later |

**Deprecated/outdated:**
- python-Wappalyzer (0.3.1): Last updated 2022, uses stale Wappalyzer fingerprint DB. DO NOT USE. Build custom fingerprinting with httpx.
- python-cloudflare: Archived by Cloudflare. Use `cloudflare` (v4) instead.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python | All backend | Yes | 3.14.3 | -- |
| PostgreSQL (Supabase) | Data storage | Yes (via Supabase) | -- | -- |
| Redis | Celery broker | Needs verification | -- | -- |
| MaxMind GeoLite2 DB | LOGS-03 geo detection | No (requires download) | -- | Skip geo checks, log warning |
| NVD API key | VULN-01 CVE scanning | No (requires registration) | -- | Works without key, slower (5 req/30s) |
| Anthropic API key | AISM-01/02 AI summaries | No (requires account) | -- | Skip AI summaries, log warning |
| Cloudflare API token | CFIR-01/02/03 | Per-client (operator configures) | -- | Section hidden per D-16 |

**Missing dependencies with no fallback:**
- None that block core functionality. Each external service degrades gracefully.

**Missing dependencies with fallback:**
- GeoLite2 DB: geo checks disabled, other log analysis continues
- NVD API key: scanning works but slower
- Anthropic API key: AI summaries skipped, all other monitoring works

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 8.3.5 + pytest-asyncio 0.26.0 |
| Config file | backend/tests/conftest.py (existing) |
| Quick run command | `cd backend && python -m pytest tests/ -x -q` |
| Full suite command | `cd backend && python -m pytest tests/ -v --timeout=30` |

### Phase Requirements to Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| LOGS-01 | Log ingest API accepts nginx/Apache/CF formats | unit + integration | `pytest tests/test_log_ingest.py -x` | Wave 0 |
| LOGS-02 | Rate spike detection fires on 3x baseline | unit | `pytest tests/test_attack_detector.py::test_rate_spike -x` | Wave 0 |
| LOGS-03 | Geo anomaly detected for non-allowed country | unit | `pytest tests/test_attack_detector.py::test_geo_anomaly -x` | Wave 0 |
| LOGS-04 | Malicious UA detected | unit | `pytest tests/test_attack_detector.py::test_malicious_ua -x` | Wave 0 |
| LOGS-05 | Alert created for detected anomaly | unit | `pytest tests/test_log_analyzer.py::test_alert_creation -x` | Wave 0 |
| LOGS-06 | SQLi pattern detected in URL | unit | `pytest tests/test_attack_detector.py::test_sqli -x` | Wave 0 |
| LOGS-07 | XSS pattern detected | unit | `pytest tests/test_attack_detector.py::test_xss -x` | Wave 0 |
| LOGS-08 | Brute force detected (threshold exceeded) | unit | `pytest tests/test_attack_detector.py::test_brute_force -x` | Wave 0 |
| LOGS-09 | Directory traversal detected | unit | `pytest tests/test_attack_detector.py::test_traversal -x` | Wave 0 |
| LOGS-10 | SSRF pattern detected | unit | `pytest tests/test_attack_detector.py::test_ssrf -x` | Wave 0 |
| VULN-01 | CVE scan returns results for known tech | unit (mock NVD) | `pytest tests/test_cve_scanner.py -x` | Wave 0 |
| VULN-02 | CVEs classified by CVSS severity | unit | `pytest tests/test_cve_scanner.py::test_severity_classification -x` | Wave 0 |
| VULN-03 | Alert created for HIGH/CRITICAL CVE | unit | `pytest tests/test_cve_scanner.py::test_cve_alert -x` | Wave 0 |
| TECH-01 | Technology fingerprinting detects CMS/framework | unit (mock httpx) | `pytest tests/test_fingerprint.py -x` | Wave 0 |
| TECH-02 | Fingerprinting results used by CVE scan | integration | `pytest tests/test_cve_scanner.py::test_fingerprint_to_cve -x` | Wave 0 |
| AISM-01 | AI summary generated for anomaly | unit (mock Anthropic) | `pytest tests/test_ai_summary.py -x` | Wave 0 |
| AISM-02 | Summary stored and retrievable | unit | `pytest tests/test_ai_summary.py::test_summary_storage -x` | Wave 0 |
| CFIR-01 | WAF events pulled from Cloudflare | unit (mock CF SDK) | `pytest tests/test_cloudflare_monitor.py::test_waf_events -x` | Wave 0 |
| CFIR-02 | DDoS stats and bot scores pulled | unit (mock CF SDK) | `pytest tests/test_cloudflare_monitor.py::test_ddos_bots -x` | Wave 0 |
| CFIR-03 | CF data appears on dashboard | integration | `pytest tests/test_dashboard.py::test_cloudflare_section -x` | Wave 0 |

### Sampling Rate
- **Per task commit:** `cd backend && python -m pytest tests/ -x -q`
- **Per wave merge:** `cd backend && python -m pytest tests/ -v --timeout=30`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `tests/test_log_ingest.py` -- covers LOGS-01 (API push + parsing)
- [ ] `tests/test_attack_detector.py` -- covers LOGS-02 through LOGS-10 (all detection types)
- [ ] `tests/test_log_analyzer.py` -- covers LOGS-05 (alert integration)
- [ ] `tests/test_fingerprint.py` -- covers TECH-01, TECH-02
- [ ] `tests/test_cve_scanner.py` -- covers VULN-01, VULN-02, VULN-03
- [ ] `tests/test_cloudflare_monitor.py` -- covers CFIR-01, CFIR-02
- [ ] `tests/test_ai_summary.py` -- covers AISM-01, AISM-02

## Open Questions

1. **Claude Model Selection for AI Summaries**
   - What we know: D-18 says "Haiku/Sonnet". Claude 3.5 Haiku is cheapest. Claude 4.5 Haiku is newer and better.
   - What's unclear: Which exact model ID to use. claude-3-5-haiku-20241022 is stable and cheap. claude-haiku-4-5-20251001 may be available.
   - Recommendation: Start with claude-3-5-haiku-20241022 for on-demand and claude-3-5-sonnet-20241022 for daily. Easy to upgrade later.

2. **Cloudflare GraphQL vs REST for Security Events**
   - What we know: WAF events are available via GraphQL Analytics API. The new Cloudflare SDK v4 wraps REST endpoints.
   - What's unclear: Whether the v4 SDK has GraphQL support built-in or requires raw HTTP POST to the GraphQL endpoint.
   - Recommendation: Use httpx POST to `https://api.cloudflare.com/client/v4/graphql` with the CF token as auth header. The SDK handles REST endpoints well but GraphQL may need a direct call.

3. **Brute Force Detection Approach**
   - What we know: D-08 mentions threshold of auth failures per IP in time window. But access logs may not contain auth failure indicators.
   - What's unclear: How to identify auth failures from access logs. Status 401/403 on login paths is the best proxy.
   - Recommendation: Detect brute force by counting 401/403 responses to login-like paths (/login, /wp-login.php, /admin, /auth) per IP in a 5-minute sliding window. Threshold: 10 failures.

## Sources

### Primary (HIGH confidence)
- [NVD API v2 documentation](https://nvd.nist.gov/developers/vulnerabilities) -- rate limits, pagination, API key benefits
- [nvdlib 0.8.3 PyPI](https://pypi.org/project/nvdlib/) -- Python wrapper for NVD API v2
- [geoip2 5.2.0 docs](https://geoip2.readthedocs.io/) -- MaxMind GeoIP2 Python API
- [Cloudflare Python SDK](https://github.com/cloudflare/cloudflare-python) -- Official v4 SDK
- [Cloudflare GraphQL Analytics](https://developers.cloudflare.com/analytics/graphql-api/) -- WAF events querying
- [Anthropic Python SDK](https://pypi.org/project/anthropic/) -- v0.86.0, Claude API

### Secondary (MEDIUM confidence)
- [OWASP CRS](https://owasp.org/www-project-modsecurity-core-rule-set/) -- attack detection patterns (SQLi, XSS, traversal)
- [Cloudflare Security Events docs](https://developers.cloudflare.com/waf/analytics/security-events/) -- WAF event fields and capabilities
- [Cloudflare Bot Score docs](https://developers.cloudflare.com/bots/concepts/bot-score/) -- bot score interpretation

### Tertiary (LOW confidence)
- python-Wappalyzer status (last update 2022, stale fingerprints) -- verified via PyPI but recommend hand-rolling

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH -- all libraries verified via pip index, official repos confirmed
- Architecture: HIGH -- follows established Phase 2 patterns with clear extensions
- Pitfalls: HIGH -- drawn from NVD API docs, MaxMind docs, and project-specific Celery patterns
- Attack detection patterns: MEDIUM -- regex approach is standard but specific patterns need tuning in production

**Research date:** 2026-03-23
**Valid until:** 2026-04-23 (30 days -- stable domain, mature libraries)
