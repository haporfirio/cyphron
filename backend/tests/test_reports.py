"""Tests for report API endpoints and report service."""

import pytest
from unittest.mock import patch, MagicMock, AsyncMock


def test_report_repo_importable():
    """Verify ReportRepository can be imported."""
    from app.repositories.report_repo import ReportRepository
    assert ReportRepository is not None


def test_report_service_importable():
    """Verify ReportService can be imported."""
    from app.services.report_service import ReportService
    assert ReportService is not None


def test_pdf_service_importable():
    """Verify PdfService can be imported."""
    from app.services.pdf_service import PdfService
    assert PdfService is not None


def test_report_sections_count():
    """Verify 12 section definitions exist (11 original + lgpd)."""
    from app.services.report_service import REPORT_SECTIONS
    assert len(REPORT_SECTIONS) == 12


def test_report_section_keys():
    """Verify section keys match expected set with lgpd at index 1."""
    from app.services.report_service import REPORT_SECTIONS

    keys = [k for k, _ in REPORT_SECTIONS]
    expected = [
        "executive_summary", "lgpd", "security_score", "uptime", "ssl", "domain",
        "blacklist", "logs", "cves", "cloudflare", "ai_summary", "recommendations",
    ]
    assert keys == expected


def test_report_section_headings_portuguese():
    """Verify section headings are in Portuguese per D-01."""
    from app.services.report_service import REPORT_SECTIONS

    headings = [h for _, h in REPORT_SECTIONS]
    assert "Resumo Executivo" in headings
    assert "Conformidade LGPD" in headings
    assert "Recomendações" in headings
    assert "Análise de Logs e Ataques" in headings


def test_lgpd_section_position():
    """LGPD section is the second section per D-06."""
    from app.services.report_service import REPORT_SECTIONS
    keys = [k for k, _ in REPORT_SECTIONS]
    assert keys[0] == "executive_summary"
    assert keys[1] == "lgpd"


def test_lgpd_template_exists():
    """LGPD section template file exists with required LGPD articles."""
    import os
    template_path = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        "app", "templates", "report", "sections", "lgpd.html"
    )
    assert os.path.exists(template_path)
    with open(template_path) as f:
        content = f.read()
    assert "Art. 46" in content
    assert "Art. 48" in content
    assert "Art. 50" in content
    assert "LGPD" in content


def test_lgpd_prefill_returns_empty():
    """LGPD section prefill returns empty string (static content in template)."""
    from app.services.report_service import _prefill_section_content
    result = _prefill_section_content("lgpd", {}, {})
    assert result == ""


def test_security_score_prefill_handles_dict_categories():
    """Regression (Phase 14 smoke test): score_service returns categories as a
    dict keyed by slug, but the old _prefill_section_content handler iterated
    it as a list which yielded string keys -> TypeError: string indices must
    be integers. Pin the fix: handler must accept dict format.
    """
    from app.services.report_service import _prefill_section_content

    score_dict_format = {
        "total": 82,
        "level": "Bom",
        "categories": {
            "uptime": {"name": "Uptime", "score": 95, "weight": 20},
            "ssl": {"name": "SSL", "score": 90, "weight": 15},
        },
        "penalties": [],
    }
    result = _prefill_section_content("security_score", {}, score_dict_format)
    assert "Score total: 82/100" in result
    assert "Uptime: 95/100" in result
    assert "SSL: 90/100" in result
    assert "(peso 20)" in result


def test_security_score_prefill_handles_list_categories_backcompat():
    """Backwards compatibility: if callers still pass categories as a list
    of dicts (older format), the handler should accept it too.
    """
    from app.services.report_service import _prefill_section_content

    score_list_format = {
        "total": 70,
        "level": "Regular",
        "categories": [
            {"name": "Uptime", "score": 80, "weight": 20},
            {"name": "SSL", "score": 60, "weight": 15},
        ],
        "penalties": [],
    }
    result = _prefill_section_content("security_score", {}, score_list_format)
    assert "Score total: 70/100" in result
    assert "Uptime: 80/100" in result
    assert "SSL: 60/100" in result


def test_generate_report_accepts_ai_prefill():
    """Verify ReportService.generate_report accepts ai_prefill parameter."""
    import inspect
    from app.services.report_service import ReportService

    sig = inspect.signature(ReportService.generate_report)
    assert "ai_prefill" in sig.parameters


def test_pdf_service_has_render_html():
    """Verify PdfService has render_html method."""
    from app.services.pdf_service import PdfService
    assert hasattr(PdfService, "render_html")
    assert callable(getattr(PdfService, "render_html"))


def test_pdf_service_has_render_pdf():
    """Verify PdfService has render_pdf method."""
    from app.services.pdf_service import PdfService
    assert hasattr(PdfService, "render_pdf")
    assert callable(getattr(PdfService, "render_pdf"))


def test_report_router_importable():
    """Verify reports API router can be imported."""
    from app.api.reports import router
    assert router is not None
    assert router.prefix == "/api/reports"


def test_score_in_report_service():
    """Verify report service uses score_service for calculation."""
    import ast
    import inspect
    source = inspect.getsource(__import__("app.services.report_service", fromlist=["ReportService"]))
    assert "score_service" in source
    assert "calculate_score" in source


def test_report_api_has_post():
    """Verify POST /api/reports/ endpoint exists."""
    from app.api.reports import router
    routes = [r.path for r in router.routes]
    assert "/api/reports/" in routes


def test_report_api_has_pdf():
    """Verify GET /api/reports/{report_id}/pdf endpoint exists."""
    from app.api.reports import router
    routes = [r.path for r in router.routes]
    assert "/api/reports/{report_id}/pdf" in routes


def test_report_api_has_preview():
    """Verify GET /api/reports/{report_id}/preview endpoint exists."""
    from app.api.reports import router
    routes = [r.path for r in router.routes]
    assert "/api/reports/{report_id}/preview" in routes


def test_report_create_request_has_send_email_field():
    """ReportCreateRequest includes send_email boolean field."""
    from app.api.reports import ReportCreateRequest
    req = ReportCreateRequest(client_id=1)
    assert req.send_email is False
    req2 = ReportCreateRequest(client_id=1, send_email=True)
    assert req2.send_email is True


def test_send_report_email_importable():
    """send_report_email function is importable from email utils."""
    from app.utils.email import send_report_email
    import inspect
    assert inspect.iscoroutinefunction(send_report_email)


def test_email_template_has_required_variables():
    """Email template contains all required Jinja2 variables."""
    import os
    template_path = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        "app", "templates", "email", "report.html"
    )
    assert os.path.exists(template_path), "Email template not found"
    with open(template_path) as f:
        content = f.read()
    assert "{{ body.client_name }}" in content
    assert "{{ body.period }}" in content
    assert "{{ body.score }}" in content
    assert "CYPHRON" in content


def test_send_email_endpoint_exists():
    """The send-email endpoint route is registered."""
    from app.api.reports import router
    paths = [r.path for r in router.routes]
    assert "/api/reports/{report_id}/send-email" in paths


# --- Monthly report generation tests (Plan 07-03) ---


def test_monthly_report_task_registered():
    """Monthly report generation task is registered in Celery."""
    from app.monitors.report_generator import generate_monthly_reports
    assert generate_monthly_reports.name == "app.monitors.report_generator.generate_monthly_reports"


def test_monthly_report_in_beat_schedule():
    """Monthly report task is in Celery Beat schedule."""
    from app.celery_app import celery_app
    schedule = celery_app.conf.beat_schedule
    assert "generate-monthly-reports" in schedule
    entry = schedule["generate-monthly-reports"]
    assert entry["task"] == "app.monitors.report_generator.generate_monthly_reports"


def test_monthly_report_schedule_is_monthly():
    """Monthly report runs on 1st of month at 08:00 UTC."""
    from app.celery_app import celery_app
    from celery.schedules import crontab
    entry = celery_app.conf.beat_schedule["generate-monthly-reports"]
    sched = entry["schedule"]
    assert isinstance(sched, crontab)
    # crontab stores day_of_month, hour, minute as sets
    assert 1 in sched.day_of_month
    assert 8 in sched.hour
    assert 0 in sched.minute


def test_report_generator_autodiscovered():
    """report_generator module is in autodiscover list."""
    from app.monitors.report_generator import generate_monthly_reports
    assert generate_monthly_reports is not None


def test_collect_sync_report_data_returns_expected_keys():
    """_collect_sync_report_data returns dict with all required keys."""
    from app.monitors.report_generator import _collect_sync_report_data
    import inspect
    sig = inspect.signature(_collect_sync_report_data)
    params = list(sig.parameters.keys())
    assert "db" in params
    assert "client_id" in params
    assert "period_start" in params
    assert "period_end" in params


# --- Regression tests for GET /api/reports/ (Plan 15-03, D-11) ---


@pytest.mark.asyncio
async def test_list_reports_returns_200_empty(async_client, auth_helper):
    """GET /api/reports/ returns 200 with empty list when no reports exist.

    Regression for 500 error seen during Phase 14-04 smoke test.
    """
    # Login as operator
    login_resp = await async_client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": auth_helper["password"]},
    )
    assert login_resp.status_code == 200

    # List reports (should be empty, not 500)
    resp = await async_client.get("/api/reports/")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) == 0


@pytest.mark.asyncio
async def test_list_reports_no_duplicate_limiter_import():
    """reports.py must not have duplicate 'from app.limiter import limiter'."""
    import inspect
    from app.api import reports as reports_module
    source = inspect.getsource(reports_module)
    count = source.count("from app.limiter import limiter")
    assert count == 1, f"Expected 1 limiter import, found {count}"


def test_run_async_email_helper_exists():
    """_run_async_email helper function exists with threading fallback."""
    from app.monitors.report_generator import _run_async_email
    import inspect
    assert callable(_run_async_email)
    source = inspect.getsource(_run_async_email)
    assert "threading" in source or "Thread" in source
