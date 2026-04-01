---
gsd_state_version: 1.0
milestone: v3.0
milestone_name: SaaS Self-Service
status: Defining requirements
stopped_at: null
last_updated: "2026-04-01T00:00:00.000Z"
progress:
  total_phases: 0
  completed_phases: 0
  total_plans: 0
  completed_plans: 0
---

# Project State

## Project Reference

See: .planning/PROJECT.md (updated 2026-04-01)

**Core value:** Cada empresa PME acessa seu proprio dashboard com analises de seguranca e sugestoes de remediacao da IA, sem precisar de time tecnico.
**Current focus:** Defining requirements for v3.0

## Current Position

Phase: Not started (defining requirements)
Plan: —
Status: Defining requirements
Last activity: 2026-04-01 — Milestone v3.0 started

## Performance Metrics

**Velocity:**

- Total plans completed: 4
- Average duration: 8.5min
- Total execution time: 0.57 hours

**By Phase:**

| Phase | Plans | Total | Avg/Plan |
|-------|-------|-------|----------|
| 01-foundation | 4 | 34min | 8.5min |

**Recent Trend:**

- Last 5 plans: 01-01 (13min), 01-02 (10min), 01-03 (5min), 01-04 (6min)
- Trend: improving

*Updated after each plan completion*
| Phase 02-01 P01 | 4min | 2 tasks | 13 files |
| Phase 02-03 P03 | 3min | 2 tasks | 12 files |
| Phase 02 P02 | 5min | 2 tasks | 5 files |
| Phase 02 P04 | 4min | 2 tasks | 17 files |
| Phase 02 P05 | 3min | 2 tasks | 4 files |
| Phase 03 P01 | 3min | 2 tasks | 12 files |
| Phase 03 P02 | 4min | 3 tasks | 6 files |
| Phase 03 P05 | 3min | 2 tasks | 9 files |
| Phase 03 P04 | 5min | 2 tasks | 7 files |
| Phase 03 P03 | 7min | 2 tasks | 8 files |
| Phase 03 P09 | 5min | 2 tasks | 16 files |
| Phase 03 P07 | 4min | 2 tasks | 10 files |
| Phase 03 P06 | 5min | 2 tasks | 12 files |
| Phase 04 P01 | 9min | 3 tasks | 26 files |
| Phase 04 P02 | 6min | 2 tasks | 13 files |
| Phase 04 P04 | 3min | 2 tasks | 5 files |
| Phase 04 P03 | 5min | 2 tasks | 4 files |
| Phase 07 P03 | 4min | 2 tasks | 3 files |
| Phase 08 P01 | 3min | 2 tasks | 5 files |
| Phase 08 P01 | 7min | 2 tasks | 5 files |
| Phase 08 P02 | 4min | 2 tasks | 6 files |
| Phase 08 P03 | 3min | 2 tasks | 6 files |
| Phase 08 P04 | 3min | 2 tasks | 5 files |
| Phase 08 P04 | 10min | 2 tasks | 6 files |

## Accumulated Context

### Decisions

Decisions are logged in PROJECT.md Key Decisions table.
Recent decisions affecting current work:

- [Roadmap]: 4 phases derived from 47 requirements (coarse granularity). Foundation -> Simple Monitors -> Deep Monitoring -> Reports.
- [Research]: Start with deterministic checks (SSL, uptime, blacklist) before probabilistic detection (log anomaly analysis). Alert fatigue is the primary product risk.
- [01-01]: Used >= version constraints for Python 3.14 compatibility (pinned versions lacked pre-built wheels)
- [01-01]: shadcn/ui v4 deprecated toast; using sonner component instead
- [01-01]: shadcn Nova preset with Geist font, overridden with Inter per UI-SPEC
- [Phase 01-02]: Shared limiter module (app/limiter.py) to avoid duplicate Limiter instances causing rate limit state desync
- [Phase 01-02]: Cookie secure flag conditional on BACKEND_URL for testability; auto-enabled in production HTTPS
- [Phase 01-02]: Timezone-naive UTC datetimes (datetime.now(UTC).replace(tzinfo=None)) for Python 3.14 compat and SQLite test DB
- [Phase 01-02]: Client schemas use nested DomainCreate/EndpointCreate objects (not flat strings) for future extensibility
- [Phase 01-03]: ApiError uses explicit field assignment (not constructor parameter property) due to erasableSyntaxOnly tsconfig flag
- [Phase 01-03]: Dashboard API client unwraps {clients: [...]} wrapper to return DashboardClient[] directly
- [Phase 01-03]: NavLink render function for Alertas item to conditionally show unread badge with active/inactive styling
- [Phase 01-04]: SeverityBadge created early (Task 1) since ExpandedClientView references it for recent alerts display
- [Phase 01-04]: AlertsPage uses forceMount on TabsContent to keep alert list rendered while tabs switch
- [Phase 01-04]: Auto-mark-as-read uses useRef guard to prevent double mutation in StrictMode
- [Phase 02-01]: Sync psycopg driver for Celery workers (convert asyncpg URL to psycopg at runtime)
- [Phase 02-01]: Beat fires at fastest interval, should_check_client() skips clients checked too recently (D-15)
- [Phase 02-01]: Lazy import of telegram_service in _dispatch_telegram (Plan 03 dependency)
- [Phase 02-01]: ESCALATION_MINUTES=10 for HIGH->CRITICAL, FLAPPING_THRESHOLD=3 in 10min window
- [Phase 02-03]: HealthIndicator aliased to MonitorHealthIndicator for Phase 1 backward compat
- [Phase 02-03]: CVE indicator hardcoded pending until Phase 3 vulnerability scanning
- [Phase 02]: Test assertions use helper function _get_store_result_status() to handle mixed positional/keyword arg patterns across monitor modules
- [Phase 02]: DNSBLIpChecker must be mocked in tests calling check_all_ips() directly due to asyncio.get_event_loop() in constructor
- [Phase 02-04]: Added Domain key to backend health_status -- _domain_indicator existed but was not wired into response
- [Phase 02-04]: MonitorConfigSection uses independent mutations, placed after form actions inside form element
- [Phase 02]: Visual verification confirmed all Phase 2 UI elements render correctly with live seeded data
- [Phase 03]: Composite indexes on access_logs (client_id+logged_at, client_id+source_ip) for efficient time-range and IP queries
- [Phase 03]: UniqueConstraint per client on technologies (name+version) and cve_findings (cve_id) to prevent duplicates
- [Phase 03]: Apache combined format uses same regex as nginx combined (identical format)
- [Phase 03]: GeoIP uses lazy singleton with _reader_initialized flag; GEOIP_DB_PATH defaults empty for graceful fallback
- [Phase 03]: Used httpx for CF GraphQL queries (SDK lacks GraphQL analytics wrapper)
- [Phase 03]: Sync httpx in fingerprint_service for Celery worker compatibility
- [Phase 03]: Sync DB upsert helpers in cve_scanner.py (not async repo) for Celery context
- [Phase 03]: Nginx/Apache logged_at strings parsed via strptime with timezone-naive UTC convention
- [Phase 03]: Detections aggregated by (type, source_ip) to reduce alert noise
- [Phase 03]: Lazy import of ai_summary module to avoid circular dependency with Plan 05
- [Phase 03]: Phase 3 types added to types/index.ts inline (Plan 06 not yet executed in worktree)
- [Phase 03]: API functions defined inline in components (endpoints not in shared api module yet)
- [Phase 03]: Alert type filter uses client-side filtering via ALERT_TYPE_CATEGORY_MAP
- [Phase 03]: Logs indicator returns None when client has no api_key (conditional display)
- [Phase 03]: Phase 3 API functions placed in existing frontend/src/api/ modules (not lib/api.ts) per project convention
- [Phase 04]: Weighted average uses round() for integer total (83.25 rounds to 83)
- [Phase 04]: matplotlib Agg backend with patches.Wedge for gauge arcs, plt.close(fig) for memory safety
- [Phase 04]: PDF template: base.html includes cover.html then loops sections; all text Portuguese per D-04
- [Phase 04]: ReportDataService instantiates all monitor repos internally for single-session coherence
- [Phase 04]: AI prefill uses claude-3-5-haiku-latest with 1000 max_tokens per section
- [Phase 04]: PDF generation via asyncio.to_thread() per RESEARCH Pitfall 6
- [Phase 04]: Score calculator follows ai_summary Celery pattern: get_sync_db, iterate clients
- [Phase 04]: Category bar color thresholds: >=90 green, >=70 blue, >=50 amber, <50 red per D-11
- [Phase 04]: SecurityScoreCard renders conditionally only when security_score is non-null (same pattern as cloudflare_data/ai_summary)
- [Phase 04-03]: Lazy _get_plt() helper returns (plt, patches, np) tuple for chart functions
- [Phase 04-03]: pdf_service chart imports moved into render_html() method body (not module-level)
- [Phase 04-03]: Sparkline strftime changed to '%Y-%m-%d %H:%M' with pre-filled 288 zero-count slots
- [Phase 07]: hasattr(Client, 'setup_status') runtime check for Phase 6 field absence in report_generator
- [Phase 07]: _run_async_email pattern: asyncio.run() with threading.Thread fallback for Celery-to-async bridge
- [Phase 08]: validate-endpoint placed before /{client_id} routes for correct FastAPI path matching order
- [Phase 08]: STATUS_STYLES map pattern for centralized status->label/className badge lookup
- [Phase 08]: validate-endpoint placed before /{client_id} routes for correct FastAPI path matching order
- [Phase 08]: Celery task_id dedup (alert-email-{client_id}) prevents duplicate email scheduling per incident window
- [Phase 08]: AI fallback to raw recommended_action ensures email always sends even without OpenRouter
- [Phase 08]: 30-minute cutoff for alert collection provides safety margin over 15-minute window
- [Phase 08]: STATUS_STYLES map pattern for centralized status->label/className lookup reusable across components
- [Phase 08]: Wizard sub-components use controlled props pattern (data + onChange) for consistent state management
- [Phase 08]: CF token validated post-creation since validateCfToken API requires client ID
- [Phase 08]: Both Adicionar Cliente buttons redirect to onboarding wizard; old create viewMode preserved as fallback
- [Phase 08]: Mock _dispatch_initial_scans for both create and activate (production calls both)
- [Phase 08]: AlertListResponse wraps alerts in .alerts field -- E2E tests access nested field
- [Phase 08]: patch.object on httpx.AsyncClient.get for endpoint validation tests (local import prevents module-level patching)
- [Phase 08]: _dispatch_initial_scans must be mocked for ALL POST /api/clients/ calls in tests (create and activate)

### Pending Todos

None yet.

### Blockers/Concerns

- Brazilian domain WHOIS (.com.br via Registro.br) has different format -- needs testing in Phase 2
- OWASP ZAP automation specifics need deeper research before Phase 3
- WeasyPrint system dependencies need Docker validation before Phase 4
- LGPD compliance for access log IP addresses needs legal basis and retention policy

## Session Continuity

Last session: 2026-03-27T19:24:14.345Z
Stopped at: Completed 08-04-PLAN.md
Resume file: None
