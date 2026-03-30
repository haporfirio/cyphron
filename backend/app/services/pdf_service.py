"""PDF generation service using Playwright (Chromium).

Renders report HTML via Jinja2 templates, then converts to PDF.
Chart SVGs are generated inline via chart_service.
"""

import datetime
import logging
import os
import re
import subprocess
import sys
import tempfile

from jinja2 import Environment, FileSystemLoader

from app.models.report import Report
from app.services.score_service import LEVEL_COLORS

logger = logging.getLogger(__name__)

# Resolve template directory relative to this file
_TEMPLATE_DIR = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "templates", "report"
)

# Inline SVG for the Cyphron logo (matches CyphronLogo.tsx "Geometric Sliced C")
_LOGO_SVG = '''<svg width="80" viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="neon-slice-grad" x1="0" y1="0" x2="48" y2="48" gradientUnits="userSpaceOnUse">
      <stop stop-color="#0066FF"/>
      <stop offset="1" stop-color="#00E5FF"/>
    </linearGradient>
    <mask id="slice-mask">
      <rect width="48" height="48" fill="white"/>
      <line x1="0" y1="40" x2="40" y2="0" stroke="black" stroke-width="3.5"/>
    </mask>
  </defs>
  <path d="M 39 8 L 19 8 A 10 10 0 0 0 9 18 L 9 30 A 10 10 0 0 0 19 40 L 39 40 L 23 24 Z"
        fill="url(#neon-slice-grad)" mask="url(#slice-mask)"/>
</svg>'''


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
    browser = p.chromium.launch(
        headless=True,
        args=[
            "--disable-gpu",
            "--disable-dev-shm-usage",
            "--disable-extensions",
            "--no-sandbox",
            "--single-process",
            "--disable-background-networking",
            "--disable-default-apps",
            "--disable-sync",
            "--disable-translate",
            "--js-flags=--max-old-space-size=128",
        ],
    )
    page = browser.new_page()
    page.set_content(html, wait_until="networkidle")
    page.pdf(
        path=pdf_path,
        format="A4",
        print_background=True,
        prefer_css_page_size=True,
    )
    browser.close()
'''


def _strip_markdown(text):
    """Remove markdown bold/italic syntax from text for PDF rendering."""
    if not text:
        return text
    text = str(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text, flags=re.DOTALL)
    text = re.sub(r"__(.+?)__", r"\1", text, flags=re.DOTALL)
    text = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"\1", text)
    text = re.sub(r"^#{1,6}\s+", "", text, flags=re.MULTILINE)
    text = re.sub(r"^[\-\*]\s+", "", text, flags=re.MULTILINE)
    text = text.replace("**", "").replace("__", "")
    return text


class PdfService:
    def __init__(self):
        self.env = Environment(
            loader=FileSystemLoader(_TEMPLATE_DIR),
            autoescape=True,
        )
        self.env.filters["strip_markdown"] = _strip_markdown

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
        level_labels = {"critical": "CRÍTICO", "warning": "ATENÇÃO", "good": "BOM"}
        level_display = level_labels.get(level, level.upper())

        # Generate SVG charts
        sparkline_data = report_data.get("uptime", {}).get("sparkline", [])
        gauge_svg = render_gauge_svg(score, score_color)
        sparkline_svg = render_sparkline_svg(sparkline_data)

        raw_categories = breakdown.get("categories", {})
        # Support both dict (new format) and list (legacy) for categories
        if isinstance(raw_categories, dict):
            cat_list = list(raw_categories.values())
        else:
            cat_list = raw_categories
        severity_bars_svg = render_severity_bars_svg(
            [{"name": c["name"], "score": c["score"]} for c in cat_list]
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
            "score_level": level_display,
            "score_color": score_color,
            "gauge_svg": gauge_svg,
            "sparkline_svg": sparkline_svg,
            "severity_bars_svg": severity_bars_svg,
            "score_trend_svg": score_trend_svg,
            "logo_svg": _LOGO_SVG,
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
