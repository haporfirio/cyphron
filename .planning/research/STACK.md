# Technology Stack

**Project:** Cyphron -- Internal Security Monitoring / AIOps Platform
**Researched:** 2026-03-19
**Overall Confidence:** MEDIUM (versions based on training data up to May 2025; verify latest before installing)

---

## Recommended Stack

### Core Backend Framework

| Technology | Version | Purpose | Why | Confidence |
|------------|---------|---------|-----|------------|
| FastAPI | ~0.115+ | REST API framework | Async-native, auto-generates OpenAPI docs, Pydantic validation built-in, best Python framework for APIs in 2025. Outperforms Flask/Django REST for API-only backends. | HIGH |
| Pydantic | v2.x | Data validation & serialization | FastAPI's native validation layer. v2 is 5-17x faster than v1. Used for all request/response models and config. | HIGH |
| Uvicorn | ~0.32+ | ASGI server | Standard production server for FastAPI. Use with `--workers` for multi-process or behind Gunicorn. | HIGH |
| Python | 3.12+ | Runtime | Latest stable Python. 3.12 has significant performance improvements (10-15% faster). Use 3.12, not 3.13 (too new, ecosystem catching up). | HIGH |

**Why NOT Django:** Django is overkill here. You don't need its ORM, admin panel, template engine, or auth system for 2 operators. FastAPI is lighter, faster, and better suited for an API backend with a decoupled frontend.

**Why NOT Flask:** Flask lacks async support natively, has no built-in validation, and requires more boilerplate for the same result. FastAPI supersedes Flask for new projects.

### Task Queue & Scheduling

| Technology | Version | Purpose | Why | Confidence |
|------------|---------|---------|-----|------------|
| Celery | ~5.4+ | Async task queue | Already decided. Handles all monitoring tasks: CVE scans, SSL checks, log analysis, IP blacklist checks. Mature, battle-tested. | HIGH |
| Celery Beat | (bundled) | Periodic task scheduler | Built into Celery. Schedules recurring monitoring tasks (every 5min, hourly, daily). No extra dependency needed. | HIGH |
| Redis | ~7.x | Message broker + cache | Use as both Celery broker AND result backend. Also serves as cache for dashboard data and distributed locks. Simpler than running RabbitMQ separately. | HIGH |
| Flower | ~2.0+ | Celery monitoring dashboard | Web UI for monitoring Celery workers, task status, success/failure rates. Essential for debugging task failures. Run on internal port only. | HIGH |

**Why NOT RabbitMQ:** RabbitMQ is more robust for high-throughput message queuing, but for 1-5 clients with relatively infrequent tasks, Redis is simpler to deploy, cheaper to run, and serves double duty as cache. Switch to RabbitMQ only if you hit 50+ clients.

**Why NOT Dramatiq/Huey:** Celery is already decided and is the right call. Dramatiq is lighter but has a smaller ecosystem. Huey is too simple for scheduled monitoring tasks.

### Database

| Technology | Version | Purpose | Why | Confidence |
|------------|---------|---------|-----|------------|
| PostgreSQL | ~16+ | Primary database | Best relational DB for structured monitoring data. JSONB columns for flexible log/scan results. Excellent with SQLAlchemy. Free. | HIGH |
| SQLAlchemy | ~2.0+ | ORM | Industry standard Python ORM. v2.0 has modern async support via `asyncpg`. Type-safe query building. | HIGH |
| Alembic | ~1.14+ | Database migrations | SQLAlchemy's official migration tool. Handles schema evolution as you iterate. | HIGH |
| asyncpg | ~0.29+ | Async PostgreSQL driver | Required for SQLAlchemy async mode. Fastest Python PostgreSQL driver. | HIGH |

**Why NOT SQLite:** SQLite cannot handle concurrent writes from multiple Celery workers. PostgreSQL is essential for a task-queue-heavy application.

**Why NOT MongoDB:** Your data is inherently relational (clients -> monitors -> alerts -> reports). MongoDB would force you to denormalize unnecessarily. Use PostgreSQL JSONB columns for semi-structured data (log entries, scan results).

### Frontend

| Technology | Version | Purpose | Why | Confidence |
|------------|---------|---------|-----|------------|
| Next.js | ~14+ (App Router) | Frontend framework | Server-side rendering for fast dashboard loads, API routes for BFF pattern, built-in auth helpers, excellent DX. Best React meta-framework for dashboards. | HIGH |
| React | ~18+ | UI library | Bundled with Next.js. Component-based architecture perfect for dashboard widgets. | HIGH |
| TypeScript | ~5.x | Type safety | Catch bugs at compile time. Essential for a monitoring tool where UI bugs = missed alerts. Non-negotiable for new projects. | HIGH |
| Tailwind CSS | ~3.x | Styling | Utility-first CSS. Fastest way to build dashboard UIs without writing custom CSS. | HIGH |
| shadcn/ui | latest | UI component library | NOT a dependency -- it copies components into your project. High-quality, accessible components built on Radix UI + Tailwind. Perfect for dashboards (tables, charts, cards, alerts). | HIGH |
| Recharts | ~2.x | Charts & data visualization | Simple React charting library. Covers all dashboard needs: line charts for traffic, bar charts for alerts, pie charts for threat categories. | MEDIUM |
| TanStack Query | ~5.x | Server state management | Handles API data fetching, caching, background refetching. Essential for real-time dashboard feel without WebSockets complexity. | HIGH |

**Why NOT plain React (Vite + React):** For an internal tool with 2 users, you could use Vite + React SPA. But Next.js gives you file-based routing, SSR for heavy dashboard pages, and API routes for proxying to FastAPI -- all for minimal extra complexity.

**Why NOT Vue/Svelte:** React ecosystem is larger, more component libraries, easier to hire for if you scale. The operator (Igor) likely has React experience from web dev background.

**Why NOT Angular:** Massive overkill for an internal dashboard. Heavy framework overhead for 2 users.

**Why NOT Streamlit/Dash:** Tempting for Python devs, but you'll hit walls fast on custom UI, real-time updates, and PDF generation integration. Invest in a proper frontend from the start.

### Authentication

| Technology | Version | Purpose | Why | Confidence |
|------------|---------|---------|-----|------------|
| NextAuth.js (Auth.js) | ~5.x | Frontend auth | Handles session management, JWT, and login flow in Next.js. Supports credentials provider for simple email/password. | MEDIUM |
| python-jose | ~3.3+ | JWT handling (backend) | Lightweight JWT library for FastAPI. Validates tokens from NextAuth. | HIGH |
| passlib[bcrypt] | ~1.7+ | Password hashing | Industry standard bcrypt hashing for operator passwords. | HIGH |

**Why NOT Clerk/Auth0:** Paid services for 2 users is wasteful. Simple email/password with JWT is sufficient. Add OAuth later if you go SaaS.

### Security Monitoring Libraries

| Library | Version | Purpose | Why | Confidence |
|---------|---------|---------|-----|------------|
| `ssl` (stdlib) | built-in | SSL certificate checking | Python stdlib. Check cert expiry, chain validity, cipher suites. No dependency needed. | HIGH |
| `cryptography` | ~42+ | X.509 certificate parsing | Richer cert analysis than stdlib ssl. Parse SANs, issuers, algorithms. Also used for encrypting stored client credentials. | HIGH |
| `python-whois` | ~0.9+ | Domain expiration checking | Query WHOIS for domain registration/expiry dates. Simple and effective. | MEDIUM |
| `dnspython` | ~2.6+ | DNS queries + DNSBL lookups | Standard Python DNS library. Used for blacklist checking via DNS queries against Spamhaus, Barracuda, etc. Also useful for DNS record monitoring. | HIGH |
| `httpx` | ~0.27+ | Async HTTP client | Async HTTP client for uptime monitoring, response time measurement, and calling external APIs (NVD, AbuseIPDB). Replaces requests for async contexts. | HIGH |
| `python-nmap` | ~0.7+ | Network scanning | Python wrapper for Nmap. Port scanning and service detection for client assets. Optional for MVP -- only needed if scanning origin servers directly. | MEDIUM |

**IP Blacklist / Reputation Strategy:**

| Service | Type | Free Tier | Purpose | Confidence |
|---------|------|-----------|---------|------------|
| DNSBL (Spamhaus, Barracuda) | DNS query | Unlimited (non-commercial) | Check if IP is on known spam/abuse blacklists. Use `dnspython` to query. | HIGH |
| AbuseIPDB API | REST API | 1,000 checks/day | Check if IP has been reported for abuse. Community-driven. | MEDIUM |
| Shodan API | REST API | 100 queries/month | IP exposure analysis, open ports, services. Enrichment data. | MEDIUM |

**CVE Scanning Strategy:** Do NOT build your own CVE scanner from scratch. Instead:

1. **NVD API (NIST)** -- Free, official CVE database. Query by CPE (software identifier) to find known vulnerabilities. Rate-limited but sufficient for MVP.
2. **OSV.dev API** -- Google's open-source vulnerability database. Better for software dependency scanning. No API key needed.
3. **OWASP ZAP** (already in pentest toolkit) -- Can be automated via its REST API (`python-owasp-zap-v2.4`) for web application vulnerability scanning.

| Library | Version | Purpose | Why | Confidence |
|---------|---------|---------|-----|------------|
| `python-owasp-zap-v2.4` | ~0.4+ | OWASP ZAP automation | Automate ZAP scans from Celery tasks. ZAP already in their toolkit. | MEDIUM |
| NVD REST API | v2.0 | CVE database queries | Official NIST CVE database. Free API key gives 50 requests/30s. | HIGH |
| OSV.dev API | v1 | Dependency vulnerability scan | Google-backed. No API key needed. Good for detecting vulnerable packages. | MEDIUM |

### Email & Notifications

| Technology | Version | Purpose | Why | Confidence |
|------------|---------|---------|-----|------------|
| `fastapi-mail` | ~1.4+ | Email sending from FastAPI | Async email sending with Jinja2 templates. Wraps aiosmtplib. | MEDIUM |
| Resend | N/A | Email delivery service (primary) | Modern API, generous free tier (100 emails/day -- plenty for 1-5 clients). Better DX than SES. | MEDIUM |
| Amazon SES | N/A | Email delivery service (alternative) | Cheapest at scale ($0.10/1000 emails). Use if already on AWS infrastructure. | MEDIUM |

**Why NOT SendGrid/Mailgun:** Resend is simpler, cheaper for low volume, and has a modern Python SDK. SES is the cheapest if already on AWS.

### PDF Report Generation

| Technology | Version | Purpose | Why | Confidence |
|------------|---------|---------|-----|------------|
| WeasyPrint | ~62+ | HTML-to-PDF conversion | Render HTML/CSS templates to professional PDFs. Supports modern CSS (flexbox, grid). Best Python PDF library for styled reports. | MEDIUM |
| Jinja2 | ~3.1+ | PDF template engine | Render HTML templates with monitoring data before passing to WeasyPrint. Already a FastAPI/Python ecosystem standard. | HIGH |

**Why NOT ReportLab:** ReportLab requires programmatic layout (coordinates, frames). WeasyPrint lets you design reports in HTML/CSS -- much faster to iterate and maintain.

**Why NOT Puppeteer/Playwright:** Headless browser PDF generation is heavier, slower, and requires Node.js. WeasyPrint is pure Python and lighter.

**CRITICAL:** WeasyPrint has C library dependencies (cairo, pango, gdk-pixbuf). See PITFALLS.md for Docker setup requirements.

### Infrastructure & Hosting

| Technology | Purpose | Why | Confidence |
|------------|---------|-----|------------|
| Railway | Backend + DB hosting | Simplest deployment for Python + PostgreSQL + Redis. ~$5-20/month covers all services. Supports long-running processes (Celery workers). | MEDIUM |
| Vercel | Frontend hosting | Next.js on Vercel is zero-config, free tier handles internal tool traffic easily. Generous free tier for 2 users. | HIGH |
| Docker + docker-compose | Local dev & deployment | Containerize FastAPI + Celery + Redis + PostgreSQL. Consistent dev/prod environments. Required for Railway deployment. | HIGH |

**Why NOT Render:** Similar to Railway but free tier sleeps after inactivity -- unacceptable for a monitoring platform that must run 24/7. Railway is always-on.

**Why NOT AWS (EC2/ECS):** AWS is powerful but operationally complex for 2 devs. EC2 requires server management. ECS requires container orchestration knowledge. For 1-5 clients, Railway is 10x simpler.

**Why NOT Vercel for backend:** Vercel is serverless -- it cannot run Celery workers, long-running tasks, or maintain persistent connections. Backend MUST be on a service that supports long-running processes.

**Hosting Architecture:**
```
Vercel (free) --> Next.js frontend
     |
     v (API calls via HTTPS)
Railway (~$5-20/mo) --> FastAPI + Celery Workers + Celery Beat + Redis + PostgreSQL
```

**Estimated Monthly Cost (MVP):**
| Service | Cost |
|---------|------|
| Railway (backend + DB + Redis) | $5-20 |
| Vercel (frontend) | $0 (free tier) |
| Resend (email) | $0 (free tier) |
| Sentry (error tracking) | $0 (free tier) |
| NVD API | $0 (free) |
| AbuseIPDB | $0 (free tier) |
| Domain + DNS | ~$15/year |
| **Total** | **$5-20/month** |

### Dev Tools & Quality

| Technology | Version | Purpose | Why | Confidence |
|------------|---------|---------|-----|------------|
| Ruff | ~0.8+ | Python linter + formatter | Replaces flake8, black, isort in one tool. 10-100x faster. The standard in 2025. | HIGH |
| Mypy | ~1.13+ | Type checking | Catch type errors before runtime. Essential for a monitoring platform where bugs = missed alerts. | HIGH |
| Pytest | ~8.x | Testing | Standard Python testing. Use `pytest-asyncio` for async tests, `pytest-celery` for task tests. | HIGH |
| ESLint + Prettier | latest | Frontend linting/formatting | Standard JS/TS tooling. Next.js includes ESLint config out of the box. | HIGH |
| Docker Compose | ~2.x | Local development | Run full stack locally: FastAPI + Celery + Redis + PostgreSQL + Celery Beat in one command. | HIGH |
| pre-commit | ~3.x | Git hooks | Run Ruff, Mypy, ESLint before each commit. Prevents broken code from entering the repo. | HIGH |

### Logging & Observability

| Technology | Version | Purpose | Why | Confidence |
|------------|---------|---------|-----|------------|
| `structlog` | ~24.x+ | Structured logging | JSON-formatted logs. Essential for a monitoring platform to eat its own dog food. Integrates with stdlib logging. | MEDIUM |
| Sentry | free tier | Error tracking | Catch unhandled exceptions in both FastAPI and Celery workers. Free tier: 5K events/month, plenty for MVP. | HIGH |
| Flower | ~2.0+ | Celery task monitoring | Web dashboard showing worker status, task success/failure rates, task history. Essential for debugging. | HIGH |

---

## Alternatives Considered

| Category | Recommended | Alternative | Why Not |
|----------|-------------|-------------|---------|
| Backend Framework | FastAPI | Django REST Framework | Too heavy; ORM/admin not needed with decoupled frontend |
| Backend Framework | FastAPI | Flask | No native async, no auto-docs, more boilerplate |
| Database | PostgreSQL | MongoDB | Data is relational; Mongo forces denormalization |
| Database | PostgreSQL | SQLite | Cannot handle concurrent Celery worker writes |
| Frontend | Next.js + shadcn/ui | Streamlit/Dash | Hits walls on custom UI, PDF integration, real-time |
| Frontend | Next.js + shadcn/ui | Vue + Nuxt | Smaller ecosystem, fewer dashboard component libraries |
| Frontend | Next.js + shadcn/ui | Vite + React SPA | Loses SSR, file routing, API routes BFF pattern |
| Task Queue | Celery + Redis | Dramatiq | Smaller ecosystem, less scheduling support |
| Broker | Redis | RabbitMQ | Overkill for 1-5 clients; Redis serves double duty as cache |
| PDF | WeasyPrint | ReportLab | Programmatic layout is slow to iterate vs HTML/CSS |
| PDF | WeasyPrint | Puppeteer | Requires Node.js runtime, heavier |
| Hosting | Railway + Vercel | AWS (EC2) | Operational complexity too high for 2-person team |
| Hosting | Railway + Vercel | Render | Free tier sleeps; monitoring must be 24/7 |
| Hosting | Railway + Vercel | DigitalOcean | More manual setup than Railway; similar cost |
| Auth | NextAuth + JWT | Clerk/Auth0 | Paid services for 2 users is wasteful |
| Email | Resend | SendGrid | Resend has simpler API, better free tier for low volume |
| IP Blacklist | DNSBL + AbuseIPDB | VirusTotal API | VirusTotal free tier is only 4 lookups/min; too restrictive |

---

## Installation

```bash
# Backend - Core
pip install fastapi uvicorn[standard] pydantic[email] sqlalchemy[asyncio] asyncpg alembic

# Backend - Task Queue
pip install celery[redis] redis flower

# Backend - Security Monitoring
pip install httpx cryptography python-whois dnspython python-nmap python-owasp-zap-v2.4

# Backend - Email & PDF
pip install fastapi-mail weasyprint jinja2

# Backend - Auth
pip install python-jose[cryptography] passlib[bcrypt]

# Backend - Observability
pip install sentry-sdk[fastapi] structlog

# Backend - Dev Tools
pip install ruff mypy pytest pytest-asyncio pytest-cov pre-commit

# Frontend
npx create-next-app@latest frontend --typescript --tailwind --eslint --app --src-dir
cd frontend
npx shadcn@latest init
npm install @tanstack/react-query recharts next-auth
```

---

## Version Confidence Note

All version numbers are based on training data through May 2025. Before installing, verify latest versions:
- Run `pip index versions <package>` for Python packages
- Check npmjs.com for JavaScript packages
- Versions marked with `~` indicate approximate; install latest stable in that major version

---

## Sources

- Training data (knowledge cutoff May 2025) -- MEDIUM confidence on exact versions
- FastAPI, Celery, SQLAlchemy, Next.js are all well-established choices with HIGH confidence on suitability
- NVD API v2.0: https://nvd.nist.gov/developers/vulnerabilities
- OSV.dev: https://osv.dev/
- AbuseIPDB: https://www.abuseipdb.com/api
- Shodan API: https://developer.shodan.io/api
- Spamhaus DNSBL: https://www.spamhaus.org/dnsbl/
