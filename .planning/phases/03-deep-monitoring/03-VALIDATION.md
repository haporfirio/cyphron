---
phase: 3
slug: deep-monitoring
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-23
---

# Phase 3 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 8.3.5 + pytest-asyncio 0.26.0 |
| **Config file** | backend/tests/conftest.py (existing) |
| **Quick run command** | `cd backend && python -m pytest tests/ -x -q` |
| **Full suite command** | `cd backend && python -m pytest tests/ -v --timeout=30` |
| **Estimated runtime** | ~15 seconds |

---

## Sampling Rate

- **After every task commit:** Run `cd backend && python -m pytest tests/ -x -q`
- **After every plan wave:** Run `cd backend && python -m pytest tests/ -v --timeout=30`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 15 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 3-01-01 | 01 | 1 | LOGS-01 | unit + integration | `pytest tests/test_log_ingest.py -x` | ❌ W0 | ⬜ pending |
| 3-01-02 | 01 | 1 | LOGS-02 | unit | `pytest tests/test_attack_detector.py::test_rate_spike -x` | ❌ W0 | ⬜ pending |
| 3-01-03 | 01 | 1 | LOGS-03 | unit | `pytest tests/test_attack_detector.py::test_geo_anomaly -x` | ❌ W0 | ⬜ pending |
| 3-01-04 | 01 | 1 | LOGS-04 | unit | `pytest tests/test_attack_detector.py::test_malicious_ua -x` | ❌ W0 | ⬜ pending |
| 3-01-05 | 01 | 1 | LOGS-05 | unit | `pytest tests/test_log_analyzer.py::test_alert_creation -x` | ❌ W0 | ⬜ pending |
| 3-01-06 | 01 | 1 | LOGS-06 | unit | `pytest tests/test_attack_detector.py::test_sqli -x` | ❌ W0 | ⬜ pending |
| 3-01-07 | 01 | 1 | LOGS-07 | unit | `pytest tests/test_attack_detector.py::test_xss -x` | ❌ W0 | ⬜ pending |
| 3-01-08 | 01 | 1 | LOGS-08 | unit | `pytest tests/test_attack_detector.py::test_brute_force -x` | ❌ W0 | ⬜ pending |
| 3-01-09 | 01 | 1 | LOGS-09 | unit | `pytest tests/test_attack_detector.py::test_traversal -x` | ❌ W0 | ⬜ pending |
| 3-01-10 | 01 | 1 | LOGS-10 | unit | `pytest tests/test_attack_detector.py::test_ssrf -x` | ❌ W0 | ⬜ pending |
| 3-02-01 | 02 | 1 | TECH-01 | unit (mock httpx) | `pytest tests/test_fingerprint.py -x` | ❌ W0 | ⬜ pending |
| 3-02-02 | 02 | 1 | TECH-02 | integration | `pytest tests/test_cve_scanner.py::test_fingerprint_to_cve -x` | ❌ W0 | ⬜ pending |
| 3-02-03 | 02 | 1 | VULN-01 | unit (mock NVD) | `pytest tests/test_cve_scanner.py -x` | ❌ W0 | ⬜ pending |
| 3-02-04 | 02 | 1 | VULN-02 | unit | `pytest tests/test_cve_scanner.py::test_severity_classification -x` | ❌ W0 | ⬜ pending |
| 3-02-05 | 02 | 1 | VULN-03 | unit | `pytest tests/test_cve_scanner.py::test_cve_alert -x` | ❌ W0 | ⬜ pending |
| 3-03-01 | 03 | 2 | CFIR-01 | unit (mock CF SDK) | `pytest tests/test_cloudflare_monitor.py::test_waf_events -x` | ❌ W0 | ⬜ pending |
| 3-03-02 | 03 | 2 | CFIR-02 | unit (mock CF SDK) | `pytest tests/test_cloudflare_monitor.py::test_ddos_bots -x` | ❌ W0 | ⬜ pending |
| 3-03-03 | 03 | 2 | CFIR-03 | integration | `pytest tests/test_dashboard.py::test_cloudflare_section -x` | ❌ W0 | ⬜ pending |
| 3-04-01 | 04 | 2 | AISM-01 | unit (mock Anthropic) | `pytest tests/test_ai_summary.py -x` | ❌ W0 | ⬜ pending |
| 3-04-02 | 04 | 2 | AISM-02 | unit | `pytest tests/test_ai_summary.py::test_summary_storage -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_log_ingest.py` — stubs for LOGS-01 (API push + parsing)
- [ ] `tests/test_attack_detector.py` — stubs for LOGS-02 through LOGS-10 (all detection types)
- [ ] `tests/test_log_analyzer.py` — stubs for LOGS-05 (alert integration)
- [ ] `tests/test_fingerprint.py` — stubs for TECH-01, TECH-02
- [ ] `tests/test_cve_scanner.py` — stubs for VULN-01, VULN-02, VULN-03
- [ ] `tests/test_cloudflare_monitor.py` — stubs for CFIR-01, CFIR-02
- [ ] `tests/test_ai_summary.py` — stubs for AISM-01, AISM-02
- [ ] `tests/test_dashboard.py` — stubs for CFIR-03

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Cloudflare dashboard display | CFIR-03 | Visual rendering in browser | Open dashboard, verify CF section shows WAF events, DDoS stats, bot scores |
| AI summary natural language quality | AISM-01 | Subjective quality assessment | Read generated summary, verify coherence and useful anomaly descriptions |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 15s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
