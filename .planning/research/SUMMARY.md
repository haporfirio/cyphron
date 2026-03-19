# Research Summary: Cyphron

**Domain:** Internal Security Monitoring / AIOps Platform (MSSP tooling)
**Researched:** 2026-03-19
**Overall confidence:** MEDIUM (established patterns, versions unverified against live sources)

## Executive Summary

Cyphron is an internal security monitoring platform for 2 operators (Henrique - cybersecurity, Igor - AI/web dev) serving 1-5 Brazilian SME clients at R$500/month each. The platform monitors websites 24/7, detects anomalies in access logs, scans for CVEs, monitors SSL/domain expiration, checks IP blacklists, sends email alerts, and generates semi-automated PDF reports.

The recommended stack is a **Python + FastAPI backend with Celery workers** for monitoring tasks, **PostgreSQL + Redis** for data and task brokering, and **Next.js + shadcn/ui** for the operator dashboard. This is a well-established pattern for Python monitoring platforms (similar to how Sentry, Healthchecks.io, and NetBox are built). The architecture is a monolith with async workers -- no microservices, no Kubernetes, no event streaming. Simple, debuggable, and cheap to run.

The critical insight for this project is that **security monitoring is mostly about orchestrating existing tools, not building scanners from scratch**. The team already has OWASP ZAP, and free APIs (NVD, AbuseIPDB, DNSBL) cover the detection needs. The custom value is in orchestration, alert management, and professional reporting -- not in detection algorithms. Start with deterministic checks (SSL, domain, blacklist) and add probabilistic detection (log anomaly analysis) only after the pipeline is proven.

Estimated hosting cost is $5-20/month using Railway (backend) + Vercel (frontend) + free-tier services (Resend, Sentry, NVD API). This fits the bootstrapped budget constraint perfectly.

## Key Findings

**Stack:** FastAPI + Celery + Redis + PostgreSQL backend; Next.js + shadcn/ui + TanStack Query frontend; Railway + Vercel hosting. Total: ~$5-20/month.

**Architecture:** Monolith with async workers. Finding-centric data model (all monitors produce unified "findings"). Task-per-monitor pattern with shared alert pipeline.

**Critical pitfall:** Alert fatigue will kill the product before it delivers value. Start with deterministic, binary checks (SSL expired? yes/no) before adding probabilistic anomaly detection. Implement deduplication and severity levels from day one.

## Implications for Roadmap

Based on research, suggested phase structure:

1. **Foundation** - Auth, client CRUD, database schema, Docker setup, Celery infrastructure
   - Addresses: Authentication, client management, project structure
   - Avoids: Building on shaky foundation; credential storage must be encrypted from start

2. **Simple Monitors + Alerting** - SSL, domain expiry, uptime, IP blacklist, email alerts
   - Addresses: Four independent monitoring capabilities, alert pipeline
   - Avoids: Starting with the hardest monitor (log analysis); ships value fastest

3. **Deep Monitoring** - CVE scanning (via OWASP ZAP + NVD API), access log ingestion, rule-based anomaly detection
   - Addresses: High-complexity, high-value features
   - Avoids: Building custom CVE scanner; uses existing tools

4. **Reporting + Polish** - PDF report generation, security score, trend analysis, dashboard refinements
   - Addresses: The client-facing deliverable that justifies MRR
   - Avoids: Building reports before having data to report on

**Phase ordering rationale:**
- Foundation before monitors: cannot store findings without database or clients
- Simple monitors before complex: SSL/blacklist checks are stateless and ship value in days, not weeks
- Monitors before reports: reports consume findings data; empty reports are worthless
- CVE scanning in Phase 3: requires wrapping external tools (ZAP) which is more complex than direct checks
- Log analysis last among monitors: highest complexity (ingestion + parsing + detection), needs baseline data

**Research flags for phases:**
- Phase 3 (CVE + Log Analysis): Likely needs deeper research on OWASP ZAP API automation and access log format handling for Brazilian hosting providers
- Phase 4 (PDF Reports): WeasyPrint system dependencies need Docker validation early
- Phase 2 (Simple Monitors): Standard patterns, unlikely to need additional research

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack choices | HIGH | FastAPI + Celery + PostgreSQL + Next.js are well-established, battle-tested choices for this exact use case |
| Version numbers | MEDIUM | Based on training data (May 2025 cutoff); verify against PyPI/npm before installing |
| Features | HIGH | Security monitoring feature landscape is well-established and stable |
| Architecture | HIGH | Monolith + async workers is the proven pattern for Python monitoring tools at this scale |
| Pitfalls | HIGH | Alert fatigue, silent task failures, WeasyPrint deps are well-documented community pain points |
| Hosting costs | MEDIUM | Railway pricing may have changed; verify current plans |
| External API limits | MEDIUM | Free tier limits for NVD, AbuseIPDB, Shodan should be verified against current docs |

## Gaps to Address

- **OWASP ZAP automation specifics:** How to run ZAP in Docker alongside Celery workers, scan configuration for web apps, result parsing format
- **Brazilian domain WHOIS:** `.com.br` domains use Registro.br which has different WHOIS format -- needs testing
- **Cloudflare integration:** Clients use Cloudflare; need to determine which monitoring works through Cloudflare proxy vs. needing origin server access
- **LGPD compliance:** Access logs contain IP addresses (PII under LGPD); need legal basis and retention policy
- **Log source formats:** How do Brazilian hosting providers expose access logs? SFTP, API, Cloudflare log push?
- **Railway current pricing:** Verify hobby plan still supports PostgreSQL + Redis + multiple workers
