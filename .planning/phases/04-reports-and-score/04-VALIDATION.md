---
phase: 4
slug: reports-and-score
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-23
---

# Phase 4 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 8.3.5 + pytest-asyncio 0.26.0 |
| **Config file** | `backend/pytest.ini` or `pyproject.toml` |
| **Quick run command** | `cd backend && python -m pytest tests/test_reports.py tests/test_scores.py -x -q` |
| **Full suite command** | `cd backend && python -m pytest tests/ -x -q --timeout=30` |
| **Estimated runtime** | ~15 seconds |

---

## Sampling Rate

- **After every task commit:** Run `cd backend && python -m pytest tests/test_reports.py tests/test_scores.py -x -q`
- **After every plan wave:** Run `cd backend && python -m pytest tests/ -x -q --timeout=30`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 04-01-01 | 01 | 1 | REPT-01 | integration | `pytest tests/test_reports.py::test_generate_report -x` | ❌ W0 | ⬜ pending |
| 04-01-02 | 01 | 1 | REPT-02 | integration | `pytest tests/test_reports.py::test_update_report_sections -x` | ❌ W0 | ⬜ pending |
| 04-01-03 | 01 | 1 | REPT-03 | integration | `pytest tests/test_reports.py::test_export_pdf -x` | ❌ W0 | ⬜ pending |
| 04-01-04 | 01 | 1 | REPT-04 | unit | `pytest tests/test_scores.py::test_score_in_report -x` | ❌ W0 | ⬜ pending |
| 04-02-01 | 02 | 1 | SCOR-01 | unit | `pytest tests/test_scores.py::test_score_calculation -x` | ❌ W0 | ⬜ pending |
| 04-02-02 | 02 | 1 | SCOR-02 | integration | `pytest tests/test_dashboard.py::test_dashboard_includes_score -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_reports.py` — stubs for REPT-01, REPT-02, REPT-03, REPT-04
- [ ] `tests/test_scores.py` — stubs for SCOR-01, SCOR-02
- [ ] `tests/test_score_calculator.py` — covers Celery score task
- [ ] `tests/test_chart_service.py` — covers SVG chart generation
- [ ] WeasyPrint system deps in test environment (may need to mock PDF rendering in CI)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| PDF visual layout matches brand spec | REPT-03 | Visual quality needs human review | Generate sample PDF, check font (Inter), colors (#0A1024, #0066FF), section layout, gauge chart rendering |
| Report preview in browser matches final PDF | REPT-02 | Cross-format visual parity | Open preview in browser, export PDF, compare side-by-side |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
