# Milestones

## v1.0 MVP (Shipped: 2026-03-26)

**Phases completed:** 4 phases, 23 plans, 46 tasks

**Key accomplishments:**

- FastAPI + SQLAlchemy async backend with 6 ORM models, Alembic migration, React + Vite + shadcn/ui dark-theme frontend, and 13-test pytest infrastructure covering all Phase 1 requirements
- Complete REST API with cookie-based auth (login, logout, password reset with rate limiting), client CRUD with cascade delete, alert management with severity filtering and status transitions, and dashboard with placeholder health indicators -- all 13 integration tests passing
- React login flow with Portuguese UI-SPEC copy, Zustand auth state with session persistence, navbar with unread alert badge, protected route guard, and full API client layer covering all backend endpoints
- Dashboard with expandable client rows showing pending health indicators, Clients page with full CRUD and dynamic fields with GitHub-style delete confirmation, Alerts page with client tabs/severity filters/summary block and detail page with timeline/notes/resolve action
- Celery app with 4-task beat schedule, sync DB engine, 3 new ORM models, alert lifecycle service with dedup/escalation/auto-resolve/anti-flapping/Telegram dispatch, and 18 passing unit tests
- 4 Celery monitor tasks (uptime HTTP check, SSL cert expiry, domain WHOIS expiry, DNSBL blacklist) with per-client interval guards, threshold-based alerting, and 13 unit tests
- Live dashboard with Recharts sparkline, threshold-colored 2x2 monitor grid, per-client monitoring config, and Telegram settings page with navbar dropdown
- Seed data populating 480+ monitor results across 4 types, Docker Compose Celery worker/beat services, and operator-verified live dashboard with threshold-colored indicators
- Phase 3 seed data with 71+ log entries, 5 attack detections, 4 technologies, 3 CVEs, AI summaries, and Cloudflare snapshots per client — visually verified end-to-end
- Report/SecurityScore models, weighted score calculation (D-09/D-10), SVG chart service (matplotlib), and 11-section PDF template with Cyphron branding

---
