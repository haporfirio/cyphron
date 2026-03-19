# Feature Landscape

**Domain:** Internal Security Monitoring / AIOps Platform (MSSP tooling)
**Researched:** 2026-03-19
**Confidence:** MEDIUM (based on training data, domain expertise; no live web verification possible this session)

## Context

This is an internal tool for 2 operators (Henrique - cybersecurity, Igor - IA/web dev) monitoring 1-5 client websites/apps. The business model is recurring monthly revenue (MRR) at ~R$500/client. Clients are Brazilian SMEs. The tool must justify its cost through visible, professional reporting and continuous monitoring that clients cannot easily replicate themselves.

Competitive landscape references: Datadog, Uptime Robot, StatusCake, Sucuri SiteCheck, Qualys, Wazuh, Nagios, Zabbix, Grafana + Loki, and various MSSP platforms. This product is NOT competing with those directly -- it is an internal ops tool that wraps monitoring capabilities into a client-deliverable service.

---

## Table Stakes

Features users (the 2 operators) expect. Missing = product feels incomplete or operators revert to manual processes.

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| **Multi-client dashboard** | Operators need one view across all clients. Without this, they juggle browser tabs and spreadsheets. | Medium | Main landing page. Cards/tiles per client with health status at a glance. |
| **Uptime / HTTP health monitoring** | Most basic form of "is the site alive." Clients will ask about downtime before anything else. | Low | Ping endpoints every 1-5 min. Track response time and HTTP status codes. |
| **SSL certificate expiry monitoring** | Expired SSL = browser warning = client calls panicking. Must catch 30/14/7 days before expiry. | Low | Simple cert check via SSL handshake. Store expiry dates, alert on thresholds. |
| **Domain expiry monitoring** | Same panic scenario as SSL. Domain lapses = total outage. | Low | WHOIS lookup on schedule. Some TLDs have unreliable WHOIS; handle gracefully. |
| **Email alerts** | Operators need to know about problems without staring at the dashboard 24/7. | Low | Configurable per-client, per-severity. Email is sufficient for MVP (confirmed in PROJECT.md). |
| **Dashboard alerts / notifications center** | In-app alert history. Operators need to review what happened since last login. | Low | Notification bell with read/unread state. Filterable by client and severity. |
| **Operator authentication** | Protect access to client data. Even with 2 users, auth is non-negotiable for a security product. | Low | Simple email+password or magic link. No complex RBAC needed for 2 users. |
| **Client management (CRUD)** | Add/remove/edit monitored sites. Configure monitoring parameters per client. | Low | Basic forms: client name, domains, endpoints, notification preferences. |
| **Access log ingestion and storage** | Foundation for anomaly detection. Without logs, there is nothing to analyze. | Medium | Ingest nginx/Apache/Cloudflare logs. Parse, normalize, store. Define retention policy. |
| **Basic anomaly detection on access logs** | Core value proposition: detecting unusual traffic patterns (request spikes, unusual geolocations, malicious user-agents). | High | Rule-based first (threshold alerts), then layer ML. Start with: request rate spikes, known-bad UA patterns, geo-anomalies. |
| **CVE / vulnerability scanning** | Henrique's cybersecurity expertise formalized. Clients pay for this visibility. | High | Scan web technologies (CMS versions, JS libraries, server headers) against NVD/CVE databases. NOT full pentest -- surface-level detection. |
| **IP blacklist / reputation checking** | If client IP lands on a blacklist, their email deliverability and SEO tank. Early warning is critical. | Low | Check against DNSBL lists (Spamhaus, Barracuda, etc.). Simple DNS queries. |
| **Semi-automated PDF reports** | The deliverable clients actually see. This justifies the monthly fee. Dashboard generates data; operator composes the final report. | Medium | Template-based: executive summary, findings, metrics, recommendations. Operator edits before export. |

## Differentiators

Features that set the product apart from "just using Uptime Robot + manual checks." Not strictly expected, but create significant value.

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| **Unified security score per client** | Single number (0-100) summarizing client health. Makes reports digestible for non-technical clients. Builds trust. | Medium | Weighted composite: uptime %, SSL status, CVE count, blacklist status, anomaly count. Opinionated weighting. |
| **Trend analysis / historical comparison** | "Your security improved 15% this month." Justifies continued payment. Shows value over time. | Medium | Compare current period metrics vs previous. Store enough history for month-over-month. |
| **AI-powered log analysis summaries** | Instead of raw anomaly counts, generate natural language summaries: "12 requests from known Tor exit nodes targeting /wp-admin." Igor's AI expertise adds unique value here. | High | LLM-based summarization of anomaly clusters. Can use local models or API (OpenAI/Anthropic). Keep costs low. |
| **Technology fingerprinting** | Auto-detect what CMS, frameworks, and libraries a client site runs. Feeds into CVE scanning automatically. | Medium | Wappalyzer-style detection via HTTP headers, HTML content, JS files. Open-source libraries exist. |
| **Automated remediation suggestions** | For each CVE or issue found, provide actionable fix steps. Transforms report from "problems list" to "action plan." | Medium | Curated knowledge base mapping CVE IDs to fix steps. Manual curation initially, AI-assisted later. |
| **Client-facing report portal (v2)** | Let clients view their own reports via a simple read-only portal. Reduces email back-and-forth. | Medium | Read-only authenticated view. Not full SaaS -- just report delivery. Marked out-of-scope for MVP, but a natural v2 feature. |
| **Scheduled scanning windows** | Run heavy scans during off-peak hours to avoid impacting client sites. Shows professionalism. | Low | Cron-based scheduling per client. Celery makes this straightforward. |
| **Incident timeline** | When something goes wrong, show a timeline of events leading up to and following an incident. Invaluable for post-mortems. | Medium | Correlate alerts, log anomalies, and scan results on a time axis. |
| **Cloudflare integration** | Since clients use Cloudflare, pull WAF events, DDoS mitigation stats, and bot scores directly. Richer data, less log parsing. | Medium | Cloudflare API is well-documented. Pull analytics, firewall events, zone settings. |
| **Custom alert rules** | Let operators define custom thresholds: "Alert if >500 requests/min from single IP" or "Alert if response time >3s." | Medium | Rule engine with conditions and actions. Start simple (threshold-based), expand later. |

## Anti-Features

Features to explicitly NOT build. These are traps that add complexity without proportional value for 2 operators and 1-5 clients.

| Anti-Feature | Why Avoid | What to Do Instead |
|--------------|-----------|-------------------|
| **Full SaaS multi-tenancy** | Premature. 2 operators, 1-5 clients. Multi-tenant auth, billing, onboarding is months of work for zero validated demand. | Keep it internal. Revisit after 10+ clients and proven MRR. |
| **Real-time log streaming UI** | Looks cool, adds little value for a check-it-twice-daily workflow. Massive frontend complexity (WebSockets, virtual scrolling). | Batch processing with near-real-time alerts. Operators review summaries, not raw streams. |
| **Full penetration testing automation** | Henrique already has a manual pentest stack (Burp Suite, OWASP ZAP, etc.). Automating pentests is a separate product. | Surface-level CVE scanning + manual pentest as a separate service offering. |
| **WhatsApp/Telegram bot alerts** | Messaging API integrations are brittle, require phone number management, and WhatsApp Business API has costs. Email works. | Email alerts for MVP. Add messaging in v2 only if operators find email insufficient. |
| **Mobile app** | 2 users. A responsive web dashboard on a phone browser is sufficient. Native app is months of wasted effort. | Responsive dashboard design. Test on mobile browsers. |
| **Complex RBAC / permissions** | 2 users with identical access. Role-based access control is enterprise overhead. | Simple auth. Both operators are admins. Add roles only if the team grows. |
| **Client self-service onboarding** | Clients don't interact with the tool. Igor onboards them in person. | Operator-driven client setup through admin interface. |
| **Compliance framework mapping (SOC2, ISO 27001)** | SME clients in Brazil don't typically require formal compliance mapping. Premature for 1-5 clients. | Focus on LGPD awareness in reports if relevant. Add compliance mapping when enterprise clients demand it. |
| **SIEM-grade log correlation** | Full SIEM (Splunk, Elastic SIEM level) is a different product category. Overkill for website monitoring. | Focused anomaly detection on access logs. Not a general-purpose SIEM. |
| **Custom plugin/extension system** | 2 operators, no third-party developers. Plugin architecture is yak-shaving. | Hardcode integrations. Refactor to plugins only if genuinely needed. |

## Feature Dependencies

```
Operator Authentication
  |
  +-- Client Management (CRUD)
  |     |
  |     +-- Uptime / HTTP Health Monitoring
  |     |     |
  |     |     +-- Dashboard Alerts
  |     |     +-- Email Alerts
  |     |
  |     +-- SSL Certificate Monitoring
  |     |     |
  |     |     +-- Dashboard Alerts
  |     |     +-- Email Alerts
  |     |
  |     +-- Domain Expiry Monitoring
  |     |     |
  |     |     +-- Dashboard Alerts
  |     |
  |     +-- IP Blacklist Checking
  |     |     |
  |     |     +-- Dashboard Alerts
  |     |
  |     +-- Access Log Ingestion
  |     |     |
  |     |     +-- Anomaly Detection (rule-based)
  |     |     |     |
  |     |     |     +-- AI-Powered Summaries (differentiator)
  |     |     |
  |     |     +-- Incident Timeline (differentiator)
  |     |
  |     +-- Technology Fingerprinting (differentiator)
  |     |     |
  |     |     +-- CVE Scanning
  |     |           |
  |     |           +-- Remediation Suggestions (differentiator)
  |     |
  |     +-- Unified Security Score (differentiator, depends on ALL monitors)
  |
  +-- Multi-Client Dashboard (depends on all monitoring data)
  |
  +-- Semi-Automated PDF Reports (depends on all monitoring data)
  |     |
  |     +-- Trend Analysis (differentiator)
  |
  +-- Notification Center / Alert History
```

Key dependency insights:
- **Auth and Client CRUD are prerequisites for everything.** Build these first.
- **Simple monitors (uptime, SSL, domain, blacklist) are independent of each other.** Can be built in parallel.
- **Log ingestion is the foundation for anomaly detection and AI summaries.** This is the hardest table-stakes chain.
- **CVE scanning benefits from technology fingerprinting** but can work without it (manual tech stack input per client).
- **PDF reports depend on having monitoring data to report on.** Build monitors first, reports after.
- **Security score depends on ALL monitors existing.** Build last among table stakes.

## MVP Recommendation

### Phase 1: Foundation (build first)
1. **Operator authentication** -- gate everything behind login
2. **Client management CRUD** -- add sites to monitor
3. **Multi-client dashboard shell** -- the container for all data

### Phase 2: Simple Monitors (quick wins, immediate client value)
4. **Uptime / HTTP health monitoring** -- easiest to implement, most visible to clients
5. **SSL certificate monitoring** -- simple, high-impact
6. **Domain expiry monitoring** -- simple, high-impact
7. **IP blacklist checking** -- simple DNS lookups
8. **Email alerts + dashboard notifications** -- wire up alerting for all of the above

### Phase 3: Deep Monitoring (the hard, high-value work)
9. **Access log ingestion and storage** -- the data pipeline
10. **Basic anomaly detection** -- rule-based first (thresholds, known-bad patterns)
11. **Technology fingerprinting** -- auto-detect client tech stacks
12. **CVE scanning** -- match detected tech against vulnerability databases

### Phase 4: Reporting and Polish
13. **Semi-automated PDF reports** -- the client-facing deliverable
14. **Unified security score** -- the headline number for reports
15. **Trend analysis** -- month-over-month comparisons

### Defer to v2
- AI-powered log summaries (high complexity, optimize after core works)
- Incident timeline (nice-to-have, not required for first reports)
- Remediation suggestions (start with manual curation)
- Cloudflare integration (valuable but not blocking)
- Client-facing report portal (only after SaaS decision)
- Custom alert rules (hardcoded rules are fine for 1-5 clients)

## Complexity Budget Reality Check

For a 2-person team (one cybersecurity, one dev) building an MVP:

| Category | Estimated Effort | Risk |
|----------|-----------------|------|
| Auth + Client CRUD + Dashboard shell | 1-2 weeks | Low -- standard CRUD |
| Simple monitors (uptime, SSL, domain, blacklist) | 2-3 weeks | Low -- well-understood problems, libraries exist |
| Alerting (email + dashboard) | 1 week | Low -- Celery + email sending |
| Log ingestion + anomaly detection | 3-4 weeks | **HIGH** -- log parsing, storage, detection rules |
| CVE scanning | 2-3 weeks | Medium -- NVD API integration, matching logic |
| PDF report generation | 2 weeks | Medium -- template design, data aggregation |
| Security score + trends | 1 week | Low -- math on existing data |
| **Total MVP estimate** | **12-16 weeks** | Log pipeline is the critical path |

The log ingestion + anomaly detection chain is where most projects in this space get stuck. Start with structured log formats (Cloudflare JSON logs preferred over raw nginx), and keep detection rules simple initially.

## Sources

- Training data knowledge of security monitoring platforms (Datadog, Wazuh, Nagios, Zabbix, Sucuri, Qualys)
- Training data knowledge of MSSP operational patterns
- PROJECT.md constraints and requirements
- Domain knowledge of NVD/CVE databases, DNSBL services, SSL/WHOIS protocols

**Confidence note:** All findings are based on training data (cutoff early 2025). No live web verification was possible this session. Core feature categorization is HIGH confidence (this domain is well-established and stable). Complexity estimates are MEDIUM confidence (depend on specific library/API choices not yet researched).
