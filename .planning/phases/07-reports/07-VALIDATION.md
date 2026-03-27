---
phase: 07
slug: reports
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-27
---

# Phase 07 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.0.2 + pytest-asyncio |
| **Config file** | `backend/pyproject.toml` (asyncio_mode = "auto", timeout = 30) |
| **Quick run command** | `cd backend && python -m pytest tests/test_reports.py -x` |
| **Full suite command** | `cd backend && python -m pytest tests/ -x --timeout=30` |
| **Estimated runtime** | ~15 seconds |

---

## Sampling Rate

- **After every task commit:** Run `cd backend && python -m pytest tests/test_reports.py tests/test_chart_service.py -x --timeout=30`
- **After every plan wave:** Run `cd backend && python -m pytest tests/ -x --timeout=30`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 07-01-01 | 01 | 1 | RPT-01 | unit | `pytest tests/test_reports.py::test_cover_has_logo_image -x` | ❌ W0 | ⬜ pending |
| 07-01-02 | 01 | 1 | RPT-02 | unit | `pytest tests/test_reports.py::test_lgpd_section_exists -x` | ❌ W0 | ⬜ pending |
| 07-01-03 | 01 | 1 | RPT-03 | unit | `pytest tests/test_chart_service.py::test_render_score_trend_svg -x` | ❌ W0 | ⬜ pending |
| 07-02-01 | 02 | 2 | RPT-04 | unit | `pytest tests/test_reports.py::test_send_report_email -x` | ❌ W0 | ⬜ pending |
| 07-02-02 | 02 | 2 | RPT-05 | unit | `pytest tests/test_reports.py::test_monthly_report_task -x` | ❌ W0 | ⬜ pending |
| 07-02-03 | 02 | 2 | RPT-06 | unit | `pytest tests/test_reports.py::test_email_template_renders -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_reports.py` — add stubs for RPT-01 (cover logo), RPT-02 (LGPD section), RPT-04 (email send), RPT-05 (monthly task), RPT-06 (email template)
- [ ] `tests/test_chart_service.py` — add test_render_score_trend_svg for RPT-03

*Existing infrastructure covers framework needs — no new installs required.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| PDF visual layout quality | RPT-01 | Visual polish requires human eye | Open generated PDF, verify cover page branding, font sizes, spacing |
| Email renders in mail clients | RPT-06 | HTML email rendering varies by client | Send test email, open in Gmail/Outlook, verify layout |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
