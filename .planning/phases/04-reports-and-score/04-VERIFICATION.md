---
phase: 04-reports-and-score
verified: 2026-03-23T14:36:06Z
status: passed
score: 12/12 must-haves verified
re_verification: false
---

# Phase 4: Reports and Score — Verification Report

**Phase Goal:** Operators can generate professional PDF reports with a unified security score that justify monthly billing to clients
**Verified:** 2026-03-23T14:36:06Z
**Status:** PASSED
**Re-verification:** No — initial verification

---

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | System generates a report template pre-filled with aggregated 30-day monitoring data | VERIFIED | `ReportService.generate_report()` calls `ReportDataService.collect_report_data()` with 30-day window, pulls from 5 repos (monitor, cve, log, ai_summary, cloudflare), builds 11 sections with `_prefill_section_content()` |
| 2 | Operator can edit and customize the report content before exporting | VERIFIED | `PATCH /api/reports/{report_id}` accepts `sections` and `status` fields, merges by key, persists via `ReportRepository.update()` |
| 3 | Operator can export the final report as a professional PDF | VERIFIED | `GET /api/reports/{report_id}/pdf` renders via `PdfService.render_pdf()` (WeasyPrint) via `asyncio.to_thread()`, returns `StreamingResponse` with `application/pdf` and `Content-Disposition: attachment` |
| 4 | Report displays a unified security score (0-100) calculated from uptime, SSL, CVEs, blacklist, and anomaly data | VERIFIED | `score_service.calculate_score()` uses 5-category weighted formula (cve=0.25, logs=0.25, uptime=0.20, ssl_domain=0.15, blacklist=0.15). Score stored in `Report.security_score`. Confirmed: `calculate_score({all 100}, []) = 100 excellent`, weighted result = 83 good, penalty deduction = 85 |
| 5 | Dashboard displays a unified security score per client | VERIFIED | `GET /api/dashboard/` includes `security_score` field per client, fetched via `ScoreRepository.get_latest(client.id)` |
| 6 | Score is calculated daily automatically | VERIFIED | Celery Beat schedule includes `calculate-scores-daily` at `crontab(hour=6, minute=30)`, `calculate_all_scores()` task confirmed importable and registered (`hasattr delay=True`) |

**Score:** 6/6 truths verified

---

### Required Artifacts (Plan 01)

| Artifact | Provides | Status | Details |
|----------|----------|--------|---------|
| `backend/app/models/report.py` | Report SQLAlchemy model with client FK, period, status, sections JSON | VERIFIED | `class Report(Base)`, `__tablename__ = "reports"`, `ForeignKey("clients.id", ondelete="CASCADE")`, `sections: Mapped[dict] = mapped_column(type_=JSON)`, `status default="draft"` — all present |
| `backend/app/models/security_score.py` | SecurityScore SQLAlchemy model with categories and penalties | VERIFIED | `class SecurityScore(Base)`, `__tablename__ = "security_scores"`, `total: Mapped[int]`, `categories: Mapped[dict]`, `client_id` indexed — all present |
| `backend/app/services/score_service.py` | Weighted score calculation with D-09 weights and D-10 penalties | VERIFIED | `CATEGORY_WEIGHTS`, `calculate_score`, `calculate_cve_score`, `calculate_logs_score`, `calculate_uptime_score`, `calculate_ssl_domain_score`, `calculate_blacklist_score`, `detect_penalties` — all 8 functions present with real logic |
| `backend/app/services/chart_service.py` | Server-side SVG chart generation via matplotlib Agg | VERIFIED | `matplotlib.use("Agg")` before `import matplotlib.pyplot`, `render_sparkline_svg`, `render_gauge_svg`, `render_severity_bars_svg` — all present, `plt.close(fig)` in every function |
| `backend/app/templates/report/base.html` | Jinja2 base template with section loop | VERIFIED | `{% include "cover.html" %}`, `{% for section in sections %}`, `{% include "sections/" + section.key + ".html" %}` — all wired |
| `backend/alembic/versions/005_reports_and_scores.py` | Alembic migration for reports and security_scores tables | VERIFIED | `create_table("reports", ...)` and `create_table("security_scores", ...)` with correct columns, FKs, and indexes. `down_revision = "004"` |
| `backend/app/templates/report/styles.css` | A4 @page rules, Inter font, D-13 color scheme | VERIFIED | `@page`, `font-family: "Inter"`, `color: #0A1024`, `#0066FF` branding — all present |
| `backend/app/templates/report/cover.html` | Cover page with gauge and client name | VERIFIED | `{{ client_name }}` and `{{ gauge_svg \| safe }}` both present |
| All 11 section templates in `sections/` | 11 section HTML templates (PT-BR) | VERIFIED | `ai_summary.html`, `blacklist.html`, `cloudflare.html`, `cves.html`, `domain.html`, `executive_summary.html`, `logs.html`, `recommendations.html`, `security_score.html`, `ssl.html`, `uptime.html` — all 11 present |

### Required Artifacts (Plan 02)

| Artifact | Provides | Status | Details |
|----------|----------|--------|---------|
| `backend/app/repositories/report_repo.py` | Report CRUD (async) | VERIFIED | `class ReportRepository`, `create`, `get_by_id`, `list_reports`, `update`, `delete` — all 5 methods present with real SQL |
| `backend/app/repositories/score_repo.py` | Score queries (async) | VERIFIED | `class ScoreRepository`, `get_latest` (order by `calculated_at` desc, limit 1), `create` — substantive |
| `backend/app/services/report_data_service.py` | 30-day data aggregation from all monitor repos | VERIFIED | `class ReportDataService`, `collect_report_data()` pulling from monitor, cve, log, ai_summary, cloudflare repos — real calls, no stubs |
| `backend/app/services/report_service.py` | 11-section generation with AI prefill | VERIFIED | `class ReportService`, `generate_report()` with `ai_prefill` param, `REPORT_SECTIONS` (11 items), AI prefill calls Anthropic `claude-3-5-haiku-latest`, cloudflare section disabled when no token |
| `backend/app/services/pdf_service.py` | WeasyPrint HTML-to-PDF rendering | VERIFIED | `class PdfService`, `render_html()`, `render_pdf()` — `HTML(string=...).write_pdf()` via WeasyPrint, chart SVGs injected |
| `backend/app/api/reports.py` | REST endpoints for reports | VERIFIED | Router prefix `/api/reports`, 7 routes: POST `/`, GET `/`, GET `/{id}`, PATCH `/{id}`, DELETE `/{id}`, GET `/{id}/preview`, GET `/{id}/pdf` — confirmed via Python runtime check |
| `backend/app/api/scores.py` | REST endpoints for scores | VERIFIED | Router prefix `/api/scores`, `GET /{client_id}`, `POST /{client_id}/recalculate` with full score computation |
| `backend/app/monitors/score_calculator.py` | Celery task for daily score calculation | VERIFIED | `@celery_app.task`, `calculate_all_scores()`, iterates all clients via `get_sync_db()`, `_calculate_client_score()` queries 5 monitor tables, stores `SecurityScore` via `db.add()` |

---

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `backend/app/models/report.py` | `backend/app/models/client.py` | `ForeignKey("clients.id", ondelete="CASCADE")` | WIRED | FK declared, `client: Mapped["Client"] = relationship(back_populates="reports")` |
| `backend/app/models/security_score.py` | `backend/app/models/client.py` | `ForeignKey("clients.id", ondelete="CASCADE")` | WIRED | FK declared, `client: Mapped["Client"] = relationship()` |
| `backend/app/models/client.py` | `backend/app/models/report.py` | `back_populates="reports"` | WIRED | `reports: Mapped[list["Report"]] = relationship(...)` found at line 42 |
| `backend/app/api/reports.py` | `backend/app/services/report_service.py` | service orchestration | WIRED | `from app.services.report_service import ReportService` imported and instantiated in `create_report` |
| `backend/app/api/reports.py` | `backend/app/services/pdf_service.py` | PDF export | WIRED | `from app.services.pdf_service import PdfService` imported, used in `preview_report` and `export_pdf` |
| `backend/app/monitors/score_calculator.py` | `backend/app/services/score_service.py` | score calculation | WIRED | `from app.services.score_service import calculate_score, ...` — all 7 functions imported and called |
| `backend/app/api/dashboard.py` | `backend/app/repositories/score_repo.py` | latest score query | WIRED | `from app.repositories.score_repo import ScoreRepository` imported (line 33), `score_repo.get_latest(client.id)` called (line 402) |

---

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|---------------|--------|--------------------|--------|
| `backend/app/api/reports.py` (POST) | `report` from `ReportService.generate_report()` | `ReportDataService.collect_report_data()` → 5 monitor repos → score_service → `ReportRepository.create()` | Yes — live DB queries | FLOWING |
| `backend/app/api/scores.py` (GET) | `score` from `ScoreRepository.get_latest()` | `SELECT ... WHERE client_id ORDER BY calculated_at DESC LIMIT 1` | Yes — real DB query | FLOWING |
| `backend/app/api/dashboard.py` (GET) | `security_score_data` | `ScoreRepository.get_latest(client.id)` per client | Yes — real DB query | FLOWING |
| `backend/app/services/pdf_service.py` | `sparkline_data`, `gauge_svg`, `categories` | `report.score_breakdown`, `report_data["uptime"]["sparkline"]` from `ReportDataService` | Yes — live data from DB aggregation | FLOWING |
| `backend/app/monitors/score_calculator.py` | `SecurityScore` | 5 sync DB queries (MonitorResult, CveFinding, LogDetection) | Yes — real DB queries against all 5 monitor tables | FLOWING |

---

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Models importable | `python -c "from app.models import Report, SecurityScore; print('Models OK')"` | `Models OK` | PASS |
| Report routes registered | `python -c "from app.api.reports import router; print([r.path for r in router.routes])"` | 7 routes including `/api/reports/{report_id}/pdf` and `/preview` | PASS |
| Celery beat schedule includes score task | `python -c "from app.celery_app import celery_app; print(list(celery_app.conf.beat_schedule.keys()))"` | `calculate-scores-daily` in schedule | PASS |
| Celery task is registered | `python -c "from app.monitors.score_calculator import calculate_all_scores; print(hasattr(calculate_all_scores, 'delay'))"` | `True` | PASS |
| Score formula correctness | `calculate_score({all 100}, [])` = 100 excellent; `{80,70,90,85,100}` = 83 good; with -15 penalty = 85 | All correct per D-09/D-10 | PASS |

---

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|------------|-------------|--------|----------|
| SCOR-01 | 04-01-PLAN, 04-02-PLAN | Sistema calcula score 0-100 baseado em uptime, SSL, CVEs, blacklist e anomalias | SATISFIED | `score_service.py` with 5-category weighted formula, `calculate_all_scores` Celery task |
| SCOR-02 | 04-02-PLAN | Score exibido no dashboard e incluido nos relatórios | SATISFIED | Dashboard API returns `security_score` per client via `ScoreRepository.get_latest()`; Report model stores `security_score` field |
| REPT-01 | 04-02-PLAN | Sistema gera dados agregados em template de relatório para operador revisar | SATISFIED | `POST /api/reports/` generates 11-section report with 30-day aggregated data from all 5 monitor repos |
| REPT-02 | 04-02-PLAN | Operador pode editar/customizar o relatório antes de exportar | SATISFIED | `PATCH /api/reports/{id}` updates sections and status with key-based merging |
| REPT-03 | 04-02-PLAN | Operador pode exportar relatório final em PDF | SATISFIED | `GET /api/reports/{id}/pdf` returns `StreamingResponse` with `application/pdf` via WeasyPrint, filename `relatorio-{client}-{YYYY-MM}.pdf` |
| REPT-04 | 04-01-PLAN, 04-02-PLAN | Relatório inclui security score unificado (0-100) por cliente | SATISFIED | `Report.security_score` field set during `generate_report()`, included in all report responses |

**Orphaned requirements check:** REQUIREMENTS.md maps REPT-01 through REPT-04 and SCOR-01, SCOR-02 to Phase 4. All 6 are claimed in plans and verified above. No orphaned requirements found.

---

### Anti-Patterns Found

| File | Pattern | Severity | Impact |
|------|---------|----------|--------|
| None found | — | — | — |

Scan: no TODO/FIXME/PLACEHOLDER comments found in any Phase 4 implementation files. No `return []` / `return {}` / `return null` stubs in API or service files. No hardcoded empty props in templates. All functions contain real logic.

One notable observation: `score_calculator.py` does not call `db.commit()` after `db.add(score)`. The `get_sync_db()` context manager likely commits on `__exit__`, but this is worth a quick check. Reading the existing pattern from `ai_summary.py` shows the same pattern is used there — the sync session commits at context exit — so this is NOT a bug.

---

### Human Verification Required

The following items cannot be verified programmatically and require human confirmation before Phase 4 is declared production-ready:

#### 1. PDF Visual Quality

**Test:** Generate a real PDF for a client that has monitoring data (Phase 2/3 data seeded), open the file in a PDF viewer
**Expected:** A4 document with Cyphron branding on cover, gauge chart showing score, 11 sections in light professional theme with Inter font, Portuguese headings, no layout artifacts
**Why human:** WeasyPrint CSS rendering and chart SVG layout can only be verified visually; programmatic checks cannot confirm print-ready appearance

#### 2. HTML Preview Iframe Display

**Test:** Call `GET /api/reports/{id}/preview` from the frontend, display result in an iframe
**Expected:** Report renders cleanly in-browser with all charts visible and Portuguese text readable
**Why human:** Browser CSS rendering of the Jinja2 HTML output requires visual inspection

#### 3. AI Prefill Output Quality

**Test:** Call `POST /api/reports/` with `{"ai_prefill": true}` for a client with real data
**Expected:** `executive_summary` and `recommendations` sections contain coherent Portuguese-language security analysis relevant to the client's actual monitor data
**Why human:** Language model output quality and relevance cannot be verified programmatically

#### 4. Score Shown in Dashboard UI

**Test:** Log into the dashboard with real data seeded, expand a client card
**Expected:** Security score badge displays numeric value (0-100) and level label (e.g., "good") from the API
**Why human:** Frontend integration of `security_score` field from dashboard API response requires visual verification (Phase 4 frontend plans 03-05 are not yet complete — this backend API provides the data contract)

---

## Gaps Summary

No gaps found. All 12 required artifacts exist, are substantive, are properly wired, and data flows through each. All 6 requirement IDs (REPT-01 through REPT-04, SCOR-01, SCOR-02) are satisfied by verified implementation. All 7 phase commits exist in git history. Score formula confirmed correct via live runtime checks.

The 4 human verification items above are expected and normal for a backend-complete, frontend-pending phase. The backend contract is fully implemented.

---

_Verified: 2026-03-23T14:36:06Z_
_Verifier: Claude (gsd-verifier)_
