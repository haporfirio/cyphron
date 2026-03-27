---
phase: 07
slug: reports
status: draft
nyquist_compliant: true
wave_0_complete: true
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

## Nyquist Strategy

Tests are created **inline within implementation tasks** rather than in a separate Wave 0 plan. This is intentional because:

1. Each plan's Task 2 (or final task) includes test creation as part of its action steps
2. Plan 07-01 Task 2 creates `test_lgpd_section_position`, `test_lgpd_template_exists`, and `TestRenderScoreTrendSvg` class
3. Plan 07-02 Task 2 creates `test_report_create_request_has_send_email_field`, `test_send_report_email_importable`, `test_email_template_has_required_variables`, `test_send_email_endpoint_exists`
4. Plan 07-03 Task 2 creates `test_monthly_report_task_registered`, `test_monthly_report_in_beat_schedule`, `test_monthly_report_schedule_is_monthly`, `test_run_async_email_helper_exists`

This strategy is valid because: (a) every requirement has at least one automated test, (b) tests run within the same plan context as implementation, and (c) each plan's `<verify>` block uses pytest as the automated check. The Nyquist rule is satisfied -- every task that produces code also produces or updates tests.

---

## Sampling Rate

- **After every task commit:** Run `cd backend && python -m pytest tests/test_reports.py tests/test_chart_service.py -x --timeout=30`
- **After every plan wave:** Run `cd backend && python -m pytest tests/ -x --timeout=30`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | Tests Created Inline | Status |
|---------|------|------|-------------|-----------|-------------------|---------------------|--------|
| 07-01-01 | 01 | 1 | RPT-01, RPT-02, RPT-03 | unit | `pytest tests/test_reports.py tests/test_chart_service.py -x` | No (assets + code only) | ⬜ pending |
| 07-01-02 | 01 | 1 | RPT-02, RPT-03 | unit | `pytest tests/test_reports.py tests/test_chart_service.py -x` | Yes (LGPD + chart tests) | ⬜ pending |
| 07-02-01 | 02 | 1 | RPT-04, RPT-06 | unit | `pytest tests/test_reports.py -x` | No (function + template) | ⬜ pending |
| 07-02-02 | 02 | 1 | RPT-04, RPT-06 | unit | `pytest tests/test_reports.py -x` | Yes (API + email tests) | ⬜ pending |
| 07-03-01 | 03 | 2 | RPT-05 | unit | import check | No (Celery task code) | ⬜ pending |
| 07-03-02 | 03 | 2 | RPT-05 | unit | `pytest tests/test_reports.py -x` | Yes (schedule + task tests) | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| PDF visual layout quality | RPT-01 | Visual polish requires human eye | Open generated PDF, verify cover page branding, font sizes, spacing |
| Email renders in mail clients | RPT-06 | HTML email rendering varies by client | Send test email, open in Gmail/Outlook, verify layout |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or inline test creation
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Nyquist rule satisfied via inline test creation (not separate Wave 0)
- [x] No watch-mode flags
- [x] Feedback latency < 30s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
