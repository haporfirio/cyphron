# Feature Landscape: v2.0 Cyphron Client-Ready

**Domain:** Security monitoring platform -- client-ready hardening, infrastructure, and operational features
**Researched:** 2026-03-25
**Confidence:** HIGH

**Scope:** Only v2.0 features. All v1.0 features (monitoring, alerts, dashboard, PDF, AI) are validated and out of scope.

---

## Table Stakes

Features that MUST exist before accepting the first paying client. Missing any of these = unprofessional or unsafe.

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| Security headers (CSP, HSTS, X-Frame, etc.) | Any production web app must have them. Clients would discover missing headers in their own security audits. | Low | Secweb one-liner integration |
| Rate limiting on auth endpoints | Brute force protection is basic security hygiene. | Low | slowapi already installed; apply to /auth/* routes |
| Input validation hardening | Prevent injection attacks on all API inputs. | Medium | Audit all Pydantic models, add length limits, regex patterns |
| Audit logging (who did what, when) | Required for LGPD accountability (Art. 50). Client-facing operations must be traceable. | Medium | structlog with bound context (user, IP, action) |
| Supabase migration | Managed database with automatic backups. Local PostgreSQL in Docker is not acceptable for client data. | Medium | Configuration change, not code rewrite |
| Cloudflare Tunnel | Dashboard MUST NOT be publicly accessible. Zero-trust access is baseline for a security product. | Medium | Docker service + CF dashboard config |
| SSL on all connections | Database, Redis, API -- all must use TLS. | Low | Supabase requires SSL; add `ssl=require` to connection strings |
| Secrets management | No hardcoded secrets, no defaults in production. | Low | Validate .env loading, fail-fast if critical vars missing |
| Professional PDF report | Current PDF is functional but not branded. A R$600/month service needs polished deliverables. | High | Template redesign with Cyphron branding, cover page, LGPD section |
| Email alert notifications | Clients expect to be notified of critical security issues immediately, not just via operator's Telegram. | Medium | Extend fastapi-mail with client alert templates |

## Differentiators

Features that set Cyphron apart from generic monitoring tools. Not expected but valuable.

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| LGPD compliance section in PDF report | Maps each monitoring capability to specific LGPD articles (46, 50). Turns a technical report into legal evidence. This is the core value proposition. | Medium | Content creation + template section |
| AI-powered alert recommendations | Alert emails include AI-generated plain-language recommendations (already have AI summary engine). | Low | Pipe existing AI summaries into email templates |
| Security score trend over time | Monthly report shows score evolution, proving improvement under Cyphron's watch. | Low | Data already exists in SecurityScore table; add trend chart to PDF |
| Client onboarding checklist | Structured flow that captures domain, endpoints, Cloudflare zone, API keys. Prevents missed configuration. | Medium | New UI flow + backend validation |
| Cloudflare Access zero-trust | Operator dashboard protected by identity-aware proxy. Beyond basic auth. | Low | CF Access policy + JWT validation middleware |
| Automated report scheduling | Generate and email monthly reports automatically via Celery Beat. | Medium | New Celery task + email attachment |

## Anti-Features

Features to explicitly NOT build in v2.0.

| Anti-Feature | Why Avoid | What to Do Instead |
|--------------|-----------|-------------------|
| Client login portal | Adds multi-tenant complexity, auth flows, session management for clients. Premature for 1-5 clients. | Send reports and alerts via email. Clients don't need dashboard access. |
| White-label theming | Engineering effort for a feature that only matters with reseller partners. | Use Cyphron branding consistently. Revisit in v3.0. |
| Multi-language support (i18n) | All clients are Brazilian PMEs. English is not needed. | Hard-code Portuguese in all client-facing content (emails, PDFs). |
| Real-time WebSocket alerts | Complex infrastructure for a feature with 1 operator. Push notifications are sufficient. | Telegram + email for alerts. Dashboard polls via React Query. |
| RBAC (role-based access control) | Single operator. No roles to manage. | Simple authenticated/unauthenticated check (current auth model). |
| Billing/invoicing integration | Separate concern. Mixing billing with monitoring adds complexity. | Use external invoicing (NotaFiscal.io or similar). |
| Custom monitoring intervals per client | Adds UI complexity and Celery scheduling complexity. | Fixed intervals work for 1-5 clients. Revisit when needed. |

## Feature Dependencies

```
Hardening (security headers, rate limiting, audit logging)
    --> Supabase migration (can't harden what's on localhost)
        --> Cloudflare Tunnel (expose securely)
            --> Cloudflare Access (zero-trust layer)

PDF redesign (independent, can happen in parallel)
    --> Email delivery (send the improved PDF)
        --> Automated report scheduling (Celery Beat)

Client onboarding flow (independent, after core infra)
    --> Alert email notifications (onboarding captures client email)
        --> E2E test with real client data
```

## MVP Recommendation for v2.0

**Phase 1 -- Security foundation (MUST before any client data):**
1. Security headers (Secweb)
2. Rate limiting on all endpoints
3. Input validation audit
4. Audit logging (structlog)
5. Replace python-jose with PyJWT
6. Secrets validation (fail-fast on missing env vars)

**Phase 2 -- Infrastructure:**
1. Supabase migration (database)
2. Cloudflare Tunnel setup
3. Cloudflare Access JWT validation
4. Docker Compose for production (Hetzner VPS)

**Phase 3 -- Client deliverables:**
1. PDF report redesign with Cyphron branding + LGPD section
2. Email templates (alert notification, report delivery)
3. Automated monthly report generation + email send

**Phase 4 -- Operations:**
1. Client onboarding checklist flow
2. Alert email notifications to clients
3. E2E testing with real client data

**Defer:** White-label, client portal, RBAC, billing, real-time WebSocket, i18n.

---

## Sources

- v1.0 feature analysis from existing codebase
- [Supabase Connection Docs](https://supabase.com/docs/guides/database/connecting-to-postgres)
- [Cloudflare Zero Trust Docs](https://developers.cloudflare.com/cloudflare-one/)
- LGPD Articles 46, 50 (technical security measures)

---
*Feature landscape for: Cyphron v2.0 Client-Ready*
*Researched: 2026-03-25*
