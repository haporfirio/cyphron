---
phase: 03-deep-monitoring
plan: 02
subsystem: backend-services
tags: [log-parsing, attack-detection, geoip, tdd, security]
dependency_graph:
  requires: []
  provides: [log-parser, attack-detector, geoip-service]
  affects: [log-analyzer-task, alert-pipeline]
tech_stack:
  added: [geoip2]
  patterns: [pure-functions, regex-detection-pipeline, singleton-reader, tdd]
key_files:
  created:
    - backend/app/services/log_parser.py
    - backend/app/services/attack_detector.py
    - backend/app/services/geoip_service.py
    - backend/tests/test_log_parser.py
    - backend/tests/test_attack_detector.py
  modified:
    - backend/app/config.py
decisions:
  - "Apache combined format uses same regex as nginx combined (identical format)"
  - "SSRF detector checks internal IP ranges in URL params only (not bare paths)"
  - "GeoIP uses lazy singleton with _reader_initialized flag to avoid re-trying failed loads"
  - "GEOIP_DB_PATH defaults empty — geo lookups gracefully disabled until configured"
metrics:
  duration: 4min
  completed: "2026-03-23T10:57:00Z"
  tasks_completed: 3
  tests_total: 44
  tests_passed: 44
---

# Phase 3 Plan 02: Log Parser + Attack Detection Pipeline Summary

Regex-based log parsing (nginx/Apache/Cloudflare) and OWASP-CRS-inspired attack detection pipeline with 7 detectors, all TDD with 44 passing tests and zero false positives on clean data.

## Task Execution

### Task 1 — RED: Failing Tests
- Created `test_log_parser.py` with 14 tests covering nginx, Apache, Cloudflare, and dispatch
- Created `test_attack_detector.py` with 30 tests covering SQLi, XSS, traversal, SSRF, malicious UA, brute force, geo anomaly, analyze_log_entry, and DETECTORS registry
- Verified tests fail (ModuleNotFoundError — modules don't exist yet)
- **Commit:** `0bb4c1a`

### Task 2 — GREEN: Implementation
- `log_parser.py`: Combined regex for nginx/Apache, JSON mapping for Cloudflare, dispatcher
- `attack_detector.py`: 9 regex pattern groups, 7 detector functions, DETECTORS list, analyze_log_entry pipeline
- `geoip_service.py`: Singleton reader with graceful fallback, lookup_country, reset_reader for tests
- All 44 tests passing
- **Commit:** `c996b0e`

### Task 3 — Config: GEOIP_DB_PATH Setting
- Added `GEOIP_DB_PATH: str = ""` to Settings class
- Empty default means geo lookups gracefully disabled until DB configured
- **Commit:** `2752d68`

## Deviations from Plan

None — plan executed exactly as written.

## Decisions Made

1. **Apache = nginx regex**: Apache combined format is identical to nginx combined, shared regex function `_parse_combined()`.
2. **SSRF internal IP detection**: Patterns check for internal IPs (10.x, 172.16-31.x, 192.168.x) specifically in URL parameters, not bare paths, to reduce false positives.
3. **GeoIP lazy singleton**: Uses `_reader_initialized` flag so failed initialization (missing DB) is not retried every call.
4. **GEOIP_DB_PATH default empty**: Geo lookups are gracefully disabled when not configured; no crash, just returns None.

## Known Stubs

None — all services are fully functional pure functions with no stubs.

## Self-Check: PASSED

- All 5 created files verified on disk
- All 3 commit hashes verified in git log
- 44/44 tests passing
