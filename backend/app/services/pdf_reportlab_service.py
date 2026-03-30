"""PDF generation service using ReportLab + pypdf.

Generates a 14-page professional security report PDF directly from
report model data and aggregated report_data dict, without any
HTML/browser dependency.

Dependencies: reportlab, pypdf
"""

import datetime
import logging
import math
import os
import re
import sys
import tempfile

from reportlab.lib.colors import Color, HexColor
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm, mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import (
    Flowable,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from pypdf import PdfReader, PdfWriter

logger = logging.getLogger(__name__)


# ==============================================================================
# REGISTRO DE FONTES TTF (Unicode / acentos)
# ==============================================================================
def _register_fonts():
    """Register Unicode-capable TTF fonts for proper diacritic rendering."""
    candidates = []
    if sys.platform == "win32":
        fonts_dir = os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "Fonts")
        candidates.append(
            (os.path.join(fonts_dir, "arial.ttf"), os.path.join(fonts_dir, "arialbd.ttf"))
        )
    else:
        candidates.append(
            (
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            )
        )
        candidates.append(
            (
                "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
                "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            )
        )
    for regular, bold in candidates:
        if os.path.exists(regular) and os.path.exists(bold):
            try:
                pdfmetrics.registerFont(TTFont("CyphronFont", regular))
                pdfmetrics.registerFont(TTFont("CyphronFont-Bold", bold))
                return "CyphronFont", "CyphronFont-Bold"
            except Exception as exc:
                logger.warning("Failed to register TTF fonts: %s", exc)
    logger.warning("No TTF fonts found, falling back to Helvetica")
    return FONT_REGULAR, FONT_BOLD


FONT_REGULAR, FONT_BOLD = _register_fonts()

# ==============================================================================
# CONSTANTES DE DESIGN
# ==============================================================================
WIDTH, HEIGHT = A4  # 595.27 x 841.89 pts

MARGIN_LEFT = 2 * cm
MARGIN_RIGHT = 2 * cm
MARGIN_TOP = 2.5 * cm
MARGIN_BOTTOM = 2.5 * cm

# Paleta de cores
ORBIT_NAVY = HexColor("#0A1024")
ELECTRIC_BLUE = HexColor("#0066FF")
WHITE_COLOR = HexColor("#FFFFFF")
LIGHT_GRAY_BG = HexColor("#F4F6F8")
BORDER_GRAY = HexColor("#D0D5DD")
STATUS_GREEN = HexColor("#00C853")
STATUS_ORANGE = HexColor("#FF9800")
STATUS_RED = HexColor("#FF1744")
DARK_TEXT = HexColor("#1A1A2E")
MUTED_TEXT = HexColor("#6B7280")

BG_RED_LIGHT = HexColor("#FFEBEE")
BG_ORANGE_LIGHT = HexColor("#FFF3E0")
BG_GREEN_LIGHT = HexColor("#E8F5E9")

CONTENT_WIDTH = WIDTH - MARGIN_LEFT - MARGIN_RIGHT


# ==============================================================================
# ESTILOS DE PARAGRAFO
# ==============================================================================
STYLE_SECTION_TITLE = ParagraphStyle(
    "SectionTitle",
    fontName=FONT_BOLD,
    fontSize=22,
    textColor=ELECTRIC_BLUE,
    leading=26,
    spaceAfter=4,
)
STYLE_BODY = ParagraphStyle(
    "Body",
    fontName=FONT_REGULAR,
    fontSize=10,
    leading=14,
    textColor=DARK_TEXT,
    alignment=TA_JUSTIFY,
    spaceAfter=8,
)
STYLE_MUTED = ParagraphStyle(
    "Muted",
    fontName=FONT_REGULAR,
    fontSize=9,
    leading=12,
    textColor=MUTED_TEXT,
    spaceAfter=4,
)
STYLE_TABLE_HEADER = ParagraphStyle(
    "TableHeader",
    fontName=FONT_BOLD,
    fontSize=8.5,
    textColor=HexColor("#FFFFFF"),
    leading=11,
)
STYLE_TABLE_CELL = ParagraphStyle(
    "TableCell",
    fontName=FONT_REGULAR,
    fontSize=8.5,
    textColor=DARK_TEXT,
    leading=11,
)
STYLE_KPI = ParagraphStyle(
    "KPI",
    fontName=FONT_BOLD,
    fontSize=36,
    textColor=ELECTRIC_BLUE,
    alignment=TA_CENTER,
    leading=42,
    spaceAfter=2,
)
STYLE_KPI_LABEL = ParagraphStyle(
    "KPILabel",
    fontName=FONT_REGULAR,
    fontSize=11,
    textColor=MUTED_TEXT,
    alignment=TA_CENTER,
    spaceAfter=6,
)


# ==============================================================================
# FUNCOES AUXILIARES DE TEXTO
# ==============================================================================
def _strip_markdown(text: str) -> str:
    """Remove markdown bold/italic syntax (**text**, __text__, *text*, _text_)
    and other common markdown artifacts from text meant for PDF rendering."""
    if not text:
        return text
    # Remove bold ** or __ (DOTALL to match across newlines)
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text, flags=re.DOTALL)
    text = re.sub(r"__(.+?)__", r"\1", text, flags=re.DOTALL)
    # Remove italic * or _ (single)
    text = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"\1", text)
    # Remove markdown headers (## Title -> Title)
    text = re.sub(r"^#{1,6}\s+", "", text, flags=re.MULTILINE)
    # Remove markdown bullet points (- item or * item)
    text = re.sub(r"^[\-\*]\s+", "", text, flags=re.MULTILINE)
    # Remove leftover stray ** or __ that didn't match pairs
    text = text.replace("**", "").replace("__", "")
    return text


# ==============================================================================
# FUNCOES AUXILIARES DE DESENHO
# ==============================================================================
def _draw_arc(canvas_obj, cx, cy, r, start_angle, end_angle):
    p = canvas_obj.beginPath()
    a0 = math.radians(start_angle)
    p.moveTo(cx + r * math.cos(a0), cy + r * math.sin(a0))
    steps = max(abs(end_angle - start_angle), 1)
    for i in range(1, steps + 1):
        a = math.radians(start_angle + (end_angle - start_angle) * i / steps)
        p.lineTo(cx + r * math.cos(a), cy + r * math.sin(a))
    canvas_obj.drawPath(p, fill=0, stroke=1)


def _interpolate_gauge_color(frac):
    if frac < 0.5:
        t = frac / 0.5
        r, g, b = 1.0, t * 0.6, 0.0
    else:
        t = (frac - 0.5) / 0.5
        r, g, b = 1.0 - t, 0.6 + t * 0.2, t * 0.32
    return Color(min(r, 1), min(g, 1), min(b, 1))


def _score_label(score):
    if score >= 80:
        return "BOM", STATUS_GREEN
    elif score >= 60:
        return "ATENÇÃO", STATUS_ORANGE
    return "CRÍTICO", STATUS_RED


def _draw_badge(c, x, y, text, color):
    tw = c.stringWidth(text, FONT_BOLD, 11) + 24
    c.saveState()
    c.setFillColor(Color(color.red, color.green, color.blue, alpha=0.15))
    c.roundRect(x - tw / 2, y - 6, tw, 22, 4, fill=1, stroke=0)
    c.setFont(FONT_BOLD, 11)
    c.setFillColor(color)
    c.drawCentredString(x, y, text)
    c.restoreState()


def _draw_small_badge(c, x, y, text, color):
    tw = c.stringWidth(text, FONT_BOLD, 7) + 12
    c.saveState()
    c.setFillColor(Color(color.red, color.green, color.blue, alpha=0.15))
    c.roundRect(x, y, tw, 14, 3, fill=1, stroke=0)
    c.setFont(FONT_BOLD, 7)
    c.setFillColor(color)
    c.drawString(x + 6, y + 3, text)
    c.restoreState()


def _draw_gauge(
    c,
    cx,
    cy,
    r,
    score,
    max_score=100,
    line_w=14,
    score_font_size=36,
    score_color=None,
    sub_font_size=14,
):
    score_color = score_color or DARK_TEXT
    c.saveState()
    c.setLineWidth(line_w)
    c.setStrokeColor(HexColor("#1A1A2E"))
    c.setLineCap(1)
    _draw_arc(c, cx, cy, r, 0, 180)
    c.restoreState()
    pct = score / max_score
    fill_angle = pct * 180
    c.saveState()
    c.setLineWidth(line_w)
    c.setLineCap(1)
    for i in range(max(int(fill_angle), 1)):
        c.setStrokeColor(_interpolate_gauge_color(i / 180.0))
        _draw_arc(c, cx, cy, r, 180 - i - 1, 180 - i)
    c.restoreState()
    angle_rad = math.radians(180 - fill_angle)
    px = cx + (r - 2) * math.cos(angle_rad)
    py = cy + (r - 2) * math.sin(angle_rad)
    c.setFillColor(HexColor("#FFFFFF"))
    c.circle(px, py, 6, fill=1, stroke=0)
    c.setFillColor(ELECTRIC_BLUE)
    c.circle(px, py, 4, fill=1, stroke=0)
    c.setFont(FONT_BOLD, score_font_size)
    c.setFillColor(score_color)
    c.drawCentredString(cx, cy + score_font_size * 0.35, str(score))
    c.setFont(FONT_REGULAR, sub_font_size)
    c.setFillColor(MUTED_TEXT)
    c.drawCentredString(cx, cy - sub_font_size * 0.5, f"/{max_score}")


def _status_dot(status_text, color):
    hex_c = (
        f"#{int(color.red * 255):02x}"
        f"{int(color.green * 255):02x}"
        f"{int(color.blue * 255):02x}"
    )
    return Paragraph(
        f'<font color="{hex_c}">\u25cf</font> {status_text}', STYLE_TABLE_CELL
    )


def _make_table(data, col_widths=None, has_header=True):
    if col_widths is None:
        col_widths = [CONTENT_WIDTH / len(data[0])] * len(data[0])
    wrapped = []
    for i, row in enumerate(data):
        new_row = []
        for cell in row:
            if isinstance(cell, str):
                style = (
                    STYLE_TABLE_HEADER if (i == 0 and has_header) else STYLE_TABLE_CELL
                )
                new_row.append(Paragraph(cell, style))
            else:
                new_row.append(cell)
        wrapped.append(new_row)
    table = Table(wrapped, colWidths=col_widths, repeatRows=1 if has_header else 0)
    style_cmds = [
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER_GRAY),
    ]
    if has_header:
        style_cmds.append(("BACKGROUND", (0, 0), (-1, 0), ELECTRIC_BLUE))
        start_row = 1
    else:
        start_row = 0
    for i in range(start_row, len(data)):
        if (i - start_row) % 2 == 1:
            style_cmds.append(("BACKGROUND", (0, i), (-1, i), LIGHT_GRAY_BG))
    table.setStyle(TableStyle(style_cmds))
    return table


# ==============================================================================
# FLOWABLES CUSTOMIZADOS
# ==============================================================================
class SectionHeader(Flowable):
    def __init__(self, number, title):
        super().__init__()
        self.number = number
        self.title = title
        self.width = CONTENT_WIDTH
        self.height = 55

    def draw(self):
        c = self.canv
        c.saveState()
        c.setFillColor(Color(0, 0.4, 1, alpha=0.08))
        c.setFont(FONT_BOLD, 56)
        c.drawRightString(self.width, 6, self.number)
        c.restoreState()
        c.setFont(FONT_BOLD, 22)
        c.setFillColor(ELECTRIC_BLUE)
        c.drawString(0, 16, self.title)
        c.setStrokeColor(ELECTRIC_BLUE)
        c.setLineWidth(2)
        c.line(0, 10, 60, 10)


class GaugeChart(Flowable):
    def __init__(self, score, max_score=100, radius=55, show_label=True):
        super().__init__()
        self.score = score
        self.max_score = max_score
        self.radius = radius
        self.show_label = show_label
        self.width = CONTENT_WIDTH
        self.height = radius + 115

    def draw(self):
        c = self.canv
        cx = self.width / 2
        cy = 90
        _draw_gauge(
            c,
            cx,
            cy,
            self.radius,
            self.score,
            self.max_score,
            line_w=14,
            score_font_size=34,
            score_color=DARK_TEXT,
        )
        if self.show_label:
            label, color = _score_label(self.score)
            # Badge positioned well below "/100" to avoid overlap
            _draw_badge(c, cx, 10, label, color)


class HorizontalBarChart(Flowable):
    def __init__(self, data, title="", bar_height=20, max_width=300):
        super().__init__()
        self.data = data
        self.title = title
        self.bar_height = bar_height
        self.max_width = max_width
        self.spacing = 8
        n = len(data)
        title_h = 22 if title else 0
        self.width = CONTENT_WIDTH
        self.height = title_h + n * (bar_height + self.spacing) + 8

    def draw(self):
        c = self.canv
        y = self.height - 8
        if self.title:
            c.setFont(FONT_BOLD, 11)
            c.setFillColor(DARK_TEXT)
            c.drawString(0, y, self.title)
            y -= 22
        max_val = max(v for _, v in self.data) if self.data else 1
        label_w = 100
        bar_area = self.max_width
        for label, val in self.data:
            bw = (val / max_val) * bar_area
            c.setFont(FONT_REGULAR, 9)
            c.setFillColor(DARK_TEXT)
            c.drawString(0, y + 4, label)
            c.setFillColor(ELECTRIC_BLUE)
            c.roundRect(label_w, y, bw, self.bar_height - 4, 3, fill=1, stroke=0)
            c.setFont(FONT_BOLD, 9)
            c.setFillColor(DARK_TEXT)
            c.drawString(label_w + bw + 8, y + 4, str(val))
            y -= self.bar_height + self.spacing


class LineChart(Flowable):
    def __init__(
        self,
        data,
        chart_width=None,
        chart_height=120,
        y_min=70,
        y_max=100,
        ref_line=None,
        ref_label=None,
        line_color=None,
        fill=True,
        title=None,
    ):
        super().__init__()
        self.data = data
        self.chart_width = chart_width or CONTENT_WIDTH
        self.chart_height = chart_height
        self.y_min = y_min
        self.y_max = y_max
        self.ref_line = ref_line
        self.ref_label = ref_label
        self.line_color = line_color or ELECTRIC_BLUE
        self.fill = fill
        self.title = title
        self.width = self.chart_width
        title_h = 18 if title else 0
        self.height = chart_height + 30 + title_h

    def draw(self):
        c = self.canv
        cw, ch = self.chart_width, self.chart_height
        ox, oy = 35, 18
        pw, ph = cw - 60, ch - 10
        if self.title:
            c.setFont(FONT_BOLD, 10)
            c.setFillColor(DARK_TEXT)
            c.drawString(0, self.height - 12, self.title)
        y_range = self.y_max - self.y_min
        if y_range == 0:
            y_range = 1
        c.setFont(FONT_REGULAR, 7)
        c.setFillColor(MUTED_TEXT)
        for i in range(5):
            val = self.y_min + y_range * i / 4
            yy = oy + ph * i / 4
            c.drawRightString(ox - 4, yy - 3, f"{val:.0f}")
            c.setStrokeColor(LIGHT_GRAY_BG)
            c.setLineWidth(0.3)
            c.line(ox, yy, ox + pw, yy)
        c.setStrokeColor(BORDER_GRAY)
        c.setLineWidth(0.5)
        c.line(ox, oy, ox, oy + ph)
        c.line(ox, oy, ox + pw, oy)
        n = len(self.data)
        c.setFont(FONT_REGULAR, 7)
        c.setFillColor(MUTED_TEXT)
        for i in range(0, n, 5):
            xx = ox + pw * i / (n - 1) if n > 1 else ox
            c.drawCentredString(xx, oy - 10, str(i + 1))
        if self.ref_line is not None:
            ry = oy + ph * (self.ref_line - self.y_min) / y_range
            c.setDash(3, 3)
            c.setStrokeColor(STATUS_ORANGE)
            c.setLineWidth(0.8)
            c.line(ox, ry, ox + pw, ry)
            c.setDash()
            if self.ref_label:
                c.setFont(FONT_REGULAR, 7)
                c.setFillColor(STATUS_ORANGE)
                c.drawString(ox + pw + 4, ry - 3, self.ref_label)
        points = []
        for i, val in enumerate(self.data):
            xx = ox + pw * i / (n - 1) if n > 1 else ox
            yy = oy + ph * (val - self.y_min) / y_range
            points.append((xx, yy))
        if self.fill and points:
            p = c.beginPath()
            p.moveTo(points[0][0], oy)
            for x, y in points:
                p.lineTo(x, y)
            p.lineTo(points[-1][0], oy)
            p.close()
            c.saveState()
            c.setFillColor(Color(0, 0.4, 1, alpha=0.08))
            c.drawPath(p, fill=1, stroke=0)
            c.restoreState()
        if points:
            p = c.beginPath()
            p.moveTo(*points[0])
            for x, y in points[1:]:
                p.lineTo(x, y)
            c.setStrokeColor(self.line_color)
            c.setLineWidth(1.8)
            c.drawPath(p, fill=0, stroke=1)
        if points:
            min_idx = min(range(len(self.data)), key=lambda i: self.data[i])
            c.setFillColor(STATUS_RED)
            c.circle(points[min_idx][0], points[min_idx][1], 3.5, fill=1, stroke=0)


class Sparkline(Flowable):
    def __init__(
        self,
        data,
        spark_width=None,
        spark_height=50,
        line_color=None,
        highlight_min=True,
        title=None,
    ):
        super().__init__()
        self.data = data
        self.spark_width = spark_width or CONTENT_WIDTH
        self.spark_height = spark_height
        self.line_color = line_color or STATUS_GREEN
        self.highlight_min = highlight_min
        self.title = title
        self.width = self.spark_width
        title_h = 20 if title else 0
        self.height = spark_height + title_h + 8

    def draw(self):
        c = self.canv
        w, h = self.spark_width, self.spark_height
        y_offset = 4
        if self.title:
            c.setFont(FONT_BOLD, 10)
            c.setFillColor(DARK_TEXT)
            c.drawString(0, self.height - 14, self.title)
        y_min_val = min(self.data) - 0.2
        y_max_val = max(self.data) + 0.2
        y_range = y_max_val - y_min_val or 1
        n = len(self.data)
        points = []
        for i, val in enumerate(self.data):
            xx = 10 + (w - 20) * i / (n - 1) if n > 1 else w / 2
            yy = y_offset + h * (val - y_min_val) / y_range
            points.append((xx, yy))
        if points:
            p = c.beginPath()
            p.moveTo(points[0][0], y_offset)
            for x, y in points:
                p.lineTo(x, y)
            p.lineTo(points[-1][0], y_offset)
            p.close()
            c.saveState()
            c.setFillColor(Color(0, 0.78, 0.33, alpha=0.06))
            c.drawPath(p, fill=1, stroke=0)
            c.restoreState()
        if points:
            p = c.beginPath()
            p.moveTo(*points[0])
            for x, y in points[1:]:
                p.lineTo(x, y)
            c.setStrokeColor(self.line_color)
            c.setLineWidth(1.8)
            c.drawPath(p, fill=0, stroke=1)
        if self.highlight_min and points:
            min_idx = min(range(len(self.data)), key=lambda i: self.data[i])
            c.setFillColor(STATUS_RED)
            c.circle(points[min_idx][0], points[min_idx][1], 4, fill=1, stroke=0)
            c.setFont(FONT_REGULAR, 7)
            c.setFillColor(STATUS_RED)
            c.drawCentredString(
                points[min_idx][0],
                points[min_idx][1] - 10,
                f"{self.data[min_idx]:.1f}%",
            )


class KPIBoxes(Flowable):
    def __init__(self, kpis, box_height=55):
        super().__init__()
        self.kpis = kpis
        self.box_height = box_height
        self.width = CONTENT_WIDTH
        self.height = box_height

    def draw(self):
        c = self.canv
        n = len(self.kpis)
        gap = 10
        bw = (self.width - gap * (n - 1)) / n
        for i, (val, label) in enumerate(self.kpis):
            x = i * (bw + gap)
            c.setFillColor(LIGHT_GRAY_BG)
            c.roundRect(x, 0, bw, self.box_height, 4, fill=1, stroke=0)
            c.setFont(FONT_BOLD, 22)
            c.setFillColor(ELECTRIC_BLUE)
            c.drawCentredString(x + bw / 2, 22, str(val))
            c.setFont(FONT_REGULAR, 8)
            c.setFillColor(MUTED_TEXT)
            c.drawCentredString(x + bw / 2, 8, label)


class StatusBoxes(Flowable):
    def __init__(self, items, box_height=55):
        super().__init__()
        self.items = items
        self.box_height = box_height
        self.width = CONTENT_WIDTH
        self.height = box_height

    def draw(self):
        c = self.canv
        n = len(self.items)
        gap = 10
        bw = (self.width - gap * (n - 1)) / n
        for i, (val, label, bg, tc) in enumerate(self.items):
            x = i * (bw + gap)
            c.setFillColor(bg)
            c.roundRect(x, 0, bw, self.box_height, 4, fill=1, stroke=0)
            c.setFont(FONT_BOLD, 26)
            c.setFillColor(tc)
            c.drawCentredString(x + bw / 2, 22, str(val))
            c.setFont(FONT_REGULAR, 9)
            c.setFillColor(DARK_TEXT)
            c.drawCentredString(x + bw / 2, 8, label)


class InfoBox(Flowable):
    def __init__(self, lines, border_color=None, bg_color=None, box_width=None):
        super().__init__()
        self.lines = lines
        self.border_color = border_color or ELECTRIC_BLUE
        self.bg_color = bg_color or LIGHT_GRAY_BG
        self.box_width = box_width or CONTENT_WIDTH
        line_h = 16
        self.box_height = max(len(lines) * line_h + 16, 40)
        self.width = self.box_width
        self.height = self.box_height

    def draw(self):
        c = self.canv
        c.setFillColor(self.bg_color)
        c.roundRect(0, 0, self.box_width, self.box_height, 3, fill=1, stroke=0)
        c.setFillColor(self.border_color)
        c.rect(0, 0, 4, self.box_height, fill=1, stroke=0)
        y = self.box_height - 14
        max_w = self.box_width - 24
        for text, font, size, color in self.lines:
            c.setFont(font, size)
            c.setFillColor(color)
            display = text
            while c.stringWidth(display, font, size) > max_w and len(display) > 10:
                display = display[:-1]
            c.drawString(14, y, display)
            y -= 16


class RecommendationCard(Flowable):
    def __init__(self, number, title, description, priority, priority_color, prazo, setor):
        super().__init__()
        self.number = number
        self.title = title
        self.description = description
        self.priority = priority
        self.priority_color = priority_color
        self.prazo = prazo
        self.setor = setor
        self.width = CONTENT_WIDTH
        self.height = 70

    def draw(self):
        c = self.canv
        c.setFillColor(LIGHT_GRAY_BG)
        c.roundRect(0, 0, self.width, self.height, 4, fill=1, stroke=0)
        c.setFillColor(self.priority_color)
        c.rect(0, 0, 4, self.height, fill=1, stroke=0)
        c.setFont(FONT_BOLD, 20)
        c.setFillColor(ELECTRIC_BLUE)
        c.drawString(14, self.height - 28, str(self.number))
        c.setFont(FONT_BOLD, 9.5)
        c.setFillColor(DARK_TEXT)
        max_tw = self.width - 60
        t = self.title
        if c.stringWidth(t, FONT_BOLD, 9.5) > max_tw:
            while c.stringWidth(t + "...", FONT_BOLD, 9.5) > max_tw:
                t = t[:-1]
            t += "..."
        c.drawString(44, self.height - 17, t)
        c.setFont(FONT_REGULAR, 8)
        c.setFillColor(MUTED_TEXT)
        max_dw = self.width - 60
        d = self.description
        line1 = d[:100]
        while c.stringWidth(line1, FONT_REGULAR, 8) > max_dw and len(line1) > 10:
            line1 = line1[:-1]
        c.drawString(44, self.height - 31, line1)
        if len(d) > len(line1):
            line2 = d[len(line1) : len(line1) + 100]
            while c.stringWidth(line2, FONT_REGULAR, 8) > max_dw and len(line2) > 10:
                line2 = line2[:-1]
            c.drawString(44, self.height - 43, line2)
        tag_y = 6
        _draw_small_badge(c, 44, tag_y, self.priority, self.priority_color)
        badge_w = c.stringWidth(self.priority, FONT_BOLD, 7) + 18
        c.setFont(FONT_REGULAR, 7)
        c.setFillColor(MUTED_TEXT)
        c.drawString(44 + badge_w + 4, tag_y + 3, f"Prazo: {self.prazo}")
        c.drawString(44 + badge_w + 100, tag_y + 3, f"Setor: {self.setor}")


class LGPDChecklist(Flowable):
    """Checklist visual com circulos desenhados (evita problemas de glifo)."""

    def __init__(self, items):
        super().__init__()
        self.items = items
        self.width = CONTENT_WIDTH
        self.line_h = 20
        self.height = len(items) * self.line_h + 4

    def draw(self):
        c = self.canv
        y = self.height - self.line_h + 2
        for ok, text in self.items:
            if ok:
                c.setFillColor(STATUS_GREEN)
                c.circle(8, y + 5, 6, fill=1, stroke=0)
                c.setFillColor(HexColor("#FFFFFF"))
                c.setFont(FONT_BOLD, 8)
                c.drawCentredString(8, y + 2, "V")
            else:
                c.setFillColor(STATUS_ORANGE)
                c.circle(8, y + 5, 6, fill=1, stroke=0)
                c.setFillColor(HexColor("#FFFFFF"))
                c.setFont(FONT_BOLD, 9)
                c.drawCentredString(8, y + 2, "!")
            c.setFont(FONT_REGULAR, 9.5)
            c.setFillColor(DARK_TEXT)
            c.drawString(20, y + 1, text)
            y -= self.line_h


# ==============================================================================
# HELPERS - DATA EXTRACTION
# ==============================================================================
def _safe(val, default="--"):
    """Return val if truthy, else default string."""
    if val is None:
        return default
    return str(val)


def _safe_float(val, decimals=2, default="--"):
    """Format a float safely."""
    if val is None:
        return default
    try:
        return f"{float(val):.{decimals}f}"
    except (ValueError, TypeError):
        return default


def _get_section(report, key):
    """Find a section dict by key in report.sections list."""
    sections = report.sections or []
    for s in sections:
        if isinstance(s, dict) and s.get("key") == key:
            return s
    return None


def _section_enabled(report, key):
    """Check if a section is enabled (default True if not found)."""
    s = _get_section(report, key)
    if s is None:
        return True
    return s.get("enabled", True)


def _section_content(report, key):
    """Get section content text (markdown stripped), or None if empty."""
    s = _get_section(report, key)
    if s and s.get("content"):
        return _strip_markdown(s["content"])
    return None


def _format_date(dt):
    """Format a datetime to dd/mm/yyyy safely."""
    if dt is None:
        return "--"
    if isinstance(dt, str):
        return dt
    try:
        return dt.strftime("%d/%m/%Y")
    except Exception:
        return str(dt)


def _severity_color(severity):
    """Map CVE severity string to a color."""
    s = (severity or "").lower()
    if s == "critical":
        return STATUS_RED
    elif s == "high":
        return STATUS_ORANGE
    elif s == "medium":
        return HexColor("#F59E0B")
    return STATUS_GREEN


def _severity_label(severity):
    """Map CVE severity string to a Portuguese label."""
    s = (severity or "").lower()
    mapping = {
        "critical": "Crítica",
        "high": "Alta",
        "medium": "Média",
        "low": "Baixa",
    }
    return mapping.get(s, severity or "N/A")


def _now_brt():
    """Return current datetime in BRT (UTC-3)."""
    return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3)))


# ==============================================================================
# PAGINA 1 - CAPA
# ==============================================================================
def _build_cover(c, report):
    """Draw the cover page on a raw canvas."""
    c.setFillColor(ORBIT_NAVY)
    c.rect(0, 0, WIDTH, HEIGHT, fill=1, stroke=0)
    center_x = WIDTH / 2

    # Logo CYPHRON
    y = HEIGHT - 130
    c.setFont(FONT_BOLD, 28)
    c.setFillColor(ELECTRIC_BLUE)
    logo = "CYPHRON"
    spacing = 5
    total_w = sum(c.stringWidth(ch, FONT_BOLD, 28) for ch in logo)
    total_w += spacing * (len(logo) - 1)
    sx = center_x - total_w / 2
    for ch in logo:
        c.drawString(sx, y, ch)
        sx += c.stringWidth(ch, FONT_BOLD, 28) + spacing

    y -= 18
    c.setStrokeColor(ELECTRIC_BLUE)
    c.setLineWidth(2)
    c.line(center_x - 40, y, center_x + 40, y)

    y -= 20
    c.setFont(FONT_REGULAR, 10)
    c.setFillColor(MUTED_TEXT)
    c.drawCentredString(center_x, y, "Security Monitoring Platform")

    # Client name
    client_name = "Cliente"
    try:
        if report.client and report.client.name:
            client_name = report.client.name
    except Exception:
        pass

    y -= 60
    c.setFont(FONT_REGULAR, 9)
    c.setFillColor(MUTED_TEXT)
    c.drawCentredString(center_x, y, "CLIENTE")
    y -= 28
    c.setFont(FONT_BOLD, 20)
    c.setFillColor(HexColor("#FFFFFF"))
    c.drawCentredString(center_x, y, client_name)

    # Report title and period
    y -= 55
    c.setFont(FONT_REGULAR, 16)
    c.setFillColor(HexColor("#FFFFFF"))
    c.drawCentredString(center_x, y, "Relatório de Segurança Mensal")
    y -= 24
    c.setFont(FONT_REGULAR, 12)
    c.setFillColor(MUTED_TEXT)
    period_start = _format_date(report.period_start)
    period_end = _format_date(report.period_end)
    c.drawCentredString(center_x, y, f"{period_start} a {period_end}")

    # Gauge
    score = report.security_score or 0
    gauge_y = y - 170
    _draw_gauge(
        c,
        center_x,
        gauge_y,
        80,
        score,
        100,
        line_w=16,
        score_font_size=48,
        score_color=HexColor("#FFFFFF"),
        sub_font_size=16,
    )
    label, label_color = _score_label(score)
    _draw_badge(c, center_x, gauge_y - 80, label, label_color)

    # Footer
    now_str = _now_brt().strftime("%d/%m/%Y às %H:%M")
    c.setFont(FONT_REGULAR, 9)
    c.setFillColor(MUTED_TEXT)
    c.drawCentredString(center_x, 65, f"Gerado em {now_str}")
    c.setFont(FONT_REGULAR, 8)
    now_year = _now_brt().year
    c.drawCentredString(
        center_x, 48, f"(c) {now_year} Cyphron. Todos os direitos reservados."
    )


# ==============================================================================
# HEADER E FOOTER (paginas 2-14)
# ==============================================================================
def _make_header_footer_func(client_name, total_pages=14):
    """Return a header/footer callback bound to a specific client name."""

    def header_footer(canvas_obj, doc):
        canvas_obj.saveState()
        canvas_obj.setFont(FONT_BOLD, 12)
        canvas_obj.setFillColor(ELECTRIC_BLUE)
        canvas_obj.drawString(MARGIN_LEFT, HEIGHT - 40, "CYPHRON")
        canvas_obj.setFont(FONT_REGULAR, 10)
        canvas_obj.setFillColor(MUTED_TEXT)
        canvas_obj.drawRightString(WIDTH - MARGIN_RIGHT, HEIGHT - 40, client_name)
        canvas_obj.setStrokeColor(BORDER_GRAY)
        canvas_obj.setLineWidth(0.5)
        canvas_obj.line(MARGIN_LEFT, HEIGHT - 50, WIDTH - MARGIN_RIGHT, HEIGHT - 50)
        canvas_obj.setStrokeColor(BORDER_GRAY)
        canvas_obj.line(MARGIN_LEFT, 45, WIDTH - MARGIN_RIGHT, 45)
        canvas_obj.setFont(FONT_REGULAR, 8)
        canvas_obj.setFillColor(MUTED_TEXT)
        canvas_obj.drawString(
            MARGIN_LEFT, 32, "Gerado por Cyphron - Confidencial"
        )
        canvas_obj.drawRightString(
            WIDTH - MARGIN_RIGHT,
            32,
            f"Página {doc.page + 1} de {total_pages}",
        )
        canvas_obj.restoreState()

    return header_footer


# ==============================================================================
# STORY BUILDER (paginas 2-14) using real data
# ==============================================================================
def _build_story(report, report_data):
    """Build the platypus story (pages 2-14) from real data."""
    story = []
    cw = CONTENT_WIDTH

    # Extract commonly used data with safe defaults
    score = report.security_score or 0
    breakdown = report.score_breakdown or {}
    raw_cats = breakdown.get("categories", {})
    categories = list(raw_cats.values()) if isinstance(raw_cats, dict) else raw_cats
    penalties = breakdown.get("penalties", [])

    uptime_data = report_data.get("uptime", {})
    ssl_data = report_data.get("ssl", {})
    domain_data = report_data.get("domain", {})
    blacklist_data = report_data.get("blacklist", {})
    cves_data = report_data.get("cves", {})
    logs_data = report_data.get("logs", {})
    cloudflare_data = report_data.get("cloudflare") or {}
    ai_summaries = report_data.get("ai_summaries", {})
    score_trend = report_data.get("score_trend", [])

    client_name = "Cliente"
    try:
        if report.client and report.client.name:
            client_name = report.client.name
    except Exception:
        pass

    period_start = _format_date(report.period_start)
    period_end = _format_date(report.period_end)

    # =========================================================================
    # PAGE 2 - SUMARIO
    # =========================================================================
    story.append(Spacer(1, 6))
    story.append(Paragraph("Sumário", STYLE_SECTION_TITLE))
    story.append(Spacer(1, 10))
    sections_toc = [
        ("01", "Resumo Executivo", "3"),
        ("02", "Security Score", "4"),
        ("03", "Uptime", "5"),
        ("04", "SSL", "6"),
        ("05", "Domínio", "7"),
        ("06", "CVEs", "8"),
        ("07", "Logs", "9"),
        ("08", "Blacklist", "10"),
        ("09", "Cloudflare", "11"),
        ("10", "LGPD", "12"),
        ("11", "Resumo IA", "13"),
        ("12", "Recomendações", "14"),
    ]
    toc_num = ParagraphStyle(
        "TN", fontName=FONT_BOLD, fontSize=12, leading=28, textColor=ELECTRIC_BLUE
    )
    toc_txt = ParagraphStyle(
        "TT", fontName=FONT_REGULAR, fontSize=12, leading=28, textColor=DARK_TEXT
    )
    toc_pg = ParagraphStyle(
        "TP",
        fontName=FONT_REGULAR,
        fontSize=12,
        leading=28,
        textColor=MUTED_TEXT,
        alignment=TA_RIGHT,
    )
    for num, title, page in sections_toc:
        dots = "  " + "- " * 30
        t = Table(
            [
                [
                    Paragraph(num, toc_num),
                    Paragraph(title + dots, toc_txt),
                    Paragraph(page, toc_pg),
                ]
            ],
            colWidths=[35, cw - 70, 35],
        )
        t.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("TOPPADDING", (0, 0), (-1, -1), 1),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ]
            )
        )
        story.append(t)
    story.append(PageBreak())

    # =========================================================================
    # PAGE 3 - RESUMO EXECUTIVO
    # =========================================================================
    story.append(SectionHeader("01", "Resumo Executivo"))
    story.append(Spacer(1, 14))

    exec_content = _section_content(report, "executive_summary")
    if exec_content:
        # Split by double newline for paragraphs, or use as single block
        paragraphs = [p.strip() for p in exec_content.split("\n\n") if p.strip()]
        if not paragraphs:
            paragraphs = [exec_content]
        for txt in paragraphs:
            story.append(Paragraph(txt, STYLE_BODY))
            story.append(Spacer(1, 4))
    else:
        # Build a summary from available data
        uptime_pct = uptime_data.get("percentage", 0)
        cve_summary = cves_data.get("summary", {})
        total_cves = sum(cve_summary.values()) if cve_summary else 0
        bl_status = blacklist_data.get("status", "clean")

        summary_texts = [
            (
                f"Durante o período de {period_start} a {period_end}, a infraestrutura "
                f"web de {client_name} apresentou score de segurança de {score}/100. "
                f"A disponibilidade registrada foi de {_safe_float(uptime_pct)}%."
            ),
            (
                f"Foram identificadas {total_cves} vulnerabilidades CVE no período. "
                f"O status de blacklist encontra-se: {bl_status.upper()}."
            ),
        ]
        for txt in summary_texts:
            story.append(Paragraph(txt, STYLE_BODY))
            story.append(Spacer(1, 4))

    story.append(Spacer(1, 16))
    story.append(
        InfoBox(
            [
                ("Analista responsável", FONT_REGULAR, 9, MUTED_TEXT),
                ("Análise gerada pela Cyphron AI", FONT_BOLD, 11, DARK_TEXT),
            ]
        )
    )
    story.append(PageBreak())

    # =========================================================================
    # PAGE 4 - SECURITY SCORE
    # =========================================================================
    story.append(SectionHeader("02", "Security Score"))
    story.append(Spacer(1, 6))
    story.append(GaugeChart(score, radius=50))
    story.append(Spacer(1, 6))

    # Score trend chart
    if score_trend and len(score_trend) >= 2:
        trend_scores = [item.get("score", 0) for item in score_trend]
        y_min_trend = max(min(trend_scores) - 10, 0)
        y_max_trend = min(max(trend_scores) + 10, 100)
        story.append(
            LineChart(
                trend_scores,
                chart_height=100,
                y_min=y_min_trend,
                y_max=y_max_trend,
                ref_line=80,
                ref_label="Mínimo aceitável",
                title="Tendência do Score — Últimos 30 dias",
            )
        )
        story.append(Spacer(1, 8))

    # Categories table
    story.append(Paragraph("<b>Categorias do Score</b>", STYLE_BODY))
    story.append(Spacer(1, 4))

    if categories:
        cat_table_data = [["Categoria", "Score", "Peso (%)", "Status"]]
        for cat in categories:
            cat_score = cat.get("score", 0)
            cat_weight = cat.get("weight", 0)
            weight_pct = f"{int(cat_weight * 100)}" if cat_weight < 1 else str(int(cat_weight))
            if cat_score >= 80:
                status = _status_dot("Bom", STATUS_GREEN)
            elif cat_score >= 60:
                status = _status_dot("Atenção", STATUS_ORANGE)
            else:
                status = _status_dot("Crítico", STATUS_RED)
            cat_table_data.append(
                [cat.get("name", "N/A"), str(cat_score), weight_pct, status]
            )
        story.append(
            _make_table(
                cat_table_data,
                [cw * 0.35, cw * 0.12, cw * 0.14, cw * 0.39],
            )
        )
    else:
        story.append(Paragraph("Sem dados de categorias para este período.", STYLE_MUTED))

    story.append(Spacer(1, 10))

    # Penalties
    if penalties:
        penalty_lines = [("Penalidades Ativas", FONT_BOLD, 10, STATUS_ORANGE)]
        for pen in penalties[:5]:
            reason = pen.get("reason", "Penalidade")
            points = pen.get("points", 0)
            penalty_lines.append(
                (f"{reason} -> -{points} pontos", FONT_REGULAR, 9, DARK_TEXT)
            )
        story.append(
            InfoBox(penalty_lines, border_color=STATUS_ORANGE, bg_color=BG_ORANGE_LIGHT)
        )

    story.append(PageBreak())

    # =========================================================================
    # PAGE 5 - UPTIME
    # =========================================================================
    story.append(SectionHeader("03", "Uptime"))
    story.append(Spacer(1, 20))

    uptime_pct = uptime_data.get("percentage", 0)
    avg_response = uptime_data.get("avg_response_ms")
    sparkline_raw = uptime_data.get("sparkline", [])
    # sparkline may be list of dicts {"time": str, "ms": float} or list of floats
    if sparkline_raw and isinstance(sparkline_raw[0], dict):
        sparkline_data = [item.get("ms", 0) for item in sparkline_raw]
    else:
        sparkline_data = sparkline_raw

    story.append(Paragraph(f"{_safe_float(uptime_pct)}%", STYLE_KPI))
    story.append(Paragraph("Disponibilidade no período", STYLE_KPI_LABEL))
    story.append(Spacer(1, 24))

    if sparkline_data and len(sparkline_data) >= 2:
        story.append(
            Sparkline(
                sparkline_data,
                spark_height=50,
                line_color=STATUS_GREEN,
                title="Uptime diário — 30 dias",
            )
        )
        story.append(Spacer(1, 20))

    # Response time info
    if avg_response is not None:
        story.append(
            InfoBox(
                [
                    ("Tempo medio de resposta", FONT_BOLD, 10, DARK_TEXT),
                    (
                        f"{_safe_float(avg_response, 0)} ms",
                        FONT_REGULAR,
                        9,
                        ELECTRIC_BLUE,
                    ),
                ]
            )
        )
        story.append(Spacer(1, 10))

    # Section content (may have incident details)
    uptime_content = _section_content(report, "uptime")
    if uptime_content:
        story.append(Paragraph("<b>Detalhes</b>", STYLE_BODY))
        story.append(Spacer(1, 4))
        for line in uptime_content.split("\n"):
            line = line.strip()
            if line:
                story.append(Paragraph(line, STYLE_BODY))

    story.append(PageBreak())

    # =========================================================================
    # PAGE 6 - SSL
    # =========================================================================
    story.append(SectionHeader("04", "Certificados SSL/TLS"))
    story.append(Spacer(1, 12))

    ssl_days = ssl_data.get("days_remaining")
    ssl_details = ssl_data.get("details", {})

    if ssl_details or ssl_days is not None:
        # Build SSL table from details
        ssl_table_data = [["Domínio", "Emissor", "Expiração", "Dias Rest.", "Status"]]

        domain_name = ssl_details.get("domain", ssl_details.get("common_name", "N/A"))
        issuer = ssl_details.get("issuer", "N/A")
        expiry = ssl_details.get("expiry_date", ssl_details.get("not_after", "N/A"))
        days_rem = ssl_days if ssl_days is not None else ssl_details.get("days_remaining", "N/A")

        if days_rem is not None and isinstance(days_rem, (int, float)):
            if days_rem > 30:
                ssl_status = _status_dot("Valido", STATUS_GREEN)
            elif days_rem > 0:
                ssl_status = _status_dot("Expirando", STATUS_ORANGE)
            else:
                ssl_status = _status_dot("Expirado", STATUS_RED)
        else:
            ssl_status = _status_dot("N/A", MUTED_TEXT)

        ssl_table_data.append(
            [str(domain_name), str(issuer), str(expiry), str(days_rem), ssl_status]
        )

        story.append(
            _make_table(
                ssl_table_data,
                [cw * 0.25, cw * 0.20, cw * 0.20, cw * 0.12, cw * 0.23],
            )
        )
        story.append(Spacer(1, 16))

        # Protocol info
        protocol = ssl_details.get("protocol", ssl_details.get("tls_version"))
        cipher = ssl_details.get("cipher")
        info_parts = []
        if protocol:
            info_parts.append(f"Protocolo: {protocol}")
        if cipher:
            info_parts.append(f"Cipher: {cipher}")
        if info_parts:
            story.append(
                InfoBox(
                    [(" | ".join(info_parts), FONT_REGULAR, 8, DARK_TEXT)],
                )
            )
    else:
        story.append(Paragraph("Sem dados SSL para este período.", STYLE_MUTED))

    # Section content override
    ssl_content = _section_content(report, "ssl")
    if ssl_content:
        story.append(Spacer(1, 10))
        story.append(Paragraph(ssl_content, STYLE_BODY))

    story.append(PageBreak())

    # =========================================================================
    # PAGE 7 - DOMINIO
    # =========================================================================
    story.append(SectionHeader("05", "Monitoramento de Domínios"))
    story.append(Spacer(1, 12))

    domain_days = domain_data.get("days_remaining")
    domain_details = domain_data.get("details", {})

    if domain_details or domain_days is not None:
        domain_table_data = [["Domínio", "Registrador", "Expiração", "Dias Rest.", "Status"]]

        d_name = domain_details.get("domain", "N/A")
        registrar = domain_details.get("registrar", "N/A")
        d_expiry = domain_details.get("expiry_date", domain_details.get("expiration_date", "N/A"))
        d_days = domain_days if domain_days is not None else domain_details.get("days_remaining", "N/A")

        if d_days is not None and isinstance(d_days, (int, float)):
            if d_days > 30:
                d_status = _status_dot("Ativo", STATUS_GREEN)
            elif d_days > 0:
                d_status = _status_dot("Expirando", STATUS_ORANGE)
            else:
                d_status = _status_dot("Expirado", STATUS_RED)
        else:
            d_status = _status_dot("N/A", MUTED_TEXT)

        domain_table_data.append(
            [str(d_name), str(registrar), str(d_expiry), str(d_days), d_status]
        )

        story.append(
            _make_table(
                domain_table_data,
                [cw * 0.25, cw * 0.20, cw * 0.20, cw * 0.12, cw * 0.23],
            )
        )
        story.append(Spacer(1, 16))

        # WHOIS info box
        whois_lines = []
        nameservers = domain_details.get("nameservers", domain_details.get("dns"))
        owner = domain_details.get("owner", domain_details.get("registrant"))
        if owner:
            whois_lines.append((f"Titular: {owner}", FONT_REGULAR, 8, DARK_TEXT))
        if nameservers:
            if isinstance(nameservers, list):
                ns_str = ", ".join(nameservers[:4])
            else:
                ns_str = str(nameservers)
            whois_lines.append((f"DNS: {ns_str}", FONT_REGULAR, 8, DARK_TEXT))
        dnssec = domain_details.get("dnssec")
        if dnssec:
            whois_lines.append((f"DNSSEC: {dnssec}", FONT_REGULAR, 8, DARK_TEXT))

        if whois_lines:
            whois_lines.insert(0, (f"WHOIS — {d_name}", FONT_BOLD, 10, DARK_TEXT))
            story.append(InfoBox(whois_lines))
    else:
        story.append(Paragraph("Sem dados de domínio para este período.", STYLE_MUTED))

    # Section content override
    domain_content = _section_content(report, "domain")
    if domain_content:
        story.append(Spacer(1, 10))
        story.append(Paragraph(domain_content, STYLE_BODY))

    story.append(PageBreak())

    # =========================================================================
    # PAGE 8 - CVEs
    # =========================================================================
    story.append(SectionHeader("06", "Vulnerabilidades (CVEs)"))
    story.append(Spacer(1, 8))

    cve_summary = cves_data.get("summary", {})
    cve_findings = cves_data.get("findings", [])

    # Summary cards
    critical_count = cve_summary.get("critical", 0)
    high_count = cve_summary.get("high", 0)
    medium_count = cve_summary.get("medium", 0)
    low_count = cve_summary.get("low", 0)

    story.append(
        StatusBoxes(
            [
                (str(critical_count), "Críticas", BG_RED_LIGHT, STATUS_RED),
                (str(high_count), "Altas", BG_ORANGE_LIGHT, STATUS_ORANGE),
                (str(medium_count), "Médias", BG_ORANGE_LIGHT, HexColor("#F59E0B")),
                (str(low_count), "Baixas", BG_GREEN_LIGHT, STATUS_GREEN),
            ]
        )
    )
    story.append(Spacer(1, 12))

    if cve_findings:
        cve_table_data = [["CVE ID", "CVSS", "Severidade", "Descrição"]]
        for finding in cve_findings[:10]:  # Limit to 10 rows to fit on page
            cve_id = finding.get("cve_id", "N/A")
            cvss = _safe_float(finding.get("cvss_score"), 1, "N/A")
            severity = finding.get("cvss_severity", "N/A")
            sev_label = _severity_label(severity)
            desc = finding.get("description", "")
            # Truncate description for table
            if len(desc) > 60:
                desc = desc[:57] + "..."
            cve_table_data.append([cve_id, cvss, sev_label, desc])

        story.append(
            _make_table(
                cve_table_data,
                [cw * 0.20, cw * 0.08, cw * 0.14, cw * 0.58],
            )
        )
    else:
        story.append(
            Paragraph("Nenhuma vulnerabilidade CVE identificada no período.", STYLE_MUTED)
        )

    # Technologies
    techs = cves_data.get("technologies", [])
    if techs:
        story.append(Spacer(1, 12))
        story.append(Paragraph("<b>Tecnologias Detectadas</b>", STYLE_BODY))
        story.append(Spacer(1, 4))
        tech_table = [["Nome", "Versao", "Categoria"]]
        for tech in techs[:8]:
            tech_table.append(
                [
                    tech.get("name", "N/A"),
                    tech.get("version", "N/A"),
                    tech.get("category", "N/A"),
                ]
            )
        story.append(
            _make_table(tech_table, [cw * 0.35, cw * 0.25, cw * 0.40])
        )

    story.append(PageBreak())

    # =========================================================================
    # PAGE 9 - LOGS
    # =========================================================================
    story.append(SectionHeader("07", "Análise de Logs e Detecções"))
    story.append(Spacer(1, 8))

    detection_counts = logs_data.get("detection_counts", {})
    recent_detections = logs_data.get("recent_detections", [])

    # Determine if detection_counts uses severity keys or type keys
    severity_keys = {"critical", "high", "medium", "low"}
    is_severity_format = bool(set(detection_counts.keys()) & severity_keys)

    if is_severity_format:
        total_events = sum(detection_counts.values())
        kpi_items = [
            (str(total_events), "Total de eventos"),
            (str(detection_counts.get("critical", 0)), "Críticos"),
            (str(detection_counts.get("high", 0)), "Altos"),
        ]
    else:
        total_events = sum(detection_counts.values())
        kpi_items = [
            (str(total_events), "Total de eventos"),
            (str(len(detection_counts)), "Tipos detectados"),
            (str(len(recent_detections)), "Detecções recentes"),
        ]

    story.append(KPIBoxes(kpi_items))
    story.append(Spacer(1, 16))

    # Bar chart of detection counts
    if detection_counts:
        # Sort by value, top 5
        sorted_counts = sorted(detection_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        if sorted_counts and any(v > 0 for _, v in sorted_counts):
            bar_data = [(k.replace("_", " ").title(), v) for k, v in sorted_counts if v > 0]
            if bar_data:
                story.append(
                    HorizontalBarChart(bar_data, title="Eventos por tipo")
                )
                story.append(Spacer(1, 14))

    # Recent detections table
    if recent_detections:
        story.append(Paragraph("<b>Detecções Recentes</b>", STYLE_BODY))
        story.append(Spacer(1, 4))
        det_table = [["Tipo", "Severidade", "IP Origem", "Qtd."]]
        for det in recent_detections[:8]:
            det_type = det.get("detection_type", "N/A")
            if len(det_type) > 20:
                det_type = det_type[:17] + "..."
            sev = det.get("severity", "N/A")
            src_ip = det.get("source_ip", "N/A")
            count = str(det.get("count", 1))
            det_table.append([det_type, sev, src_ip, count])

        story.append(
            _make_table(det_table, [cw * 0.30, cw * 0.18, cw * 0.30, cw * 0.22])
        )
    elif not detection_counts:
        story.append(
            Paragraph("Sem dados de logs para este período.", STYLE_MUTED)
        )

    story.append(PageBreak())

    # =========================================================================
    # PAGE 10 - BLACKLIST
    # =========================================================================
    story.append(SectionHeader("08", "Monitoramento de Blacklists"))
    story.append(Spacer(1, 10))

    bl_status = blacklist_data.get("status", "clean")
    bl_details = blacklist_data.get("details", {})

    if bl_status == "clean":
        story.append(
            Paragraph(
                "LIMPO",
                ParagraphStyle(
                    "L",
                    fontName=FONT_BOLD,
                    fontSize=18,
                    textColor=STATUS_GREEN,
                    alignment=TA_CENTER,
                    spaceAfter=4,
                ),
            )
        )
        story.append(
            Paragraph(
                "Nenhum IP monitorado esta listado em blacklists",
                ParagraphStyle(
                    "L2",
                    fontName=FONT_REGULAR,
                    fontSize=10,
                    textColor=MUTED_TEXT,
                    alignment=TA_CENTER,
                    spaceAfter=6,
                ),
            )
        )
    else:
        story.append(
            Paragraph(
                "LISTADO",
                ParagraphStyle(
                    "L",
                    fontName=FONT_BOLD,
                    fontSize=18,
                    textColor=STATUS_RED,
                    alignment=TA_CENTER,
                    spaceAfter=4,
                ),
            )
        )
        story.append(
            Paragraph(
                "IP(s) monitorado(s) encontrado(s) em blacklist(s)",
                ParagraphStyle(
                    "L2",
                    fontName=FONT_REGULAR,
                    fontSize=10,
                    textColor=STATUS_RED,
                    alignment=TA_CENTER,
                    spaceAfter=6,
                ),
            )
        )

    story.append(Spacer(1, 10))

    # Blacklist details table
    if bl_details:
        # bl_details could be a dict of provider -> status or a list
        if isinstance(bl_details, dict):
            bl_table = [["Blacklist Provider", "Status", "Ultima Verificacao"]]
            providers = bl_details.get("providers", bl_details.get("checks", {}))
            if isinstance(providers, dict):
                for provider, info in list(providers.items())[:10]:
                    if isinstance(info, dict):
                        prov_status = info.get("status", "clean")
                        checked_at = info.get("checked_at", "--")
                    else:
                        prov_status = str(info)
                        checked_at = "--"
                    if prov_status in ("clean", "ok", "not listed"):
                        st = _status_dot("Limpo", STATUS_GREEN)
                    else:
                        st = _status_dot("Listado", STATUS_RED)
                    bl_table.append([provider, st, str(checked_at)])
            elif isinstance(providers, list):
                for item in providers[:10]:
                    if isinstance(item, dict):
                        prov_name = item.get("name", item.get("provider", "N/A"))
                        prov_status = item.get("status", "clean")
                        checked_at = item.get("checked_at", "--")
                        if prov_status in ("clean", "ok", "not listed"):
                            st = _status_dot("Limpo", STATUS_GREEN)
                        else:
                            st = _status_dot("Listado", STATUS_RED)
                        bl_table.append([prov_name, st, str(checked_at)])

            if len(bl_table) > 1:
                story.append(
                    _make_table(bl_table, [cw * 0.35, cw * 0.30, cw * 0.35])
                )
    else:
        story.append(
            Paragraph(
                "Nenhum dado detalhado de blacklist disponível para o período.",
                STYLE_MUTED,
            )
        )

    # Section content
    bl_content = _section_content(report, "blacklist")
    if bl_content:
        story.append(Spacer(1, 10))
        story.append(Paragraph(bl_content, STYLE_BODY))

    story.append(PageBreak())

    # =========================================================================
    # PAGE 11 - CLOUDFLARE
    # =========================================================================
    story.append(SectionHeader("09", "Cloudflare — Proteção e Performance"))
    story.append(Spacer(1, 8))

    cf_enabled = _section_enabled(report, "cloudflare")

    if cf_enabled and cloudflare_data:
        # Try to extract WAF, DDoS, bot status
        waf_status = "ATIVO" if cloudflare_data.get("waf") else "N/A"
        ddos_status = "ATIVO" if cloudflare_data.get("ddos") else "N/A"

        waf_bg = BG_GREEN_LIGHT if waf_status == "ATIVO" else LIGHT_GRAY_BG
        waf_tc = STATUS_GREEN if waf_status == "ATIVO" else MUTED_TEXT
        ddos_bg = BG_GREEN_LIGHT if ddos_status == "ATIVO" else LIGHT_GRAY_BG
        ddos_tc = STATUS_GREEN if ddos_status == "ATIVO" else MUTED_TEXT

        story.append(
            StatusBoxes(
                [
                    (waf_status, "WAF", waf_bg, waf_tc),
                    (ddos_status, "DDoS Protection", ddos_bg, ddos_tc),
                ],
                box_height=50,
            )
        )
        story.append(Spacer(1, 14))

        # WAF details
        waf_data = cloudflare_data.get("waf", {})
        if isinstance(waf_data, dict) and waf_data:
            waf_rules = waf_data.get("rules", waf_data.get("managed_rules", []))
            if isinstance(waf_rules, list) and waf_rules:
                waf_table = [["Regra", "Modo", "Status"]]
                for rule in waf_rules[:5]:
                    if isinstance(rule, dict):
                        rule_name = rule.get("name", rule.get("description", "N/A"))
                        rule_mode = rule.get("mode", rule.get("action", "N/A"))
                        waf_table.append(
                            [rule_name, rule_mode, _status_dot("Ativo", STATUS_GREEN)]
                        )
                if len(waf_table) > 1:
                    story.append(Paragraph("<b>Regras WAF Ativas</b>", STYLE_BODY))
                    story.append(Spacer(1, 4))
                    story.append(
                        _make_table(waf_table, [cw * 0.45, cw * 0.20, cw * 0.35])
                    )
                    story.append(Spacer(1, 14))

        # Traffic info
        cf_info_lines = []
        total_requests = cloudflare_data.get("total_requests")
        blocked_requests = cloudflare_data.get("blocked_requests")
        cache_ratio = cloudflare_data.get("cache_hit_ratio")
        if total_requests:
            cf_info_lines.append(
                (f"Total de requests: {total_requests}", FONT_REGULAR, 9, DARK_TEXT)
            )
        if blocked_requests:
            cf_info_lines.append(
                (f"Requests bloqueados: {blocked_requests}", FONT_REGULAR, 9, DARK_TEXT)
            )
        if cache_ratio:
            cf_info_lines.append(
                (f"Cache hit ratio: {cache_ratio}", FONT_REGULAR, 9, DARK_TEXT)
            )
        if cf_info_lines:
            cf_info_lines.insert(
                0, ("Resumo de Tráfego", FONT_BOLD, 10, DARK_TEXT)
            )
            story.append(InfoBox(cf_info_lines))
    else:
        story.append(
            Paragraph(
                "Cloudflare não configurado ou dados indisponíveis para este período.",
                STYLE_MUTED,
            )
        )

    # Section content
    cf_content = _section_content(report, "cloudflare")
    if cf_content:
        story.append(Spacer(1, 10))
        story.append(Paragraph(cf_content, STYLE_BODY))

    story.append(PageBreak())

    # =========================================================================
    # PAGE 12 - LGPD
    # =========================================================================
    story.append(SectionHeader("10", "Conformidade LGPD"))
    story.append(Spacer(1, 10))

    lgpd_content = _section_content(report, "lgpd")

    if lgpd_content:
        # Try to parse checklist from content
        # Expected format: lines starting with [x] or [ ] or just text
        lines = [l.strip() for l in lgpd_content.split("\n") if l.strip()]
        checklist_items = []
        text_lines = []
        for line in lines:
            if line.startswith("[x]") or line.startswith("[X]"):
                checklist_items.append((True, line[3:].strip()))
            elif line.startswith("[ ]") or line.startswith("[]"):
                item_text = line[3:].strip() if line.startswith("[ ]") else line[2:].strip()
                checklist_items.append((False, item_text))
            else:
                text_lines.append(line)

        if checklist_items:
            # Calculate compliance score
            total = len(checklist_items)
            passed = sum(1 for ok, _ in checklist_items if ok)
            pct = int(passed / total * 100) if total else 0

            story.append(
                Paragraph(
                    f"{pct}%",
                    ParagraphStyle(
                        "LS",
                        fontName=FONT_BOLD,
                        fontSize=28,
                        textColor=ELECTRIC_BLUE,
                        alignment=TA_CENTER,
                        leading=34,
                    ),
                )
            )

            level_text = "ADEQUADO" if pct >= 70 else "REQUER ATENÇÃO"
            level_color = STATUS_GREEN if pct >= 80 else (STATUS_ORANGE if pct >= 60 else STATUS_RED)
            story.append(
                Paragraph(
                    level_text,
                    ParagraphStyle(
                        "LA",
                        fontName=FONT_BOLD,
                        fontSize=14,
                        textColor=level_color,
                        alignment=TA_CENTER,
                        spaceAfter=10,
                    ),
                )
            )
            story.append(Spacer(1, 8))
            story.append(LGPDChecklist(checklist_items))
        else:
            # Plain text content
            for line in text_lines:
                story.append(Paragraph(line, STYLE_BODY))
    else:
        story.append(
            Paragraph(
                "Análise LGPD pendente",
                ParagraphStyle(
                    "LP",
                    fontName=FONT_BOLD,
                    fontSize=14,
                    textColor=STATUS_ORANGE,
                    alignment=TA_CENTER,
                    spaceAfter=10,
                ),
            )
        )
        story.append(Spacer(1, 10))
        story.append(
            Paragraph(
                "Nenhuma análise de conformidade LGPD foi realizada para este período. "
                "Recomenda-se agendar uma avaliação completa.",
                STYLE_BODY,
            )
        )

    story.append(PageBreak())

    # =========================================================================
    # PAGE 13 - RESUMO IA
    # =========================================================================
    story.append(SectionHeader("11", "Análise por Inteligência Artificial"))
    story.append(Spacer(1, 8))
    story.append(
        Paragraph(
            "Análise gerada pela Cyphron AI",
            ParagraphStyle(
                "IA",
                fontName=FONT_BOLD,
                fontSize=10,
                textColor=ELECTRIC_BLUE,
                borderColor=ELECTRIC_BLUE,
                borderWidth=1,
                borderPadding=6,
                spaceAfter=8,
            ),
        )
    )
    story.append(Spacer(1, 6))

    ai_text = ai_summaries.get("latest")
    if ai_text:
        ai_text = _strip_markdown(ai_text)
    ai_section_content = _section_content(report, "ai_summary")

    ai_content_final = ai_section_content or ai_text

    if ai_content_final:
        # Try to parse labeled sections (e.g., "TENDENCIA DE SEGURANCA: text...")
        ai_lbl = ParagraphStyle(
            "AL",
            fontName=FONT_BOLD,
            fontSize=10,
            textColor=ELECTRIC_BLUE,
            leading=14,
            spaceBefore=4,
        )
        ai_bdy = ParagraphStyle(
            "AB",
            fontName=FONT_REGULAR,
            fontSize=9.5,
            textColor=DARK_TEXT,
            leading=13,
            alignment=TA_JUSTIFY,
            spaceAfter=4,
        )

        # Split by double newline for sections
        sections_raw = ai_content_final.split("\n\n")
        if len(sections_raw) > 1:
            for section_text in sections_raw:
                section_text = section_text.strip()
                if not section_text:
                    continue
                # Check if first line looks like a label (ALL CAPS or short)
                first_line_end = section_text.find("\n")
                if first_line_end > 0:
                    first_line = section_text[:first_line_end].strip()
                    rest = section_text[first_line_end + 1:].strip()
                    if first_line.isupper() or (len(first_line) < 40 and ":" in first_line):
                        story.append(Paragraph(first_line.rstrip(":"), ai_lbl))
                        story.append(Paragraph(rest, ai_bdy))
                        continue
                story.append(Paragraph(section_text, ai_bdy))
        else:
            # Single block of text
            story.append(Paragraph(ai_content_final, ai_bdy))
    else:
        story.append(
            Paragraph(
                "Sem análise de IA disponível para este período.",
                STYLE_MUTED,
            )
        )

    story.append(Spacer(1, 10))
    story.append(
        InfoBox(
            [
                ("Modelo: Cyphron AI | Dados do período analisado", FONT_REGULAR, 8, MUTED_TEXT),
            ]
        )
    )
    story.append(PageBreak())

    # =========================================================================
    # PAGE 14 - RECOMENDACOES
    # =========================================================================
    story.append(SectionHeader("12", "Recomendações Prioritárias"))
    story.append(Spacer(1, 8))

    rec_content = _section_content(report, "recommendations")

    recommendations = []
    if rec_content:
        # Parse recommendations from content
        # Try to split by newlines and create cards
        lines = [l.strip() for l in rec_content.split("\n") if l.strip()]
        for i, line in enumerate(lines[:7], 1):
            # Determine priority from keywords
            line_lower = line.lower()
            if "critica" in line_lower or "critico" in line_lower or "crítica" in line_lower or "crítico" in line_lower or "urgente" in line_lower:
                prio = "CRÍTICA"
                pcolor = STATUS_RED
                prazo = "48 horas"
            elif "alta" in line_lower or "high" in line_lower:
                prio = "ALTA"
                pcolor = STATUS_ORANGE
                prazo = "7 dias"
            elif "baixa" in line_lower or "low" in line_lower:
                prio = "BAIXA"
                pcolor = STATUS_GREEN
                prazo = "30 dias"
            else:
                prio = "MÉDIA"
                pcolor = HexColor("#F59E0B")
                prazo = "15 dias"

            recommendations.append((i, line, "", prio, pcolor, prazo, "TI"))
    else:
        # Generate recommendations from data
        rec_num = 1

        # CVE recommendations
        if cve_findings:
            critical_cves = [f for f in cve_findings if (f.get("cvss_severity") or "").lower() == "critical"]
            high_cves = [f for f in cve_findings if (f.get("cvss_severity") or "").lower() == "high"]

            for cve in critical_cves[:2]:
                desc = cve.get("description", "Vulnerabilidade crítica detectada.")
                if len(desc) > 120:
                    desc = desc[:117] + "..."
                recommendations.append(
                    (rec_num, f"Corrigir {cve.get('cve_id', 'CVE')}", desc,
                     "CRÍTICA", STATUS_RED, "48 horas", "Infraestrutura")
                )
                rec_num += 1

            for cve in high_cves[:2]:
                desc = cve.get("description", "Vulnerabilidade alta detectada.")
                if len(desc) > 120:
                    desc = desc[:117] + "..."
                recommendations.append(
                    (rec_num, f"Corrigir {cve.get('cve_id', 'CVE')}", desc,
                     "ALTA", STATUS_ORANGE, "7 dias", "Infraestrutura")
                )
                rec_num += 1

        # SSL recommendation
        if ssl_days is not None and isinstance(ssl_days, (int, float)) and ssl_days <= 30:
            recommendations.append(
                (rec_num, "Renovar certificado SSL",
                 f"Certificado expira em {int(ssl_days)} dias.",
                 "ALTA", STATUS_ORANGE, "Imediato", "DevOps")
            )
            rec_num += 1

        # Domain recommendation
        if domain_days is not None and isinstance(domain_days, (int, float)) and domain_days <= 30:
            recommendations.append(
                (rec_num, "Renovar domínio",
                 f"Domínio expira em {int(domain_days)} dias.",
                 "ALTA", STATUS_ORANGE, "Imediato", "TI")
            )
            rec_num += 1

        # Blacklist recommendation
        if bl_status != "clean":
            recommendations.append(
                (rec_num, "Resolver listagem em blacklist",
                 "IP(s) encontrado(s) em lista(s) de bloqueio. Investigar origem.",
                 "CRÍTICA", STATUS_RED, "48 horas", "Segurança")
            )
            rec_num += 1

        # Fallback if no recommendations
        if not recommendations:
            recommendations.append(
                (1, "Manter monitoramento contínuo",
                 "Nenhuma ação crítica identificada. Continuar monitoramento regular.",
                 "BAIXA", STATUS_GREEN, "Contínuo", "Segurança")
            )

    for num, title, desc, prio, pcolor, prazo, setor in recommendations[:7]:
        story.append(RecommendationCard(num, title, desc, prio, pcolor, prazo, setor))
        story.append(Spacer(1, 5))

    return story


# ==============================================================================
# MAIN ENTRY POINT
# ==============================================================================
def generate_pdf(report, report_data: dict) -> bytes:
    """Generate PDF bytes from report + report_data using ReportLab.

    Args:
        report: Report model instance with client relationship loaded.
        report_data: Aggregated data dict from ReportDataService.collect_report_data().

    Returns:
        PDF file content as bytes.

    Raises:
        RuntimeError: If PDF generation fails.
    """
    cover_file = None
    content_file = None

    try:
        # --- Client name for header ---
        client_name = "Cliente"
        try:
            if report.client and report.client.name:
                client_name = report.client.name
        except Exception:
            pass

        # --- Build cover page ---
        cover_fd, cover_file = tempfile.mkstemp(suffix=".pdf")
        os.close(cover_fd)

        c = Canvas(cover_file, pagesize=A4)
        _build_cover(c, report)
        c.save()

        # --- Build content pages (2-14) ---
        content_fd, content_file = tempfile.mkstemp(suffix=".pdf")
        os.close(content_fd)

        story = _build_story(report, report_data)

        header_footer = _make_header_footer_func(client_name, total_pages=14)
        doc = SimpleDocTemplate(
            content_file,
            pagesize=A4,
            leftMargin=MARGIN_LEFT,
            rightMargin=MARGIN_RIGHT,
            topMargin=MARGIN_TOP + 20,
            bottomMargin=MARGIN_BOTTOM + 10,
        )
        doc.build(story, onFirstPage=header_footer, onLaterPages=header_footer)

        # --- Merge cover + content ---
        writer = PdfWriter()

        cover_reader = PdfReader(cover_file)
        writer.add_page(cover_reader.pages[0])

        content_reader = PdfReader(content_file)
        for page in content_reader.pages:
            writer.add_page(page)

        # --- Write to bytes ---
        import io

        output_buffer = io.BytesIO()
        writer.write(output_buffer)
        pdf_bytes = output_buffer.getvalue()

        total_pages = 1 + len(content_reader.pages)
        logger.info(
            "PDF generated successfully: %d pages for client '%s'",
            total_pages,
            client_name,
        )

        return pdf_bytes

    except Exception:
        logger.exception("Failed to generate PDF with ReportLab")
        raise

    finally:
        # Clean up temp files
        for path in (cover_file, content_file):
            if path:
                try:
                    os.unlink(path)
                except OSError:
                    pass
