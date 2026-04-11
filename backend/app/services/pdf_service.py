"""PDF generation service using Playwright (Chromium).

Renders report HTML via Jinja2 template, then converts to PDF.
No chart libraries — pure HTML/CSS with data from report_data dict.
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

_TEMPLATE_DIR = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "templates", "report"
)

# Cyphron logo — green squares (matches frontend logo-icon.svg)
_LOGO_SVG = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 250 250" width="56" height="56">
  <defs>
    <linearGradient id="cyphron-icon-grad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#00FFB2"/>
      <stop offset="50%" stop-color="#00C853"/>
      <stop offset="100%" stop-color="#001A00"/>
    </linearGradient>
  </defs>
  <g transform="translate(40, 40)">
    <rect x="0" y="0" width="80" height="80" rx="14" fill="url(#cyphron-icon-grad)" opacity="1"/>
    <rect x="90" y="0" width="80" height="80" rx="14" fill="url(#cyphron-icon-grad)" opacity="0.65"/>
    <rect x="0" y="90" width="80" height="80" rx="14" fill="url(#cyphron-icon-grad)" opacity="0.4"/>
    <rect x="90" y="90" width="80" height="80" rx="14" fill="url(#cyphron-icon-grad)" opacity="0.2"/>
  </g>
</svg>'''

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
        args=["--disable-gpu","--disable-dev-shm-usage","--no-sandbox",
              "--single-process","--js-flags=--max-old-space-size=128"],
    )
    page = browser.new_page()
    # Phase 14 UAT fix: wait_until="networkidle" hangs for 30s on templates
    # with external fonts/images because browser waits for 500ms of zero
    # network activity. Use "load" (fires when load event fires: all sync
    # resources loaded) with explicit 15s cap — sufficient for A4 reports
    # and prevents false-positive PDF failures in the UI.
    page.set_content(html, wait_until="load", timeout=15000)
    page.pdf(path=pdf_path, format="A4", print_background=True, prefer_css_page_size=True)
    browser.close()
'''


def _strip_markdown(text):
    if not text:
        return text
    text = str(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text, flags=re.DOTALL)
    text = re.sub(r"__(.+?)__", r"\1", text, flags=re.DOTALL)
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
        template = self.env.get_template("base.html")

        score = report.security_score or 0
        breakdown = report.score_breakdown or {}
        level = breakdown.get("level", "critical")
        score_color = LEVEL_COLORS.get(level, "#ef4444")
        level_labels = {"critical": "CRITICO", "warning": "ATENCAO", "good": "BOM"}
        level_display = level_labels.get(level, level.upper())

        client_name = report.client.name if report.client else "Cliente"

        # Categories for score composition
        raw_categories = breakdown.get("categories", {})
        if isinstance(raw_categories, dict):
            categories = list(raw_categories.values())
        else:
            categories = raw_categories

        # CVE totals
        cve_summary = report_data.get("cves", {}).get("summary", {})
        total_cves = sum(cve_summary.values())

        # Detection totals
        det_counts = report_data.get("logs", {}).get("detection_counts", {})
        total_detections = sum(det_counts.values()) if det_counts else 0

        context = {
            "client_name": client_name,
            "period_start": report.period_start.strftime("%d/%m/%Y") if report.period_start else "",
            "period_end": report.period_end.strftime("%d/%m/%Y") if report.period_end else "",
            "generated_date": datetime.datetime.now(
                datetime.timezone(datetime.timedelta(hours=-3))
            ).strftime("%d/%m/%Y %H:%M (Horario de Brasilia)"),
            "score": score,
            "score_level": level_display,
            "score_color": score_color,
            "logo_svg": _LOGO_SVG,
            "categories": categories,
            "total_cves": total_cves,
            "cve_summary": cve_summary,
            "total_detections": total_detections,
            "report_data": report_data,
        }

        return template.render(**context)

    def render_pdf(self, report: Report, report_data: dict) -> bytes:
        html_string = self.render_html(report, report_data)
        return self.html_to_pdf(html_string)

    def _inline_css(self, html_string: str) -> str:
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
        html_string = self._inline_css(html_string)
        with tempfile.NamedTemporaryFile(mode="w", suffix=".html", encoding="utf-8", delete=False) as html_f:
            html_f.write(html_string)
            html_path = html_f.name
        pdf_path = html_path.replace(".html", ".pdf")
        try:
            result = subprocess.run(
                [sys.executable, "-c", _PDF_WORKER_SCRIPT, html_path, pdf_path],
                capture_output=True, text=True, timeout=60,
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
        import asyncio
        return await asyncio.to_thread(self.html_to_pdf, html_string)
