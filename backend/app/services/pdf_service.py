"""PDF generation service using Playwright (Chromium).

Renders report HTML via Jinja2 templates, then converts to PDF.
Chart SVGs are generated inline via chart_service.
"""

import base64
import datetime
import logging
import os
import subprocess
import sys
import tempfile
from io import BytesIO

from jinja2 import Environment, FileSystemLoader

from app.models.report import Report
from app.services.score_service import LEVEL_COLORS

logger = logging.getLogger(__name__)

# Resolve template directory relative to this file
_TEMPLATE_DIR = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "templates", "report"
)

# Cached base64-encoded resized logo (populated on first call)
_logo_base64_cache: str | None = None


def _get_logo_base64() -> str:
    """Resize rhino logo and return base64 PNG string. Cached after first call."""
    global _logo_base64_cache
    if _logo_base64_cache is not None:
        return _logo_base64_cache

    logo_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
        "assets", "rhino_logo_transparent.png",
    )
    if not os.path.exists(logo_path):
        _logo_base64_cache = ""
        return _logo_base64_cache

    from PIL import Image

    img = Image.open(logo_path)
    # Resize to 200px width, maintaining aspect ratio
    target_width = 200
    ratio = target_width / img.width
    target_height = int(img.height * ratio)
    img = img.resize((target_width, target_height), Image.LANCZOS)

    buf = BytesIO()
    img.save(buf, format="PNG", optimize=True)
    _logo_base64_cache = base64.b64encode(buf.getvalue()).decode()
    return _logo_base64_cache


# Inline script executed in a subprocess for PDF conversion.
# Avoids event-loop conflicts (Windows uvicorn uses SelectorEventLoop
# which doesn't support subprocess_exec needed by Playwright).
_PDF_WORKER_SCRIPT = r'''
import sys
from playwright.sync_api import sync_playwright

html_path = sys.argv[1]
pdf_path = sys.argv[2]

with open(html_path, "r", encoding="utf-8") as f:
    html = f.read()

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    page.set_content(html, wait_until="networkidle")
    page.pdf(
        path=pdf_path,
        format="A4",
        print_background=True,
        margin={"top": "10mm", "bottom": "10mm", "left": "10mm", "right": "10mm"},
    )
    browser.close()
'''


class PdfService:
    def __init__(self):
        self.env = Environment(
            loader=FileSystemLoader(_TEMPLATE_DIR),
            autoescape=True,
        )

    def render_html(self, report: Report, report_data: dict) -> str:
        """Render report HTML from Jinja2 templates.

        Args:
            report: The Report model instance with sections and score.
            report_data: Aggregated data dict from ReportDataService.

        Returns:
            HTML string ready for browser preview or PDF conversion.
        """
        from app.services.chart_service import (
            render_sparkline_svg,
            render_gauge_svg,
            render_severity_bars_svg,
            render_score_trend_svg,
        )

        template = self.env.get_template("base.html")

        # Score data
        score = report.security_score or 0
        breakdown = report.score_breakdown or {}
        level = breakdown.get("level", "critical")
        score_color = LEVEL_COLORS.get(level, "#ef4444")

        # Generate SVG charts
        sparkline_data = report_data.get("uptime", {}).get("sparkline", [])
        gauge_svg = render_gauge_svg(score, score_color)
        sparkline_svg = render_sparkline_svg(sparkline_data)

        categories = breakdown.get("categories", [])
        severity_bars_svg = render_severity_bars_svg(
            [{"name": c["name"], "score": c["score"]} for c in categories]
        )

        # Client name from relationship
        client_name = report.client.name if report.client else "Cliente"

        # Score trend chart (30-day)
        score_trend_data = report_data.get("score_trend", [])
        score_trend_svg = render_score_trend_svg(score_trend_data)

        # Build template context
        context = {
            "client_name": client_name,
            "period_start": report.period_start.strftime("%d/%m/%Y")
            if report.period_start
            else "",
            "period_end": report.period_end.strftime("%d/%m/%Y")
            if report.period_end
            else "",
            "generated_date": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3)))
            .strftime("%d/%m/%Y %H:%M (Horário de Brasília)"),
            "score": score,
            "score_level": level,
            "score_color": score_color,
            "gauge_svg": gauge_svg,
            "sparkline_svg": sparkline_svg,
            "severity_bars_svg": severity_bars_svg,
            "score_trend_svg": score_trend_svg,
            "logo_base64": _get_logo_base64(),
            "sections": report.sections if report.sections else [],
            "report_data": report_data,
        }

        return template.render(**context)

    def render_pdf(self, report: Report, report_data: dict) -> bytes:
        """Render report as PDF bytes (convenience wrapper)."""
        html_string = self.render_html(report, report_data)
        return self.html_to_pdf(html_string)

    def _inline_css(self, html_string: str) -> str:
        """Inline the external CSS since Chromium won't resolve relative links."""
        css_path = os.path.join(_TEMPLATE_DIR, "styles.css")
        if os.path.exists(css_path):
            with open(css_path, encoding="utf-8") as f:
                css_content = f.read()
            html_string = html_string.replace(
                '<link rel="stylesheet" href="styles.css">',
                f"<style>{css_content}</style>",
            )
        return html_string

    def html_to_pdf(self, html_string: str) -> bytes:
        """Convert HTML to PDF via Playwright in a subprocess.

        Uses subprocess.run to spawn a separate Python process with its own
        event loop, avoiding conflicts with uvicorn's SelectorEventLoop on
        Windows (which doesn't support subprocess_exec).
        """
        html_string = self._inline_css(html_string)

        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".html", encoding="utf-8", delete=False
        ) as html_f:
            html_f.write(html_string)
            html_path = html_f.name

        pdf_path = html_path.replace(".html", ".pdf")

        try:
            result = subprocess.run(
                [sys.executable, "-c", _PDF_WORKER_SCRIPT, html_path, pdf_path],
                capture_output=True,
                text=True,
                timeout=60,
            )
            if result.returncode != 0:
                logger.error("PDF worker stderr: %s", result.stderr)
                raise RuntimeError(f"PDF conversion failed: {result.stderr[-500:]}")

            with open(pdf_path, "rb") as f:
                return f.read()
        finally:
            for p in (html_path, pdf_path):
                try:
                    os.unlink(p)
                except OSError:
                    pass

    async def html_to_pdf_async(self, html_string: str) -> bytes:
        """Async wrapper around html_to_pdf using asyncio.to_thread.

        Safe because html_to_pdf uses subprocess.run (no Playwright
        event loop in the calling process).
        """
        import asyncio
        return await asyncio.to_thread(self.html_to_pdf, html_string)
