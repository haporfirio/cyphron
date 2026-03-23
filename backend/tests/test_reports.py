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
    """Verify 11 section definitions exist."""
    from app.services.report_service import REPORT_SECTIONS
    assert len(REPORT_SECTIONS) == 11


def test_report_section_keys():
    """Verify section keys match expected set."""
    from app.services.report_service import REPORT_SECTIONS

    keys = [k for k, _ in REPORT_SECTIONS]
    expected = [
        "executive_summary", "security_score", "uptime", "ssl", "domain",
        "blacklist", "logs", "cves", "cloudflare", "ai_summary", "recommendations",
    ]
    assert keys == expected


def test_report_section_headings_portuguese():
    """Verify section headings are in Portuguese per D-01."""
    from app.services.report_service import REPORT_SECTIONS

    headings = [h for _, h in REPORT_SECTIONS]
    assert "Resumo Executivo" in headings
    assert "Recomendacoes" in headings
    assert "Analise de Logs e Ataques" in headings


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
