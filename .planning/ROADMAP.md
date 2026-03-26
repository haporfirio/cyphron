# Roadmap: Cyphron

## Overview

Cyphron delivers a complete internal security monitoring platform in four phases. We start with the operational foundation (auth, client management, dashboard shell), then layer in simple deterministic monitors (uptime, SSL, domain, blacklist), followed by deep monitoring capabilities (log analysis, CVE scanning, Cloudflare integration, AI summaries), and finally the client-facing output (reports and security score). Each phase delivers a coherent, verifiable capability that builds on the previous one.

## Phases

**Phase Numbering:**
- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

Decimal phases appear between their surrounding integers in numeric order.

- [ ] **Phase 1: Foundation** - Auth, client CRUD, and operator dashboard with alert center
- [ ] **Phase 2: Simple Monitors** - Uptime, SSL, domain, blacklist monitoring with alert pipeline
- [ ] **Phase 3: Deep Monitoring** - Log analysis, CVE scanning, Cloudflare integration, and AI summaries
- [ ] **Phase 4: Reports and Score** - PDF report generation and unified security score

## Phase Details

### Phase 1: Foundation
**Goal**: Operators can log in, manage clients, and see a functional multi-client dashboard ready to receive monitoring data
**Depends on**: Nothing (first phase)
**Requirements**: AUTH-01, AUTH-02, AUTH-03, CLNT-01, CLNT-02, CLNT-03, CLNT-04, DASH-01, DASH-02, DASH-03, DASH-04
**Success Criteria** (what must be TRUE):
  1. Operator can log in with email/password and session persists across browser refreshes
  2. Operator can add a new client with name, domains, and endpoints, and see it in the client list
  3. Operator can edit and remove existing clients
  4. Dashboard shows multi-client cards with placeholder health status areas (uptime, SSL, CVEs, blacklist)
  5. Dashboard has a notification center where alerts appear with read/unread state and can be filtered by client and severity
**Plans**: 5 plans

Plans:
- [ ] 01-01-PLAN.md — Project scaffolding: backend (FastAPI + DB models + migrations + test stubs), frontend (React + Vite + shadcn/ui + dark theme), dev infra (Docker Compose)
- [ ] 01-02-PLAN.md — Backend API: auth system (login, logout, session, password reset), client CRUD, alert management, dashboard data endpoint
- [ ] 01-03-PLAN.md — Frontend auth + app shell: TypeScript types, API client, login/reset pages, navbar, protected routes
- [ ] 01-04-PLAN.md — Frontend pages: dashboard (expandable client list), clients (CRUD form + delete confirmation), alerts (tabs, filters, detail page)
- [ ] 01-05-PLAN.md — Integration: seed sample data, start full stack, end-to-end visual verification checkpoint

### Phase 2: Simple Monitors
**Goal**: System actively monitors all registered client endpoints for uptime, SSL expiration, domain expiration, and IP blacklisting, and alerts operators when issues are detected
**Depends on**: Phase 1
**Requirements**: UPTM-01, UPTM-02, UPTM-03, CERT-01, CERT-02, DOMN-01, DOMN-02, BLST-01, BLST-02, ALRT-01
**Success Criteria** (what must be TRUE):
  1. System checks endpoint health every 1-5 minutes and operator can see response times and status codes in the dashboard
  2. System alerts the operator when an endpoint is down, response time exceeds threshold, SSL certificate is expiring (30/14/7 days), or domain is expiring (60/30/14 days)
  3. System checks client IPs against DNSBLs and alerts when an IP is blacklisted
  4. Operator receives internal dashboard notification (and optional Telegram) for HIGH/CRITICAL events from any monitor
  5. Dashboard health status cards now show live data from all four simple monitors
**Plans**: 5 plans

Plans:
- [x] 02-01-PLAN.md — Backend infrastructure: Celery app + Beat schedule, sync DB engine, MonitorResult/MonitorConfig/OperatorSettings models, Alembic migration, monitor service (dedup, escalation, auto-resolve, anti-flapping)
- [x] 02-02-PLAN.md — Monitor tasks: uptime HTTP check, SSL certificate expiry, domain WHOIS expiry (.com.br handling), DNSBL blacklist check with curated 15-provider list
- [x] 02-03-PLAN.md — API + Telegram: dashboard API with live data (replacing placeholders), Telegram notification service, monitor config and operator settings APIs, frontend TypeScript types
- [x] 02-04-PLAN.md — Frontend UI: MonitorGrid with UptimeSparkline, MonitorMetric blocks, MonitorConfigSection in client edit, TelegramSettings page, Navbar dropdown
- [x] 02-05-PLAN.md — Integration: seed monitor data, docker-compose Celery services, full test suite, visual verification checkpoint

### Phase 3: Deep Monitoring
**Goal**: System ingests access logs and detects attack patterns, scans for known CVEs via technology fingerprinting, pulls Cloudflare security data, and generates AI-powered anomaly summaries
**Depends on**: Phase 2
**Requirements**: LOGS-01, LOGS-02, LOGS-03, LOGS-04, LOGS-05, LOGS-06, LOGS-07, LOGS-08, LOGS-09, LOGS-10, VULN-01, VULN-02, VULN-03, TECH-01, TECH-02, AISM-01, AISM-02, CFIR-01, CFIR-02, CFIR-03
**Success Criteria** (what must be TRUE):
  1. System ingests nginx/Apache/Cloudflare access logs and detects rate spikes, suspicious geolocations, and malicious user-agents, generating alerts in the dashboard
  2. System detects attack patterns in logs (SQL injection, XSS, brute force, directory traversal, SSRF) and alerts the operator
  3. System auto-detects client site technologies (CMS, frameworks, JS libs) and scans them against NVD/CVE database, classifying findings by CVSS severity
  4. System pulls WAF events, DDoS stats, and bot scores from Cloudflare API and displays them on the client dashboard
  5. System generates natural-language AI summaries of detected anomalies, available for inclusion in reports
**Plans**: 9 plans

Plans:
- [x] 03-01-PLAN.md — Data foundation: 6 new models (AccessLog, LogDetection, Technology, CveFinding, CloudflareSnapshot, AiSummary), extend Client/MonitorConfig, Alembic migration, new Python deps (nvdlib, geoip2, cloudflare, anthropic)
- [x] 03-02-PLAN.md — Log parser + attack detector (TDD): nginx/Apache/Cloudflare parsers, regex-based attack detection (SQLi, XSS, traversal, SSRF, malicious UA, brute force, geo anomaly), GeoIP service
- [x] 03-03-PLAN.md — Log ingest API + analyzer task: POST /api/logs/ingest with API key auth, Celery task for attack detection pipeline, rate spike and brute force periodic checks, 90-day log purge, AI summary dispatch for HIGH/CRITICAL alerts
- [x] 03-04-PLAN.md — CVE scanning: active technology fingerprinting (headers, HTML, JS, path probes), NVD API lookup via nvdlib, weekly Beat schedule + manual trigger, alerts for HIGH/CRITICAL CVEs
- [x] 03-05-PLAN.md — Cloudflare + AI summaries: CF SDK wrapper (WAF/DDoS/bots/bandwidth), hourly data pull, Anthropic SDK wrapper (Haiku on-demand + Sonnet daily), daily summary at 06:00 UTC
- [x] 03-06-PLAN.md — Dashboard API + types: extend dashboard API with CVE/log/CF/AI data, new API endpoints for manual triggers and client config, frontend TypeScript types and API client
- [x] 03-07-PLAN.md — Client config + alerts UI: ApiKeySection, CountrySelect, CloudflareTokenSection, CveScanConfigSection in client edit, AlertTypeFilter, AiSummaryInline in alert detail
- [x] 03-09-PLAN.md — Dashboard UI components: 8 new components (CveMonitorBlock, LogAnalysisBlock, CloudflareSection, AiSummaryCard, etc.), wire into ExpandedClientView and ClientRow
- [x] 03-08-PLAN.md — Integration: seed Phase 3 data, docker-compose env config, full-stack visual verification checkpoint

### Phase 4: Reports and Score
**Goal**: Operators can generate professional PDF reports with a unified security score that justify monthly billing to clients
**Depends on**: Phase 3
**Requirements**: REPT-01, REPT-02, REPT-03, REPT-04, SCOR-01, SCOR-02
**Success Criteria** (what must be TRUE):
  1. System generates a report template pre-filled with aggregated monitoring data for a selected client
  2. Operator can edit and customize the report content before exporting
  3. Operator can export the final report as a professional PDF
  4. Report and dashboard display a unified security score (0-100) calculated from uptime, SSL, CVEs, blacklist, and anomaly data
**Plans**: 4 plans

Plans:
- [x] 04-01-PLAN.md — Data foundation: Report/SecurityScore models, Alembic migration, score calculation service, SVG chart service, 11-section PDF template system
- [x] 04-02-PLAN.md — Backend API layer: Report CRUD/preview/PDF endpoints, score API, dashboard score integration, Celery daily score calculator
- [ ] 04-03-PLAN.md — Gap closure: fix runtime import chain (lazy matplotlib/weasyprint), fix log_repo sparkline date bucketing
- [ ] 04-04-PLAN.md — Gap closure: add security_score to frontend dashboard (TypeScript type, SecurityScoreBadge, SecurityScoreCard)

## Progress

**Execution Order:**
Phases execute in numeric order: 1 -> 2 -> 3 -> 4

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Foundation | 5/5 | Complete |  |
| 2. Simple Monitors | 5/5 | Complete | - |
| 3. Deep Monitoring | 5/9 | In Progress|  |
| 4. Reports and Score | 2/4 | In Progress|  |
| 6. Infrastructure | 1/3 | In Progress|  |
