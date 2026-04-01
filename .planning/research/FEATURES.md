# Feature Research: v3.0 SaaS Self-Service

**Domain:** Multi-tenant self-service cybersecurity monitoring SaaS for Brazilian PMEs
**Researched:** 2026-04-01
**Confidence:** HIGH (features informed by competitor analysis of UNXPOSE, SecurityScorecard, ConnectWise; SaaS onboarding best practices; and existing Cyphron v2.0 codebase)

**Scope:** Only NEW features for v3.0 SaaS transformation. All v1.0 monitoring (uptime, SSL, DNSBL, CVE, Cloudflare, AI summaries, score, PDF reports) and v2.0 hardening (security headers, Supabase, Cloudflare Tunnel/Access, audit logging) are validated and assumed present. This document answers: "What must the self-service client experience include?"

---

## Feature Landscape

### Table Stakes (Users Expect These)

Features PME clients assume exist in any SaaS they pay for. Missing these = product feels incomplete or untrustworthy.

| Feature | Why Expected | Complexity | Dependencies | Notes |
|---------|--------------|------------|--------------|-------|
| **Self-service signup with email/password** | Every SaaS has signup. PMEs will not call to create an account. | MEDIUM | Supabase Auth or custom auth model expansion | New auth flow separate from operator login. Supabase Auth provides email+password, magic link, social login out of the box. Avoids building custom email verification, password reset, etc. |
| **Multi-tenant data isolation** | Client A must never see Client B's data. Non-negotiable for a security product. | HIGH | Supabase RLS + tenant_id on all tables | Every row in every monitoring table needs a `tenant_id` (maps to the organization). Supabase RLS policies enforce isolation at the database level. Current schema has `client_id` on most tables -- this becomes the tenant boundary. |
| **Client dashboard with security overview** | Clients need a place to see their security posture. This is the core product experience. | HIGH | Multi-tenancy, security score, monitor results | Must show: current security score, score trend, active alerts, monitoring status (uptime/SSL/domain/DNSBL), latest AI summary. NOT a copy of the operator dashboard -- simpler, focused on "am I safe?" |
| **AI summaries in plain language** | PMEs without a tech team need "mastigado" (pre-digested) analysis. This is what Professor Rafael validated as the differentiator. | MEDIUM | Existing AI summary engine (OpenRouter) | Reuse existing ai_summary_service.py but present differently: operator sees technical details, client sees simplified "what happened, what it means, what to do" format. May need a second prompt template. |
| **Remediation suggestions** | If the product finds problems, it must tell clients what to do about them. Every competitor (UNXPOSE, SecurityScorecard, ConnectWise) does this. | MEDIUM | AI summaries, CVE findings, alert data | Generate actionable "fix this" steps per finding. AI-powered: take the CVE/alert context and produce a PME-readable recommendation. Prioritized by severity. |
| **Plan selection during signup** | Clients expect to choose a plan before starting. Even if there are only 2-3 tiers. | LOW | Plan/tier configuration | Can start with a single plan or "basic vs pro" with feature gating. Does NOT require billing integration at launch -- can be manual invoicing for early clients. |
| **Onboarding wizard (add domains/endpoints)** | After signup, clients must configure what to monitor. Without guided setup, they will drop off. | MEDIUM | Client dashboard, monitoring infrastructure | 3-7 steps: company info, primary domain, endpoints to monitor, optional Cloudflare integration. Validates domain ownership (DNS TXT record or endpoint verification). Current operator onboarding wizard (OPS-01/02) is a reference but client-facing version must be simpler. |
| **Alert notifications (email + in-dashboard)** | Clients expect to know when something goes wrong without logging in. | LOW | Existing alert system, email templates | v2.0 already has email alerts to clients (OPS-03/04). For v3.0: add in-dashboard notification center, allow clients to configure alert preferences (email, severity thresholds). |
| **Report access (view/download PDF)** | Clients paying monthly expect to access their reports anytime, not wait for email. | LOW | Existing PDF reports, multi-tenancy | Add a "Reports" section to client dashboard listing generated reports with download links. Reports already exist -- just surface them in the client UI with RLS filtering. |
| **Account settings (profile, password, notifications)** | Basic self-service account management. | LOW | Auth system | Edit name, email, password. Toggle alert email preferences. Nothing complex. |

### Differentiators (Competitive Advantage)

Features that set Cyphron apart from UNXPOSE, generic monitoring tools, and enterprise solutions. These are where the PME-focused value proposition lives.

| Feature | Value Proposition | Complexity | Dependencies | Notes |
|---------|-------------------|------------|--------------|-------|
| **LGPD compliance evidence dashboard** | No competitor provides a dedicated LGPD mapping for PMEs. Enterprise tools (OneTrust, Securiti) cost R$50K+/year. Cyphron maps monitoring activities directly to LGPD articles (46, 48, 37, 50) in a visual dashboard, not just in the PDF. | MEDIUM | Existing LGPD report section, security score | Show: "Article 46 (Technical Measures) -- Covered by: uptime monitoring, SSL checks, CVE scanning." Interactive, always up to date. This alone justifies the monthly fee for compliance-conscious PMEs. |
| **AI security advisor ("O que fazer?")** | Beyond just listing findings, provide a conversational-style AI section that answers "What should I prioritize this month?" in plain Portuguese. UNXPOSE does automated findings; Cyphron adds human-readable prioritized advice. | MEDIUM | AI summary engine, all monitoring data | Aggregate all findings (CVEs, alerts, score changes) into a monthly "advisor" view. "Your biggest risk this month is an outdated WordPress plugin on example.com.br. Update to version X to fix 3 critical CVEs." |
| **Security score as marketing hook** | A single 0-100 score is immediately understandable. SecurityScorecard proved this model at enterprise scale. For PMEs, showing "Your score improved from 62 to 78 since you started with Cyphron" is powerful retention. | LOW | Existing score_service.py, score history | Already built in v1.0. For v3.0: make it the centerpiece of the client dashboard. Show trend chart, breakdown by category, comparison with industry average (even if simulated initially). |
| **One-click Cloudflare setup** | Many Brazilian PMEs already use Cloudflare (free tier). Integrating WAF/DDoS visibility without technical knowledge is a differentiator vs tools that require manual log configuration. | MEDIUM | Existing cloudflare_service.py, onboarding wizard | During onboarding: "Do you use Cloudflare? Enter your API token and we handle the rest." Current operator flow already validates Cloudflare tokens (OPS-02). |
| **Automated monthly report with email delivery** | Clients receive a branded PDF report on the 1st of every month without lifting a finger. Already built in v2.0 (RPT-04/05) -- for v3.0, this becomes a self-service expectation rather than an operator-triggered action. | LOW | Existing report_service.py, celery beat, email system | Already implemented. Just ensure it works per-tenant in the multi-tenant model. Clients can also generate on-demand reports from their dashboard. |
| **Domain verification for trust** | Verify that the person signing up actually owns the domain they want to monitor. Prevents abuse and builds trust. DNS TXT record verification like Google Search Console. | MEDIUM | Onboarding wizard | Generate a unique TXT record value per signup. Client adds it to their DNS. System verifies. Without this, anyone could sign up and monitor domains they do not own. |
| **Notification preferences** | Let clients choose: what alert severities trigger email, daily/weekly digest vs immediate, opt-in to Telegram bot. | LOW | Alert system, client settings | Simple preferences page. Most competitors make this table stakes but PMEs appreciate being able to reduce noise. |

### Anti-Features (Commonly Requested, Often Problematic)

Features that seem good but create complexity disproportionate to their value at current scale (target: 10-50 PME clients).

| Feature | Why Requested | Why Problematic | Alternative |
|---------|---------------|-----------------|-------------|
| **Real-time WebSocket dashboard** | "I want to see attacks happening live" | Enormous infrastructure complexity (WebSocket servers, connection management, Redis pub/sub). PMEs check their dashboard weekly, not continuously. 95% of the time nobody is watching. | Poll-based dashboard with React Query (refetch every 60s). Alerts via email for urgent items. Real-time adds cost with zero retention value for PMEs. |
| **White-label for consultores** | "Other security consultants could resell" | Multi-brand theming, custom domains, partner portal, revenue sharing logic. This is a separate product, not a feature. | Build Cyphron brand first. White-label is a v4.0+ business model expansion, not a v3.0 feature. |
| **Full SIEM correlation** | "Correlate logs across sources like Splunk" | SIEM is an enterprise product category (Splunk, Elastic SIEM cost $50K-$500K/year). Attempting this for PMEs means competing with Splunk on a fraction of the budget. | Focus on web security monitoring. Detect attacks in access logs, flag CVEs, monitor uptime. Let enterprise clients use Splunk. Cyphron is not a SIEM. |
| **Custom monitoring intervals per client** | "Enterprise client wants 1-minute checks, basic wants 5-minute" | Celery task scheduling per tenant, UI complexity, capacity planning headaches. For 10-50 clients, fixed intervals work fine. | Fixed intervals (5-minute uptime, daily CVE, daily AI summary). Offer shorter intervals only in enterprise tier as a manual configuration by admin. |
| **Automated billing with payment gateway** | "I want clients to pay automatically" | Stripe integration, subscription lifecycle (upgrades, downgrades, dunning, refunds, invoicing), tax compliance (nota fiscal in Brazil), webhook handling. This is 2-4 weeks of work for a feature that serves 10-50 clients. | Manual billing via Pix/boleto for early clients. Add Stripe when crossing ~30 active clients. Use a plan/tier model in the database so billing CAN be automated later without refactoring. |
| **Mobile app** | "Clients want to check on their phone" | Separate codebase (React Native/Flutter), app store submissions, push notifications, maintenance burden. | Responsive web dashboard. shadcn/ui + Tailwind produce mobile-friendly layouts by default. PWA (add-to-homescreen) if clients want an app-like experience. Zero additional code needed. |
| **Multi-user per organization** | "Our IT manager and CEO both want access" | RBAC per organization, invitation flow, role permissions, seat-based pricing. Complexity multiplier for a feature most PMEs (1-5 employees with IT concerns) will not use. | Single account per organization in v3.0. The person who signs up is the "admin." Add multi-user when clients actually request it (likely v3.x). Design the data model with `organization_id` so it is possible later. |
| **i18n (English)** | "Expand to US market" | Translation of all UI strings, reports, AI prompts, email templates. Double the content maintenance. | All client-facing content in Portuguese. The US market expansion (Phase 3 business plan) is a separate milestone. Hard-code pt-BR now. |
| **Self-service plan changes (upgrade/downgrade)** | "Let clients change their own plan" | Requires proration logic, billing integration, feature gating enforcement, credit management. | Admin changes plans manually in the admin panel. Client can REQUEST a plan change. At 10-50 clients, manual management is faster than building automation. |

## Feature Dependencies

```
[Supabase Auth / Auth System Expansion]
    |
    +---> [Multi-Tenant Data Isolation (RLS)]
    |         |
    |         +---> [Client Dashboard]
    |         |         |
    |         |         +---> [Security Score Display] (reuses existing score_service)
    |         |         +---> [AI Summary Display] (reuses existing ai_summary_service)
    |         |         +---> [Alert Feed] (reuses existing alert_service)
    |         |         +---> [LGPD Compliance View]
    |         |         +---> [Report Access / Download]
    |         |
    |         +---> [Notification Preferences]
    |
    +---> [Self-Service Signup Flow]
              |
              +---> [Plan Selection]
              +---> [Onboarding Wizard]
                        |
                        +---> [Domain Verification]
                        +---> [Cloudflare Integration Setup]
                        +---> [Monitoring Auto-Provisioning]

[Admin Panel] (independent track, can parallel with above)
    |
    +---> [Platform Metrics Dashboard]
    +---> [Plan/Tier Management]
    +---> [Client Overview] (NO access to security data)

[Remediation Suggestions] --enhances--> [Client Dashboard]
[AI Security Advisor] --enhances--> [Client Dashboard]
[Domain Verification] --enhances--> [Onboarding Wizard]

[Multi-User per Org] --conflicts-with--> [Single Account per Org in v3.0]
    (design data model to support both, implement single-user first)
```

### Dependency Notes

- **Client Dashboard requires Multi-Tenancy:** Cannot show "your data" without tenant isolation. This is the critical path.
- **Multi-Tenancy requires Auth Expansion:** Current User model has no tenant/organization concept. Must add `organization_id` (or repurpose `client_id`) before any client-facing feature.
- **Onboarding Wizard requires Signup:** Obvious, but the wizard is what converts a signup into a monitored client. Without it, new users have an empty dashboard.
- **Admin Panel is independent:** Henrique's platform admin view does not depend on client features. Can be built in parallel.
- **Remediation Suggestions enhance Dashboard:** Not a prerequisite for launch, but dramatically increase perceived value. Add in v3.1 if not in v3.0.
- **Multi-User conflicts with simplicity in v3.0:** Design the schema with organization_id so multi-user is possible later. Implement single-user-per-org now.

## MVP Definition

### Launch With (v3.0 MVP)

Minimum viable SaaS experience -- what is needed for a PME to sign up, configure monitoring, and see value without Henrique doing it manually.

- [ ] **Auth system expansion** -- Separate client auth from operator auth. Client signup with email+password. Email verification. Password reset. (Supabase Auth recommended.)
- [ ] **Multi-tenant data isolation** -- RLS policies on all tables using tenant_id/organization_id. Every query scoped to the authenticated tenant.
- [ ] **Self-service signup** -- Landing page with plan overview, signup form, email verification.
- [ ] **Onboarding wizard** -- 5-step flow: company info, primary domain, endpoints, (optional) Cloudflare token, confirmation. Domain reachability validation.
- [ ] **Client dashboard** -- Security score (big number + trend), active alerts (top 5), monitoring status cards (uptime/SSL/domain/DNSBL), latest AI summary excerpt.
- [ ] **AI summaries for clients** -- Simplified, Portuguese, non-technical version of existing AI summaries. "O que aconteceu" + "O que fazer."
- [ ] **Report access** -- List of generated reports with PDF download. Monthly report auto-generated.
- [ ] **Account settings** -- Edit profile, change password, notification preferences.
- [ ] **Admin panel** -- Henrique sees: total clients, MRR estimate, plan distribution, recent signups, system health. No access to client security data.
- [ ] **Plan/tier data model** -- Database tables for plans with feature limits (domains, endpoints, monitoring frequency). Even if only 1 plan at launch, the model must exist for future billing.

### Add After Validation (v3.x)

Features to add once core self-service works and first 5-10 clients are active.

- [ ] **Remediation suggestions per finding** -- AI-generated fix instructions for each CVE, each alert. Trigger: clients asking "what do I do about this?"
- [ ] **LGPD compliance dashboard** -- Interactive view mapping monitoring to LGPD articles. Trigger: clients using reports as legal evidence.
- [ ] **AI Security Advisor** -- Monthly prioritized advice view. Trigger: clients not reading full reports.
- [ ] **Domain verification (DNS TXT)** -- Verify domain ownership. Trigger: concern about unauthorized monitoring signups.
- [ ] **Notification preferences granularity** -- Choose severity levels, digest frequency. Trigger: clients complaining about too many/few emails.
- [ ] **Automated billing integration** -- Stripe or local gateway. Trigger: crossing ~30 clients where manual billing becomes unsustainable.
- [ ] **Multi-user per organization** -- Invite team members with roles. Trigger: clients explicitly requesting it.

### Future Consideration (v4.0+)

Features to defer until product-market fit is established and revenue supports the engineering effort.

- [ ] **White-label theming** -- Only relevant when reseller/partner model is validated
- [ ] **i18n (English)** -- Only relevant when expanding to US market
- [ ] **Real-time WebSocket dashboard** -- Only relevant at enterprise scale with SOC teams
- [ ] **Full SIEM correlation** -- Only relevant if pivoting to enterprise market
- [ ] **Custom monitoring intervals** -- Only relevant with tiered enterprise plans
- [ ] **Mobile app** -- Only if responsive web proves insufficient (unlikely)

## Feature Prioritization Matrix

| Feature | User Value | Implementation Cost | Priority | Existing Asset |
|---------|------------|---------------------|----------|----------------|
| Multi-tenant data isolation | HIGH | HIGH | P1 | client_id exists on all tables |
| Auth system expansion | HIGH | MEDIUM | P1 | User model exists, needs tenant concept |
| Self-service signup | HIGH | MEDIUM | P1 | None -- new flow |
| Client dashboard | HIGH | HIGH | P1 | Operator dashboard as reference |
| Onboarding wizard | HIGH | MEDIUM | P1 | Operator wizard (OPS-01/02) as reference |
| AI summaries (client view) | HIGH | LOW | P1 | ai_summary_service.py fully built |
| Report access | MEDIUM | LOW | P1 | report_service.py, PDF fully built |
| Account settings | MEDIUM | LOW | P1 | Basic auth settings exist |
| Plan/tier data model | MEDIUM | LOW | P1 | None -- new tables |
| Admin panel | MEDIUM | MEDIUM | P1 | None -- new dashboard |
| Remediation suggestions | HIGH | MEDIUM | P2 | AI engine exists, needs new prompts |
| LGPD compliance dashboard | HIGH | MEDIUM | P2 | LGPD PDF section exists |
| AI Security Advisor | MEDIUM | MEDIUM | P2 | AI engine exists |
| Domain verification | MEDIUM | MEDIUM | P2 | None |
| Notification preferences | LOW | LOW | P2 | Alert system exists |
| Automated billing | MEDIUM | HIGH | P3 | None |
| Multi-user per org | LOW | HIGH | P3 | None |
| White-label | LOW | HIGH | P3 | None |

**Priority key:**
- P1: Must have for v3.0 SaaS launch
- P2: Should have, add when first clients validate demand
- P3: Nice to have, future consideration after PMF

## Competitor Feature Analysis

| Feature | UNXPOSE (Brazil) | SecurityScorecard (US) | ConnectWise (US/MSP) | Cyphron v3.0 Approach |
|---------|-------------------|----------------------|---------------------|----------------------|
| Self-service signup | Yes, SaaS self-serve | Enterprise sales | MSP-managed | Self-serve for PMEs, manual onboarding option for larger |
| Security score | Risk score per asset | A-F letter grade, 0-100 | MSP Security Score | 0-100 numeric score with category breakdown (already built) |
| Dashboard | Asset-centric view | Scorecard with risk factors | Multi-client MSP view | Client-focused "am I safe?" view with AI summary |
| AI analysis | Automated findings | AI agents for remediation | AI-driven alerts | AI summaries in plain Portuguese -- biggest differentiator |
| Remediation guidance | Automated fix suggestions | Remediation plans with steps | Prioritized remediation | AI-generated Portuguese recommendations per finding |
| LGPD mapping | None visible | GDPR focus | None (US-focused) | Direct LGPD article mapping -- unique in Brazil market |
| Reporting | Automated reports | Executive reports | MSP reporting templates | Branded PDF with LGPD section (already built) |
| Client portal | Full SaaS dashboard | Vendor can see their score | Client sees vulnerabilities | Simplified dashboard for non-technical PME owners |
| Pricing model | Per-asset SaaS | Enterprise negotiated | Per-seat MSP | Fixed plans: Basic/Pro for PMEs, simple pricing |
| Target audience | Startups/SMEs Brazil | Enterprise/third-party risk | MSPs managing clients | PMEs without IT team, LGPD compliance as hook |
| Language | Portuguese | English | English | Portuguese only -- advantage in Brazil |

**Cyphron's competitive position:** UNXPOSE is the closest competitor (Brazilian, PME-focused, SaaS). Cyphron differentiates on: (1) LGPD-specific compliance evidence, (2) AI analysis in plain Portuguese, (3) simpler UX for business owners (not technical security teams), (4) lower price point targeting micro/small businesses.

## Sources

- [UNXPOSE -- Brazil cybersecurity platform for SMEs](https://unxpose.com/en) -- Competitor analysis (MEDIUM confidence -- features from marketing page, not hands-on testing)
- [SecurityScorecard -- Supply Chain & Third-Party Risk Platform](https://securityscorecard.com/) -- Enterprise security rating reference (HIGH confidence)
- [ConnectWise Security Dashboard -- MSP Security Score](https://www.connectwise.com/platform/bcdr/security-dashboard) -- MSP client portal reference (HIGH confidence)
- [SaaS Onboarding Best Practices 2026](https://designrevision.com/blog/saas-onboarding-best-practices) -- 5-15 min optimal, 3-7 steps (HIGH confidence)
- [Supabase Row Level Security for Multi-Tenancy](https://supabase.com/docs/guides/database/postgres/row-level-security) -- Tenant isolation pattern (HIGH confidence)
- [Multi-Tenant Architecture with RLS on Supabase](https://www.antstack.com/blog/multi-tenant-applications-with-rls-on-supabase-postgress/) -- Implementation patterns (MEDIUM confidence)
- [Key Features SaaS Customers Expect in 2026](https://www.saasfourm.com/key-features-saas-customers-expect/) -- Table stakes for modern SaaS (MEDIUM confidence)
- [LGPD Compliance Requirements](https://secureprivacy.ai/blog/lgpd-compliance-requirements) -- LGPD articles and PME obligations (HIGH confidence)
- [Brazil Cybersecurity Market Report](https://www.marketsandmarkets.com/PressReleases/brazil-cybersecurity.asp) -- Market size $3.7B in 2026, 10%+ growth (MEDIUM confidence)
- [SaaS Billing Platforms 2026](https://www.outseta.com/posts/best-saas-billing-platforms) -- Billing integration timing (MEDIUM confidence)
- [AWS Tenant Onboarding Best Practices](https://aws.amazon.com/blogs/apn/tenant-onboarding-best-practices-in-saas-with-the-aws-well-architected-saas-lens/) -- Multi-tenant provisioning patterns (HIGH confidence)

---
*Feature research for: Cyphron v3.0 SaaS Self-Service*
*Researched: 2026-04-01*
