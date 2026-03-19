# Domain Pitfalls

**Domain:** Internal security monitoring / AIOps platform (log anomaly detection, CVE scanning, SSL monitoring, IP blacklist, email alerts, semi-auto PDF reports)
**Researched:** 2026-03-19
**Note:** Web search tools were unavailable during this research. Findings are based on deep domain knowledge of security monitoring platforms, Python/Celery architectures, and small-team operational patterns. Confidence is MEDIUM overall -- well-established patterns but not verified against latest sources.

---

## Critical Pitfalls

Mistakes that cause rewrites, lost clients, or fundamental product failure.

### Pitfall 1: Alert Fatigue Kills the Product Before It Delivers Value

**What goes wrong:** The anomaly detection system generates too many false positives. With only 2 operators (Henrique + Igor) monitoring 1-5 clients, even 10 spurious alerts per day makes the tool a burden rather than a help. Operators start ignoring alerts, defeating the entire purpose.

**Why it happens:** Teams build detection first and tuning second. They ship with aggressive thresholds ("flag everything suspicious") thinking they will refine later. But "later" never comes because they are busy onboarding clients and building features.

**Consequences:**
- Operators ignore alerts, miss real incidents
- Client reports become noisy and unprofessional
- Trust in the system erodes -- operators revert to manual checks
- MRR justification collapses ("we pay for this and nothing useful comes out")

**Warning signs:**
- More than 5 unacknowledged alerts per client per day in the first week
- Operators mark alerts as "resolved" without investigating
- Anomaly detection has no configurable thresholds per client

**Prevention:**
- Start with HIGH confidence detections only (SSL expiry, known CVE matches, blacklisted IPs). These are binary, not probabilistic.
- Add log anomaly detection LAST, after the deterministic monitors prove value
- Build per-client threshold configuration from day one
- Implement alert severity levels (critical / warning / info) and only email on critical
- Track alert-to-action ratio: if operators dismiss >50% of alerts, thresholds are wrong

**Phase mapping:** Phase 1 should ship deterministic monitors (SSL, CVE, blacklist). Log anomaly detection belongs in Phase 2 or 3, after baseline data is collected.

---

### Pitfall 2: Storing Client Credentials and Secrets Insecurely

**What goes wrong:** The platform needs access to client infrastructure -- server logs, SSH endpoints, API keys for DNS providers, Cloudflare tokens. Teams store these in plaintext in the database or in config files, creating a single point of compromise. A security monitoring tool with poor security is catastrophically ironic and a business-ending liability.

**Why it happens:** Small teams prioritize features over ops security. "It is an internal tool, only we use it" becomes the justification for skipping encryption.

**Consequences:**
- If the monitoring server is compromised, ALL client infrastructure is exposed
- Legal liability -- you are a security company that leaked client credentials
- Reputation destruction in a trust-based business

**Warning signs:**
- Client API keys or SSH credentials stored in plaintext in the database
- .env files with production secrets committed to git
- No encryption at rest for sensitive fields
- Single database user with full access to everything

**Prevention:**
- Use environment variables for platform secrets, never commit them
- Encrypt client credentials at rest (use `cryptography.fernet` or similar for field-level encryption in the DB)
- Separate the credential store from the application database if possible
- Implement principle of least privilege: Celery workers should only access the credentials they need for their specific task
- Add `.env` and credential files to `.gitignore` from the very first commit

**Phase mapping:** Phase 1 (foundation). This is not negotiable -- build it right from the start. Retrofitting encryption is painful and error-prone.

---

### Pitfall 3: Celery Task Failures Silently Drop Monitoring Jobs

**What goes wrong:** A Celery task (e.g., "scan client X for CVEs") fails due to a timeout, network error, or unhandled exception. The task disappears silently. Nobody notices that client X has not been scanned for 3 days. The monthly report shows a gap, or worse, shows stale data as if it were current.

**Why it happens:** Celery's default behavior on unhandled exceptions is to mark the task as failed and move on. Without explicit retry logic, dead-letter queues, and monitoring of task health, failures are invisible.

**Consequences:**
- Stale security data presented as current -- gives clients false sense of security
- Gaps in monitoring that are only discovered when generating reports
- Impossible to justify MRR if monitoring has unexplained holes

**Warning signs:**
- No task success/failure logging beyond Celery's default
- No "last successful scan" timestamp visible in the dashboard
- No alerting when a scheduled task has not run in its expected interval
- Tasks using `acks_late=False` (default) -- task acknowledged before completion

**Prevention:**
- Set `acks_late=True` and `task_reject_on_worker_lost=True` for all monitoring tasks
- Implement exponential backoff retries: `autoretry_for=(Exception,), retry_backoff=True, max_retries=3`
- Store `last_successful_run` timestamp per monitor per client in the database
- Build a "health watchdog" -- a separate periodic task that checks if any monitor is overdue
- Surface "last scanned" timestamps prominently in the dashboard
- Use a dead-letter queue for tasks that exhaust retries, and alert operators

**Phase mapping:** Phase 1 (core infrastructure). Every Celery task from day one should have retry logic and health tracking. Adding it later means rewriting every task.

---

### Pitfall 4: Trying to Build Your Own CVE Scanner

**What goes wrong:** Teams attempt to build CVE scanning from scratch -- parsing NVD feeds, matching software versions, correlating vulnerabilities. This is an enormous, ongoing maintenance burden. The NVD database has over 200,000 entries, version matching is notoriously tricky (semantic versioning, vendor-specific versioning, backported patches), and false positives/negatives erode trust.

**Why it happens:** Excitement about building "AI-powered" scanning, underestimating the complexity of version matching, or not knowing that proven open-source tools exist.

**Consequences:**
- Months spent building something that existing tools do better
- Inaccurate CVE matching that either misses real vulnerabilities or flags non-issues
- Ongoing maintenance burden as NVD format and data evolve

**Warning signs:**
- Writing custom NVD JSON parsers
- Building version comparison logic from scratch
- Spending more than 1 week on CVE scanning implementation

**Prevention:**
- Wrap existing tools, do not reinvent them. Use tools like `osv-scanner`, `trivy`, or integrate with the NVD API for specific, scoped checks
- For web application CVE scanning specifically, leverage OWASP ZAP (already in the team's pentest toolkit) programmatically via its API
- Focus your custom code on orchestration, result formatting, and client-specific context -- not on the scanning engine itself
- Keep CVE scanning scope narrow for MVP: check known CMS versions (WordPress, etc.), server software versions, and SSL/TLS configurations

**Phase mapping:** Phase 2. Get SSL and blacklist monitoring working first (simpler, binary results). CVE scanning is Phase 2 with existing tool integration, not custom building.

---

### Pitfall 5: Log Collection Architecture That Does Not Scale or Respect Client Boundaries

**What goes wrong:** Teams design log ingestion without thinking about data isolation between clients. Client A's logs leak into Client B's anomaly model. Or they use a single flat log store that becomes impossible to query as data grows. Or they collect raw logs without considering LGPD (Brazil's data protection law) implications.

**Why it happens:** "We only have 1-5 clients, we will fix it later" mentality. But data architecture decisions made in Phase 1 are extremely costly to change.

**Consequences:**
- Cross-client data contamination (anomaly model trained on wrong baseline)
- LGPD compliance issues -- storing PII from logs (IP addresses, user agents) without proper handling
- Database bloat -- raw access logs for 5 active websites can easily reach tens of GB per month
- Inability to cleanly remove a client's data when they churn

**Warning signs:**
- Single database table for all clients' logs without tenant isolation
- No log retention policy defined
- Storing full request/response bodies instead of metadata
- No consideration of what constitutes PII in access logs

**Prevention:**
- Partition log storage by client from day one (separate tables, schemas, or at minimum a mandatory client_id foreign key with database-level constraints)
- Define a log retention policy before writing any collection code (e.g., raw logs for 30 days, aggregated metrics for 12 months)
- Store log metadata, not full content (timestamp, IP, path, status code, user-agent, geo -- not request bodies)
- Implement a "delete client" workflow that provably removes all their data
- Consult LGPD requirements for IP address storage and ensure you have a legal basis

**Phase mapping:** Phase 1 (data model design). The schema and retention policy must be designed before any log collection code is written.

---

## Moderate Pitfalls

### Pitfall 6: Report Generation Becomes the Main Time Sink

**What goes wrong:** The "semi-automatic" PDF report generation ends up requiring 2-4 hours of manual work per client per month. With 5 clients, that is 10-20 hours/month just on reports. The tool was supposed to save time, not create a new bottleneck.

**Why it happens:** Teams build data dashboards but not report templates. The operator has to manually screenshot charts, write narratives, format PDFs. The "semi" part becomes 80% manual.

**Prevention:**
- Design report templates early with pre-filled sections (executive summary auto-generated from alert data, charts auto-rendered)
- Build "one-click export to PDF" that produces 80% of the final report
- Use a templating engine (WeasyPrint, or ReportLab for Python) with pre-designed layouts
- Let the operator edit/annotate the auto-generated report, not build it from scratch

**Phase mapping:** Phase 2-3. Get monitoring working first, but design the data model with reporting in mind from Phase 1.

---

### Pitfall 7: External API Rate Limits and Costs Surprise You

**What goes wrong:** The platform depends on external APIs (NVD, AbuseIPDB, Shodan, VirusTotal, etc.) that have rate limits on free tiers. Scanning 5 clients every hour quickly exhausts free quotas. Or you hit a paid API without realizing the per-query cost.

**Why it happens:** Development uses 1 client with occasional manual tests. Production runs 5 clients on automated schedules. The 50x increase in API calls is not anticipated.

**Prevention:**
- Map ALL external API dependencies and their free-tier limits before writing integration code
- Implement request caching (e.g., CVE data does not change hourly -- cache for 24h)
- Use progressive scan intervals (daily for CVEs, hourly for SSL, every 5 min for blacklist checks that are cheap)
- Set up API usage tracking and budget alerts
- Prefer self-hosted or local tools (e.g., local NVD mirror, local OWASP ZAP) over API-dependent ones

**Phase mapping:** Phase 1 (architecture decision). Choose tools and APIs with full awareness of cost and rate limits.

---

### Pitfall 8: No Baseline Period Before Anomaly Detection Goes Live

**What goes wrong:** Anomaly detection is turned on for a new client immediately. Without a baseline of "normal" behavior, everything looks anomalous. The first week generates hundreds of alerts for perfectly normal traffic patterns.

**Why it happens:** Eagerness to show value to a new client. "Look, we're already detecting things!"

**Prevention:**
- Require a mandatory 7-14 day baseline collection period for each new client before anomaly detection activates
- During baseline, collect data silently (no alerts)
- Build the baseline concept into the client onboarding workflow in the UI
- Show a "learning mode" status in the dashboard so operators know which clients are still calibrating
- Allow operators to manually mark known events (e.g., "this traffic spike was a marketing campaign") to train the baseline

**Phase mapping:** Phase 2-3 (when anomaly detection is built). But the data collection pipeline in Phase 1 should already be accumulating baseline data.

---

### Pitfall 9: Monitoring the Monitor -- Who Watches the Watchman?

**What goes wrong:** The monitoring platform itself goes down (server crash, Celery broker dies, database full) and nobody notices. Clients think they are being monitored, but the system has been offline for hours or days.

**Why it happens:** All engineering effort goes into monitoring clients, not monitoring the platform itself. "We will notice if it is down" -- you will not, especially at 3 AM.

**Prevention:**
- Use a simple external uptime checker (UptimeRobot free tier, or a cron job on a separate machine) to ping the platform
- Celery beat should send a daily "I am alive" email to operators -- absence of this email means the system is down
- Dashboard should show "system health" prominently: broker connected, last task executed, disk usage, database size
- Set up basic server monitoring: disk space alerts (logs fill disks fast), memory alerts (Celery workers can leak), CPU alerts

**Phase mapping:** Phase 1 (deployment). Set up external health checks before onboarding the first client.

---

### Pitfall 10: Scope Creep from "AI" Ambitions

**What goes wrong:** The team gets pulled toward building sophisticated ML models for threat detection, natural language report generation, predictive analytics, etc. These are fascinating engineering challenges that consume months and deliver marginal value over simple heuristics for 1-5 clients.

**Why it happens:** The project name is "AIOps" and there is a partner with AI/ML expertise. The temptation to build "real AI" instead of effective heuristics is strong.

**Prevention:**
- Define "AI" for MVP as: rule-based anomaly detection with statistical thresholds (z-scores, moving averages). This is sufficient for 1-5 clients.
- Reserve ML/deep learning for v2 when you have months of labeled data from real clients
- Set a strict rule: if a simple threshold or rule achieves 80% of the detection quality, do not build an ML model
- Track time spent on "AI features" vs. "monitoring features" -- if AI exceeds 20% in Phase 1-2, scope is creeping

**Phase mapping:** All phases. This is an ongoing discipline, not a one-time decision.

---

## Minor Pitfalls

### Pitfall 11: PDF Report Styling Fragility

**What goes wrong:** PDF generation libraries render differently across environments. Reports look perfect on the developer's machine but have broken layouts, missing fonts, or misaligned charts in production.

**Prevention:**
- Choose one PDF library early and test in the production environment (not just local dev)
- Use system-agnostic fonts or bundle fonts with the application
- Generate a sample report as part of the CI/deployment process to catch rendering issues

**Phase mapping:** Phase 2-3 (report building).

---

### Pitfall 12: Hardcoded Scan Intervals and Thresholds

**What goes wrong:** Scan frequency (every 5 min, every hour) and alert thresholds (>100 requests = anomaly) are hardcoded. Different clients have wildly different traffic patterns. What is normal for a busy e-commerce site is an anomaly for a small portfolio website.

**Prevention:**
- Store ALL intervals and thresholds in the database, configurable per client
- Provide sensible defaults but allow per-client overrides from the dashboard
- Build a simple "client profile" concept: low-traffic, medium-traffic, high-traffic with preset thresholds

**Phase mapping:** Phase 1 (data model). Include threshold configuration in the client model from the start.

---

### Pitfall 13: Email Alert Deliverability

**What goes wrong:** Alert emails land in spam, are rate-limited by the email provider, or silently fail. Operators miss critical security alerts because Gmail flagged the email.

**Prevention:**
- Use a transactional email service (SendGrid free tier, Mailgun, or Amazon SES) not direct SMTP
- Set up SPF, DKIM, and DMARC records for the sending domain
- Implement email delivery tracking (did the provider accept it?)
- Always duplicate email alerts in the dashboard -- email is a notification, not the source of truth

**Phase mapping:** Phase 1 (alerting infrastructure).

---

### Pitfall 14: Not Logging Your Own Actions for Client Accountability

**What goes wrong:** A client asks "when did you last check our site?" or disputes a finding. There is no audit trail of what the platform did, when, and what it found. This undermines trust and makes disputes impossible to resolve.

**Prevention:**
- Log every scan execution with timestamp, client, scan type, result summary, and duration
- Make this audit log visible in the dashboard and exportable
- Include scan history in monthly reports ("we performed X scans this month, here are the results")

**Phase mapping:** Phase 1 (core logging). Build the audit trail into the task execution framework from the start.

---

## Phase-Specific Warnings

| Phase Topic | Likely Pitfall | Mitigation |
|-------------|---------------|------------|
| Foundation / Data Model | Log storage grows unbounded; no client data isolation | Define retention policy and partition by client before writing collection code |
| Foundation / Celery Setup | Silent task failures; no retry logic | Implement `acks_late`, retries, health watchdog from day one |
| Foundation / Security | Plaintext client credentials in DB or config | Field-level encryption and `.gitignore` for secrets from first commit |
| SSL + Blacklist Monitoring | False sense of completeness -- these are easy wins but not sufficient alone | Ship these first to prove the pipeline works, but set expectations with clients |
| CVE Scanning | Building custom scanner instead of wrapping existing tools | Use osv-scanner, Trivy, or OWASP ZAP API; custom code is for orchestration only |
| Log Anomaly Detection | Alert fatigue from no baseline; ML scope creep | Mandatory baseline period; use statistical thresholds not ML for MVP |
| Report Generation | 80% manual effort despite "semi-automatic" label | Build templates with auto-filled sections; one-click export |
| Alerting | Email deliverability failures; no fallback | Use transactional email service; dashboard is the source of truth |
| Deployment | No monitoring of the monitor itself | External uptime check + daily heartbeat email |
| Client Onboarding | No baseline period; wrong thresholds for client traffic profile | Learning mode period; per-client configurable thresholds |

---

## Sources

- Domain knowledge from security monitoring platform architecture patterns (MEDIUM confidence -- well-established patterns but not verified against latest 2026 sources due to search tool unavailability)
- Celery best practices for task reliability are well-documented in Celery's official documentation (acks_late, retry patterns)
- LGPD (Lei Geral de Protecao de Dados) compliance requirements for IP address and access log storage in Brazil
- OWASP recommendations for credential storage and security tool integration patterns
