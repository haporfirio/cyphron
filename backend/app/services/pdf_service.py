"""PDF generation service using WeasyPrint.

Renders report HTML via Jinja2 templates, then converts to PDF.
Chart SVGs are generated inline via chart_service.
"""

import datetime
import logging
import os

from jinja2 import Environment, FileSystemLoader

from app.models.report import Report
from app.services.score_service import LEVEL_COLORS

logger = logging.getLogger(__name__)

# Resolve template directory relative to this file
_TEMPLATE_DIR = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "templates", "report"
)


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

        # Build template context
        context = {
            "client_name": client_name,
            "period_start": report.period_start.strftime("%d/%m/%Y")
            if report.period_start
            else "",
            "period_end": report.period_end.strftime("%d/%m/%Y")
            if report.period_end
            else "",
            "generated_date": datetime.datetime.now(datetime.timezone.utc)
            .replace(tzinfo=None)
            .strftime("%d/%m/%Y %H:%M UTC"),
            "score": score,
            "score_level": level,
            "score_color": score_color,
            "gauge_svg": gauge_svg,
            "sparkline_svg": sparkline_svg,
            "severity_bars_svg": severity_bars_svg,
            "sections": report.sections if report.sections else [],
            "report_data": report_data,
        }

        return template.render(**context)

    def render_pdf(self, report: Report, report_data: dict) -> bytes:
        """Render report as PDF bytes via WeasyPrint.

        This is a CPU-bound operation -- call via asyncio.to_thread()
        from async endpoints. Per RESEARCH Pattern 2 / Pitfall 6.

        Args:
            report: The Report model instance.
            report_data: Aggregated data dict from ReportDataService.

        Returns:
            PDF file contents as bytes.
        """
        from weasyprint import HTML, CSS

        html_string = self.render_html(report, report_data)

        css_path = os.path.join(_TEMPLATE_DIR, "styles.css")
        stylesheets = []
        if os.path.exists(css_path):
            stylesheets.append(CSS(filename=css_path))

        pdf_bytes = HTML(
            string=html_string,
            base_url=_TEMPLATE_DIR,
        ).write_pdf(stylesheets=stylesheets)

        return pdf_bytes
