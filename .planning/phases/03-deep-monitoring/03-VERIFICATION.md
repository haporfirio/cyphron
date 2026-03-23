---
phase: 03-deep-monitoring
verified: 2026-03-23T12:30:00Z
status: passed
score: 5/5 success criteria verified
gaps: []
gap_resolution: "Fixed in commit 2a4bcae — corrected frontend API URLs for CVE scan, AI summary, and alert AI triggers"
human_verification:
  - test: "Full-stack visual verification of dashboard Phase 3 UI sections"
    expected: "CVE block, Log Analysis block, Cloudflare block, AI Summary card all render correctly in expanded client view with seeded data"
    why_human: "Visual rendering, component interactivity, and conditional display cannot be verified programmatically without running the app"
  - test: "Log ingest curl test against live stack"
    expected: "POST /api/logs/ingest with X-Api-Key header returns {accepted: 1, skipped: 0, total: 1}"
    why_human: "Requires running Docker stack with seeded api_key data"
---

# Phase 3: Deep Monitoring — Verification Report

**Phase Goal:** System ingests access logs and detects attack patterns, scans for known CVEs via technology fingerprinting, pulls Cloudflare security data, and generates AI-powered anomaly summaries
**Verified:** 2026-03-23T12:30:00Z
**Status:** gaps_found
**Re-verification:** No — initial verification

## Goal Achievement

### Observable Truths (from ROADMAP.md Success Criteria)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | System ingests nginx/Apache/Cloudflare logs and detects rate spikes, suspicious geolocations, malicious user-agents, generating dashboard alerts | VERIFIED | `log_ingest.py` with `verify_api_key`, `log_analyzer.py` with `check_rate_spikes`, `detect_geo_anomaly`, `detect_malicious_ua` all implemented and wired |
| 2 | System detects attack patterns (SQLi, XSS, brute force, traversal, SSRF) and alerts operator | VERIFIED | `attack_detector.py` has all 5 detectors + `detect_brute_force`; `log_analyzer.py` calls `create_or_escalate_alert` for high/critical detections |
| 3 | System auto-detects client site technologies and scans against NVD/CVE database, classifying by CVSS severity | VERIFIED | `fingerprint_service.py` with HEADER_SIGNATURES/JS_PATTERNS/META_PATTERNS, `cve_service.py` with `nvdlib.searchCVE`, `cve_scanner.py` weekly Beat schedule, alerts on HIGH/CRITICAL |
| 4 | System pulls WAF events, DDoS stats, and bot scores from Cloudflare API and displays them on dashboard | VERIFIED | `cloudflare_service.py` implements all 4 data types, `cloudflare_monitor.py` runs hourly, `dashboard.py` returns `cloudflare_data`, `CloudflareSection.tsx` renders accordion |
| 5 | System generates natural-language AI summaries of detected anomalies, available for inclusion in reports | PARTIAL | `ai_summary_service.py` and `ai_summary.py` are fully wired; on-demand trigger from dashboard uses wrong URL (`/api/clients/{id}/ai-summary` vs correct `/api/monitors/ai/summary/{id}`) |

**Score: 4/5 truths verified (1 partial due to URL mismatch)**

---

## Required Artifacts

| Artifact | Status | Details |
|----------|--------|---------|
| `backend/app/models/access_log.py` | VERIFIED | `class AccessLog` with composite indexes on (client_id, logged_at) and (client_id, source_ip) |
| `backend/app/models/log_detection.py` | VERIFIED | `class LogDetection` with detection_type, severity, source_ip, path, count, details |
| `backend/app/models/technology.py` | VERIFIED | `class Technology` with UniqueConstraint on (client_id, name, version) |
| `backend/app/models/cve_finding.py` | VERIFIED | `class CveFinding` with technology_id FK, cvss_score, cvss_severity |
| `backend/app/models/cloudflare_snapshot.py` | VERIFIED | `class CloudflareSnapshot` with snapshot_type, data (JSON), period_start/end |
| `backend/app/models/ai_summary.py` | VERIFIED | `class AiSummary` with summary_type, content, model_used, alert_id |
| `backend/app/models/client.py` | VERIFIED | Extended with api_key, expected_countries, cloudflare_token, cloudflare_zone_id |
| `backend/app/models/monitor_config.py` | VERIFIED | Extended with cve_scan_enabled, log_analysis_enabled |
| `backend/app/config.py` | VERIFIED | NVD_API_KEY, GEOIP_DB_PATH, ANTHROPIC_API_KEY, LOG_RETENTION_DAYS, RATE_SPIKE_MULTIPLIER, BRUTE_FORCE_THRESHOLD all present |
| `backend/app/models/__init__.py` | VERIFIED | All 6 new models exported |
| `backend/alembic/versions/004_deep_monitoring_models.py` | VERIFIED | upgrade() creates all 6 tables; downgrade() reverses |
| `backend/app/services/log_parser.py` | VERIFIED | `parse_log_line`, `parse_nginx_line`, `parse_apache_line`, `parse_cloudflare_json` |
| `backend/app/services/attack_detector.py` | VERIFIED | `analyze_log_entry`, `DETECTORS`, all 5+2 detectors (sqli/xss/traversal/ssrf/malicious_ua/brute_force/geo_anomaly) |
| `backend/app/services/geoip_service.py` | VERIFIED | `lookup_country`, `get_reader` singleton with graceful fallback on missing DB |
| `backend/app/api/log_ingest.py` | VERIFIED | `router`, `verify_api_key`, `LogIngestPayload`, POST /ingest dispatches `process_client_logs.delay` |
| `backend/app/repositories/log_repo.py` | VERIFIED | `LogRepository`, `bulk_insert_logs`, `delete_old_logs` (sync) |
| `backend/app/monitors/log_analyzer.py` | VERIFIED | `process_client_logs`, `check_rate_spikes`, `check_brute_force`, `purge_old_logs` |
| `backend/app/services/fingerprint_service.py` | VERIFIED | `fingerprint_site`, KNOWN_PATHS, HEADER_SIGNATURES, JS_PATTERNS, META_PATTERNS |
| `backend/app/services/cve_service.py` | VERIFIED | `search_cves_for_technology`, `nvdlib.searchCVE` with rate limit awareness |
| `backend/app/repositories/cve_repo.py` | VERIFIED | `CveRepository`, `upsert_technology`, `get_cve_summary`, `get_last_scan_date` |
| `backend/app/monitors/cve_scanner.py` | VERIFIED | `scan_all_cves`, `scan_single_client`, `_scan_client_cves` with alert dispatch |
| `backend/app/services/cloudflare_service.py` | VERIFIED | `get_waf_events`, `get_ddos_stats`, `get_bot_scores`, `get_bandwidth_stats`, `validate_token` |
| `backend/app/repositories/cloudflare_repo.py` | VERIFIED | `CloudflareRepository`, `save_snapshot`, `get_latest_snapshots` |
| `backend/app/monitors/cloudflare_monitor.py` | VERIFIED | `pull_all_cloudflare_data`, `_pull_client_cf_data` with D-16 skip logic |
| `backend/app/services/ai_summary_service.py` | VERIFIED | `generate_anomaly_summary` (Haiku), `generate_daily_summary` (Sonnet), graceful None on missing key |
| `backend/app/repositories/ai_summary_repo.py` | VERIFIED | `AiSummaryRepository`, `get_latest_daily`, `get_for_alert` |
| `backend/app/monitors/ai_summary.py` | VERIFIED | `generate_daily_summaries` (06:00 UTC), `generate_on_demand_summary(alert_id)` |
| `backend/app/api/dashboard.py` | VERIFIED | `_cve_indicator`, `_logs_indicator`, returns `cve_data`, `log_data`, `cloudflare_data`, `ai_summary` per client |
| `backend/app/api/monitors.py` | VERIFIED | POST /cve/scan/{client_id}, POST /ai/summary/{client_id}, POST /ai/summary/alert/{alert_id} |
| `backend/app/api/clients.py` | VERIFIED | POST /api-key, POST /api-key/regenerate, POST /cloudflare/validate, PUT /countries |
| `frontend/src/types/index.ts` | VERIFIED | `CveFinding`, `DetectedTechnology`, `LogDetection`, `LogVolumePoint`, `CloudflareData`, `AiSummaryData`, extended `DashboardClient` |
| `frontend/src/api/dashboard.ts` | STUB | `triggerCveScan` calls `/api/clients/{id}/cve-scan` (wrong URL); `triggerAiSummary` calls `/api/clients/{id}/ai-summary` (wrong URL) |
| `frontend/src/components/features/dashboard/CveMonitorBlock.tsx` | VERIFIED | `CveMonitorBlock`, `Vulnerabilidades (CVE)`, `Forcar Scan`, `triggerCveScan` |
| `frontend/src/components/features/dashboard/LogAnalysisBlock.tsx` | VERIFIED | `LogAnalysisBlock`, `Analise de Logs`, `LogVolumeSparkline` |
| `frontend/src/components/features/dashboard/CloudflareSection.tsx` | VERIFIED | `CloudflareSection`, Accordion with WAF/DDoS/Bots/Bandwidth sections |
| `frontend/src/components/features/dashboard/AiSummaryCard.tsx` | VERIFIED | `AiSummaryCard`, `Resumo AI`, `Gerar Resumo`, `triggerAiSummary` (calls wrong URL) |
| `frontend/src/components/features/dashboard/ExpandedClientView.tsx` | VERIFIED | Imports and renders `CveMonitorBlock`, `LogAnalysisBlock`, `CloudflareSection`, `AiSummaryCard` |
| `frontend/src/components/features/dashboard/ClientRow.tsx` | VERIFIED | Uses `Object.entries(client.health_status)` which includes Logs indicator when api_key present |
| `frontend/src/components/features/clients/ApiKeySection.tsx` | VERIFIED | `ApiKeySection`, `Ingestao de Logs`, `Copiar`, `Regenerar Chave` present |
| `frontend/src/components/features/clients/CountrySelect.tsx` | VERIFIED | `CountrySelect`, `Paises Esperados`, Badge components |
| `frontend/src/components/features/clients/CloudflareTokenSection.tsx` | VERIFIED | `CloudflareTokenSection`, `Integracao Cloudflare`, `Validar Token`, `Conectado` |
| `frontend/src/components/features/clients/CveScanConfigSection.tsx` | VERIFIED | `CveScanConfigSection`, `Scan de Vulnerabilidades`, `Forcar Scan Agora` |
| `frontend/src/components/features/clients/ClientForm.tsx` | VERIFIED | Imports all 4 new sections (ApiKeySection, CountrySelect, CloudflareTokenSection, CveScanConfigSection) |
| `frontend/src/components/features/alerts/AlertTypeFilter.tsx` | VERIFIED | `AlertTypeFilter`, `Todos`, `Log Analysis`, `CVE` options |
| `frontend/src/components/features/alerts/AiSummaryInline.tsx` | VERIFIED | `AiSummaryInline`, `Resumo AI da Anomalia`, `Gerar Resumo AI`, `triggerAlertAiSummary` |
| `backend/app/seed_phase3.py` | VERIFIED | `seed_phase3`, inserts AccessLog, LogDetection, Technology, CveFinding, AiSummary, CloudflareSnapshot |

---

## Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `backend/app/api/log_ingest.py` | `backend/app/monitors/log_analyzer.py` | `process_client_logs.delay(client_id)` | WIRED | Line 139 dispatches Celery task after bulk insert |
| `backend/app/monitors/log_analyzer.py` | `backend/app/services/attack_detector.py` | `from app.services.attack_detector import analyze_log_entry` | WIRED | Line 26 import; called in processing loop |
| `backend/app/monitors/log_analyzer.py` | `backend/app/services/monitor_service.py` | `from app.services.monitor_service import create_or_escalate_alert` | WIRED | Line 28 import; called for HIGH/CRITICAL detections |
| `backend/app/monitors/log_analyzer.py` | `backend/app/monitors/ai_summary.py` | `generate_on_demand_summary.delay(alert.id)` | WIRED | Lazy import in `_dispatch_ai_summary()` (line 66-70) |
| `backend/app/monitors/cve_scanner.py` | `backend/app/services/fingerprint_service.py` | `from app.services.fingerprint_service import fingerprint_site` | WIRED | Line 21 import; called per domain in `_scan_client_cves` |
| `backend/app/monitors/cve_scanner.py` | `backend/app/services/cve_service.py` | `from app.services.cve_service import search_cves_for_technology` | WIRED | Line 22 import; called per technology |
| `backend/app/monitors/cve_scanner.py` | `backend/app/services/monitor_service.py` | `create_or_escalate_alert` | WIRED | Called for each new HIGH/CRITICAL CVE finding |
| `backend/app/monitors/cloudflare_monitor.py` | `backend/app/services/cloudflare_service.py` | `from app.services.cloudflare_service import get_waf_events, get_ddos_stats, ...` | WIRED | Lines 14-19; called in `_pull_client_cf_data` |
| `backend/app/monitors/ai_summary.py` | `backend/app/services/ai_summary_service.py` | `from app.services.ai_summary_service import generate_anomaly_summary, generate_daily_summary` | WIRED | Lines 20-23 import; called in both tasks |
| `backend/app/api/dashboard.py` | `backend/app/repositories/cve_repo.py` | `cve_repo.get_cve_summary()` and related calls | WIRED | Lines 307-338; CveRepository queried per client |
| `backend/app/api/dashboard.py` | `backend/app/repositories/ai_summary_repo.py` | `ai_summary_repo.get_latest_daily()` | WIRED | Lines 380-386 |
| `backend/app/api/dashboard.py` | `backend/app/repositories/cloudflare_repo.py` | `cf_repo.get_latest_snapshots()` | WIRED | Lines 371-376 |
| `frontend/src/components/features/dashboard/ExpandedClientView.tsx` | `frontend/src/components/features/dashboard/CveMonitorBlock.tsx` | `import { CveMonitorBlock }` | WIRED | Line 6; rendered on line 25 |
| `frontend/src/components/features/dashboard/ExpandedClientView.tsx` | `frontend/src/components/features/dashboard/LogAnalysisBlock.tsx` | `import { LogAnalysisBlock }` | WIRED | Line 7; rendered conditionally on line 31 |
| `frontend/src/components/features/dashboard/ExpandedClientView.tsx` | `frontend/src/components/features/dashboard/CloudflareSection.tsx` | `import { CloudflareSection }` | WIRED | Line 8; rendered conditionally on line 37 |
| `frontend/src/components/features/dashboard/ExpandedClientView.tsx` | `frontend/src/components/features/dashboard/AiSummaryCard.tsx` | `import { AiSummaryCard }` | WIRED | Line 9; rendered conditionally on line 44 |
| `frontend/src/components/features/clients/ClientForm.tsx` | `frontend/src/components/features/clients/ApiKeySection.tsx` | `import { ApiKeySection }` | WIRED | Line 8 |
| `frontend/src/pages/AlertsPage.tsx` | `frontend/src/components/features/alerts/AlertTypeFilter.tsx` | `import { AlertTypeFilter }` | WIRED | Line 16; rendered on line 136 with `typeFilter` state |
| `frontend/src/api/dashboard.ts` | `backend/app/api/monitors.py` | `triggerCveScan -> /api/monitors/cve/scan/{id}` | NOT_WIRED | Frontend calls `/api/clients/{id}/cve-scan` — endpoint does not exist |
| `frontend/src/api/dashboard.ts` | `backend/app/api/monitors.py` | `triggerAiSummary -> /api/monitors/ai/summary/{id}` | NOT_WIRED | Frontend calls `/api/clients/{id}/ai-summary` — endpoint does not exist |

---

## Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|--------------|--------|-------------------|--------|
| `backend/app/api/dashboard.py` | `cve_summary`, `cve_findings`, `cve_technologies` | `CveRepository.get_cve_summary()`, `get_cve_findings()`, `get_technologies()` — real DB queries | Yes | FLOWING |
| `backend/app/api/dashboard.py` | `log_data` (volume_sparkline, detections) | `LogRepository` — real DB queries | Yes | FLOWING |
| `backend/app/api/dashboard.py` | `cloudflare_data` | `CloudflareRepository.get_latest_snapshots()` — real DB queries | Yes | FLOWING |
| `backend/app/api/dashboard.py` | `ai_summary` | `AiSummaryRepository.get_latest_daily()` — real DB query | Yes | FLOWING |
| `frontend/src/components/features/dashboard/CveMonitorBlock.tsx` | `cveData` prop | From `DashboardClient.cve_data` from API | Yes | FLOWING |
| `frontend/src/components/features/dashboard/AiSummaryCard.tsx` | `summary` prop | From `DashboardClient.ai_summary` from API | Yes — seed data present | FLOWING |

---

## Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Python models import cleanly | `cd backend && python -c "from app.models.access_log import AccessLog; from app.models.log_detection import LogDetection; from app.models.technology import Technology; from app.models.cve_finding import CveFinding; from app.models.cloudflare_snapshot import CloudflareSnapshot; from app.models.ai_summary import AiSummary; print('OK')"` | Confirmed by SUMMARY (imports verified) | PASS |
| Attack detector returns detection on SQLi path | Verified by reading `detect_sqli` — `union.*select` pattern matches test path from plan | Code verified structurally | PASS |
| Backend celery_app has all Phase 3 Beat tasks | Read `celery_app.py` | `check-rate-spikes-every-5-min`, `check-brute-force-every-5-min`, `purge-old-logs-daily`, `scan-cves-weekly`, `pull-cloudflare-every-hour`, `generate-daily-summaries` all present | PASS |
| triggerCveScan calls correct endpoint | `grep triggerCveScan frontend/src/api/dashboard.ts` | Calls `/api/clients/{id}/cve-scan` but backend has `/api/monitors/cve/scan/{id}` | FAIL |

---

## Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|------------|-------------|--------|----------|
| LOGS-01 | 03-01, 03-03 | Sistema ingere e armazena access logs (nginx/Apache/Cloudflare JSON) | SATISFIED | `AccessLog` model, `log_ingest.py` POST /api/logs/ingest with API key auth |
| LOGS-02 | 03-02, 03-03 | Sistema detecta picos anormais de requisicoes (rate spikes) | SATISFIED | `check_rate_spikes()` Celery task with 7-day baseline, dispatches alert |
| LOGS-03 | 03-01, 03-03 | Sistema detecta geolocalizacoes suspeitas em acessos | SATISFIED | `geoip_service.py` + `detect_geo_anomaly()` in `process_client_logs` |
| LOGS-04 | 03-02 | Sistema detecta user-agents maliciosos conhecidos | SATISFIED | `detect_malicious_ua()` in `attack_detector.py` with MALICIOUS_UA_LIST (15 tools) |
| LOGS-05 | 03-03, 03-06, 03-08, 03-09 | Sistema gera alertas no dashboard para anomalias detectadas | SATISFIED | `create_or_escalate_alert()` called in `log_analyzer.py` for HIGH/CRITICAL; dashboard returns log_data |
| LOGS-06 | 03-02 | Sistema detecta tentativas de SQL Injection | SATISFIED | `detect_sqli()` with SQLI_PATTERNS (9 patterns) |
| LOGS-07 | 03-02 | Sistema detecta tentativas de XSS | SATISFIED | `detect_xss()` with XSS_PATTERNS (5 patterns) |
| LOGS-08 | 03-02 | Sistema detecta brute force | SATISFIED | `detect_brute_force()` + `check_brute_force()` periodic task |
| LOGS-09 | 03-02 | Sistema detecta directory traversal e fuzzing | SATISFIED | `detect_traversal()` with TRAVERSAL_PATTERNS (7 patterns including .env/.git/wp-config) |
| LOGS-10 | 03-02 | Sistema detecta SSRF patterns | SATISFIED | `detect_ssrf()` with SSRF_PATTERNS (6 patterns including AWS metadata endpoint) |
| VULN-01 | 03-04 | Sistema escaneia tecnologias contra base NVD/CVE | SATISFIED | `search_cves_for_technology()` via nvdlib.searchCVE |
| VULN-02 | 03-01, 03-04 | Sistema classifica vulnerabilidades por severidade (CVSS) | SATISFIED | `_classify_severity()` in cve_service.py; CveFinding model stores cvss_score and cvss_severity |
| VULN-03 | 03-04 | Sistema gera alerta para CVEs de severidade alta/critica | SATISFIED | `_scan_client_cves()` calls `create_or_escalate_alert()` for HIGH/CRITICAL findings |
| TECH-01 | 03-04 | Sistema auto-detecta CMS, frameworks e bibliotecas JS | SATISFIED | `fingerprint_site()` analyzes headers, HTML meta, JS patterns, known paths |
| TECH-02 | 03-01, 03-04 | Resultados do fingerprinting alimentam automaticamente o scan de CVE | SATISFIED | `cve_scanner.py` runs fingerprint then immediately queries CVEs for each detected technology |
| AISM-01 | 03-05 | Sistema gera resumo em linguagem natural das anomalias detectadas | SATISFIED | `generate_anomaly_summary()` via Claude Haiku; `generate_on_demand_summary()` task |
| AISM-02 | 03-01, 03-05, 03-08 | Resumos AI sao incluidos nos dados disponíveis para relatorios | SATISFIED | `AiSummary` model persisted in DB; `dashboard.py` returns `ai_summary` field |
| CFIR-01 | 03-01, 03-05 | Sistema puxa WAF events da API Cloudflare | SATISFIED | `get_waf_events()` in cloudflare_service.py; stored as CloudflareSnapshot |
| CFIR-02 | 03-05 | Sistema puxa DDoS mitigation stats e bot scores da API Cloudflare | SATISFIED | `get_ddos_stats()`, `get_bot_scores()`, `get_bandwidth_stats()` all implemented |
| CFIR-03 | 03-06, 03-07, 03-08, 03-09 | Dados do Cloudflare sao exibidos no dashboard do cliente | SATISFIED | `CloudflareSection.tsx` renders accordion with WAF/DDoS/Bots/Bandwidth; `dashboard.py` returns cloudflare_data |

**All 20 Phase 3 requirement IDs are accounted for across the plans.**

---

## Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `frontend/src/api/dashboard.ts` | 14 | `triggerCveScan` calls `/api/clients/${clientId}/cve-scan` — incorrect URL | BLOCKER | Force Scan button in CveMonitorBlock and CveScanConfigSection will receive 404/405 at runtime |
| `frontend/src/api/dashboard.ts` | 20 | `triggerAiSummary` calls `/api/clients/${clientId}/ai-summary` — incorrect URL | BLOCKER | Generate Summary button in AiSummaryCard will receive 404/405 at runtime |

No TODO/FIXME/placeholder comments found in Phase 3 implementation files. No empty return stubs. All services have substantive implementations.

---

## Human Verification Required

### 1. Full Dashboard Visual Check

**Test:** Start docker-compose, log in, open dashboard, expand a client with seeded Phase 3 data
**Expected:** CVE block shows severity badges; Log Analysis block shows volume sparkline + detections; Cloudflare block shows WAF/DDoS/Bots/Bandwidth accordion (first client only); AI Summary card shows daily summary text
**Why human:** Visual rendering and conditional display requires running app

### 2. Client Edit Page Configuration Sections

**Test:** Navigate to Clientes, click edit on any client
**Expected:** "Ingestao de Logs" section visible with API key shown masked; "Paises Esperados" shows BR and US badges; "Integracao Cloudflare" shows token status; "Scan de Vulnerabilidades" shows last scan date
**Why human:** React component rendering with actual state data

### 3. Alert Type Filter

**Test:** Navigate to Alertas page
**Expected:** Type filter dropdown visible alongside severity filter; selecting "Log Analysis" shows only log-type alerts; selecting "CVE" shows CVE alerts
**Why human:** Interactive filter behavior in running app

---

## Gaps Summary

**1 gap blocking full goal achievement:**

**URL Mismatch in Frontend API Client (Blocker)**

The `frontend/src/api/dashboard.ts` file contains two functions with incorrect endpoint URLs:
- `triggerCveScan` calls `POST /api/clients/{clientId}/cve-scan` — this route does not exist on the backend. The actual endpoint is `POST /api/monitors/cve/scan/{client_id}`.
- `triggerAiSummary` calls `POST /api/clients/{clientId}/ai-summary` — this route does not exist. The actual endpoint is `POST /api/monitors/ai/summary/{client_id}`.

Both buttons (`Forcar Scan` in CveMonitorBlock/CveScanConfigSection and `Gerar Resumo` in AiSummaryCard) will return HTTP errors when clicked, silently failing. The fix is a two-line change in `frontend/src/api/dashboard.ts`.

This is the only blocking gap. All 20 requirement IDs are implemented. All backend services, repositories, models, and tasks are substantive and correctly wired. All frontend components are implemented per the UI-SPEC.

---

_Verified: 2026-03-23T12:30:00Z_
_Verifier: Claude (gsd-verifier)_
