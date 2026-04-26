# Cyphron

> **Automated CVE surveillance and alerting platform for small IT service providers.** Built solo, end-to-end, as a commercial attempt. Now open-sourced as a portfolio artifact.

[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](./LICENSE)
[![Status](https://img.shields.io/badge/status-portfolio%20artifact-blue.svg)](#status)

---

## Why this exists, and why it's open source now

I built Cyphron over eighteen months as a solo attempt to commercialize a CVE-monitoring SaaS for small Brazilian IT service providers — the MSPs and IT shops who need to tell their clients *what broke, why it matters, and what to do* but don't have the budget for enterprise SOC tools.

In April 2026 I dropped the commercial bet. The reasons were not technical: I was falling behind in university, and a longer look at what I actually wanted out of my career — international work in cybersecurity — made it clear that running a bootstrapped side-business in a different timezone was the wrong use of my hours. So I tore down the paid infrastructure, rotated every credential, and opened the repository.

What's here is not polished. It's the real thing: nineteen phases of design, planning, audits, security reviews, UAT logs, and retros in `.planning/`, plus the working code behind them. This is the shape of what one person can build end-to-end when they treat every phase as a chance to practice the SDLC properly.

If you're evaluating me as a junior / entry-level candidate in application security, pentest, or cloud security, the most useful things to look at are:

- The [Security posture](#security-posture) section below
- `.planning/phases/05-security-hardening/` — encryption, RLS, audit log, dependency scanning
- `.planning/phases/18-observability-hardening/` — dual-layer auth, secrets management, CF Access rollout
- A handful of commit messages — the work is documented as it happened, not reconstructed.

## What it does

- **Continuous CVE monitoring** for each client's declared stack (OS, services, versions), with daily scans against the NVD feed and automatic severity scoring.
- **Multi-channel alerting** with per-client cooldown logic (6h per `(client, alert_type)`) to prevent alert fatigue.
- **AI-generated summaries** aimed at the *client's owner*, not the technician — plain Portuguese explanations of what happened, what it means, and what to do, powered by Gemini.
- **Admin panel** (operator-facing): multi-tenant management, invite-only client onboarding, Stripe billing with setup fee + recurring trial, system health, reports.
- **Client dashboard**: security score (0-100), alerts, CVE feed, AI summaries, LGPD evidence (Brazil's GDPR equivalent; Arts. 46/48/37/50), monthly PDF reports.
- **Operational monitors** — 15 Celery Beat tasks covering uptime, TLS certificate expiration, domain expiration, DNSBL blacklists, rate spikes, brute-force detection, log ingestion (nginx, Apache, Cloudflare), session cleanup.

## Product preview

Screenshots below are from the client dashboard running with seeded demo data ("Acme Security"). The platform is no longer deployed, but this is the same UI that paying clients used between Feb–Apr 2026.

**Overview** — security score, AI-generated digest, integration health (Cloudflare, DNSBL, SSL):
![Client dashboard overview](docs/screenshots/dashboard-overview.png)

**Alerts** — multi-severity feed with per-client cooldown to prevent alert fatigue:
![Alerts feed](docs/screenshots/dashboard-alerts.png)

**AI summaries** — daily security-posture digest in plain Portuguese, powered by Gemini, written for the client's owner (non-technical):
![AI summaries](docs/screenshots/dashboard-ai-summary.png)

**Vulnerabilities** — per-technology CVE feed with CVSS scoring, sourced from the NVD feed:
![Vulnerabilities / CVE feed](docs/screenshots/dashboard-vulnerabilities.png)

## Architecture

*Diagram below reflects the production topology as it ran between Feb–Apr 2026. The paid infrastructure is now torn down — see [Status](#status).*

```
┌──────────────────┐  HTTPS   ┌────────────────────┐  SQL/RLS  ┌──────────────┐
│   React 19 SPA   │ ───────► │  FastAPI (async)   │ ─────────►│  Postgres    │
│   Vite + Tailwind│          │  JWT + CF Access   │           │  (Supabase)  │
└──────────────────┘          └─────────┬──────────┘           └──────────────┘
                                        │
                                        │ Celery tasks
                                        ▼
                              ┌────────────────────┐           ┌──────────────┐
                              │  Celery Worker     │ ◄───────► │  Redis       │
                              │  Celery Beat       │           │  (Upstash)   │
                              └─────────┬──────────┘           └──────────────┘
                                        │
                                        │ scheduled scans
                                        ▼
                              ┌────────────────────┐
                              │  NVD CVE feed,     │
                              │  DNSBL, TLS probes │
                              │  Cloudflare API    │
                              │  nginx/Apache logs │
                              └────────────────────┘
```

### Stack

| Layer | Tech |
|---|---|
| Frontend | React 19 + TypeScript + Vite + Tailwind + shadcn/ui |
| Backend  | FastAPI (async) + SQLAlchemy 2.0 async + Pydantic v2 + Celery |
| Database | Postgres via Supabase (with RLS policies for tenant isolation) |
| Cache / broker | Redis via Upstash |
| Auth | JWT (operators) + Supabase Auth (clients) + dual-layer Cloudflare Access on `/admin` |
| Payments | Stripe (setup fee + recurring trial) |
| AI | Google Gemini (plain-language summaries), prompt versioned per phase |
| Observability | Sentry + Better Stack (logtail + heartbeats) |
| Infra (while deployed) | Fly.io (backend + worker) + Vercel (frontend) + Cloudflare (CDN + Access + Turnstile) |
| CI/CD | GitHub Actions — frontend lint + type-check + build, backend ruff; Dependabot on dependencies |

## Security posture

Every phase of development treated security as a first-class concern, not a final-sprint bolt-on. Each `.planning/phases/*/` directory contains the `CONTEXT`, `RESEARCH`, and `VERIFICATION` / `VALIDATION` / `REVIEW` artifacts that document the threat surface and mitigations considered at that phase. The dedicated [Phase 5 — Security Hardening](./.planning/phases/05-security-hardening/) and [Phase 18 — Observability Hardening](./.planning/phases/18-observability-hardening/) are the densest entry points. A sampling of what actually landed in code:

- **Authentication / authorization.** Operators authenticate over JWT with session cookies; the `/admin` route was additionally gated behind Cloudflare Access requiring Google SSO while the app was deployed. Clients authenticate via Supabase Auth. Admin actions mutate behind an append-only audit log (`audit_logs` table, enforced at the repository layer).
- **Multi-tenant isolation.** Tenant boundaries are enforced with Postgres Row-Level Security, not application-layer filters. See `backend/alembic/versions/010_enable_rls_all_tables.py` and `012_rls_policies.py`. Tests in `backend/tests/test_rls_isolation.py` assert that cross-tenant reads fail at the database, not the API.
- **Secrets management.** All credentials live in environment variables (local `.env`, never committed) and Fly secrets in production. `backend/.env.example` and `frontend/.env.example` have only placeholders. The history was audited with `gitleaks` and `trufflehog` before open-sourcing — see `scripts/scan-secrets.sh`. Sensitive per-tenant fields (e.g. API credentials entered in the onboarding wizard) are encrypted at rest with Fernet.
- **Threat modeling per phase.** Each phase documents threats and mitigations as they were identified during research and verification. One concrete example: the alert engine landed a 6h cooldown per `(client, alert_type)` to prevent an attacker (or a misconfigured monitor) from amplifying the outbound email channel. See the `f53fdd8 feat(alerts): 6h cooldown` commit and the Phase 14 validation docs for the full reasoning.
- **Dependency and secret surveillance.** Dependabot security alerts + security updates enabled on the repo; `gitleaks` and `trufflehog` wrapped in `scripts/scan-secrets.sh` for history audits; GitHub Advanced Security secret scanning + push protection active on the public repo.
- **Runtime posture.** nginx / Apache log ingestion feeds brute-force detection and rate-spike anomalies back into client alerts. Cloudflare WAF + Turnstile in front for bot / L7 protection while deployed.

If something looks off, the [SECURITY.md](./SECURITY.md) policy applies.

If something looks off, the [SECURITY.md](./SECURITY.md) policy applies.

## How to run locally

The repo ships with a complete local stack. You need Docker and Node 20 / Python 3.12.

```bash
git clone https://github.com/haporfirio/cyphron.git
cd cyphron

# 1. Environment variables (placeholders only — fill them in)
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env

# 2. Start Redis + Celery worker + Celery beat
docker compose up -d

# 3. Backend
cd backend
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --port 8080 --reload

# 4. Frontend (new terminal)
cd ../frontend
npm install
npm run dev
```

- Frontend: http://localhost:5173
- Backend:  http://localhost:8080
- Health:   http://localhost:8080/health

Seed operator accounts (for local use only):

```bash
cd backend
python -m seeds.seed_operators   # admin@example.com / ChangeMe1!
```

### Running the tests

```bash
cd backend
pytest --timeout=30 -v
```

Covers: RLS isolation, auth, monitors, alert engine, Stripe webhook idempotency, config validation, Celery Beat schedule sanity, JWT validation, audit log, input validation, security headers, encryption.

### Stripe webhook development

See the section at the bottom of the backend docs; the short version is `stripe listen --forward-to localhost:8080/api/webhooks/stripe` and paste the resulting `whsec_...` into `backend/.env`.

## Project planning artifacts

The `.planning/` directory is intentionally public. It contains the project's complete SDLC narrative — 19 phases of specs, research, plans, audits, UAT logs, retros, and decision logs. This is uncommon for an open-source repo and is kept on purpose: it's the most honest portfolio evidence I have.

Suggested reading order if you're a technical reviewer:

- `.planning/PROJECT.md` — product origin, decisions, positioning
- `.planning/phases/01-foundation/` — multi-tenant + auth scaffolding
- `.planning/phases/05-security-hardening/` — encryption, RLS, audit log, CSP, dependency scanning
- `.planning/phases/09-multi-tenant-foundation/` — RLS policy design and stress-testing
- `.planning/phases/10-client-dashboard-ai/` — AI pipeline + prompt design + evaluation
- `.planning/phases/14-product-completeness/` — post-MVP gaps and closure
- `.planning/phases/18-observability-hardening/` — Sentry + Better Stack + CF Access rollout

Each phase typically contains `CONTEXT`, `RESEARCH`, `PLAN`, `SUMMARY`, `VERIFICATION`, `VALIDATION`, and sometimes `REVIEW` / `RETRO`. They're working documents, not polished artifacts — typos, dead-ends, and mid-phase course corrections are preserved deliberately.

## License

MIT — see [LICENSE](./LICENSE).

## Status

**No longer maintained commercially.** The live infrastructure has been torn down and all credentials rotated. The only deployed surface that remains is the marketing landing page at [cyphronsec.com](https://cyphronsec.com); any attempt to reach the former `/admin` or `/dashboard` routes redirects back to this repository. Issues and PRs are not actively triaged — see [CONTRIBUTING.md](./CONTRIBUTING.md).
