#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Cyphron — Relatório de Segurança Mensal (Template PDF)
======================================================
Gera um PDF de 14 páginas com dados placeholder realistas para a plataforma
de monitoramento de segurança Cyphron.

Requisitos: Python 3.10+, reportlab, pypdf
Uso: python3 cyphron_report.py
"""

import math
import tempfile
import os
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm, mm
from reportlab.lib.colors import HexColor, Color, white, black
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT, TA_JUSTIFY
from reportlab.pdfgen import canvas
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, KeepTogether, Flowable
)
from reportlab.pdfbase import pdfmetrics
from pypdf import PdfReader, PdfWriter

# ==============================================================================
# CONSTANTES DE DESIGN
# ==============================================================================
WIDTH, HEIGHT = A4  # 595.27 x 841.89 pts

MARGIN_LEFT = 2 * cm
MARGIN_RIGHT = 2 * cm
MARGIN_TOP = 2.5 * cm
MARGIN_BOTTOM = 2.5 * cm

# Paleta de cores
ORBIT_NAVY    = HexColor("#0A1024")
ELECTRIC_BLUE = HexColor("#0066FF")
WHITE_COLOR   = HexColor("#FFFFFF")
LIGHT_GRAY_BG = HexColor("#F4F6F8")
BORDER_GRAY   = HexColor("#D0D5DD")
STATUS_GREEN  = HexColor("#00C853")
STATUS_ORANGE = HexColor("#FF9800")
STATUS_RED    = HexColor("#FF1744")
DARK_TEXT      = HexColor("#1A1A2E")
MUTED_TEXT     = HexColor("#6B7280")

BG_RED_LIGHT    = HexColor("#FFEBEE")
BG_ORANGE_LIGHT = HexColor("#FFF3E0")
BG_GREEN_LIGHT  = HexColor("#E8F5E9")

CONTENT_WIDTH = WIDTH - MARGIN_LEFT - MARGIN_RIGHT

# ==============================================================================
# ESTILOS DE PARÁGRAFO
# ==============================================================================
STYLE_SECTION_TITLE = ParagraphStyle(
    "SectionTitle", fontName="Helvetica-Bold", fontSize=22,
    textColor=ELECTRIC_BLUE, leading=26, spaceAfter=4
)
STYLE_BODY = ParagraphStyle(
    "Body", fontName="Helvetica", fontSize=10, leading=14,
    textColor=DARK_TEXT, alignment=TA_JUSTIFY, spaceAfter=8
)
STYLE_MUTED = ParagraphStyle(
    "Muted", fontName="Helvetica", fontSize=9, leading=12,
    textColor=MUTED_TEXT, spaceAfter=4
)
STYLE_TABLE_HEADER = ParagraphStyle(
    "TableHeader", fontName="Helvetica-Bold", fontSize=8.5,
    textColor=HexColor("#FFFFFF"), leading=11
)
STYLE_TABLE_CELL = ParagraphStyle(
    "TableCell", fontName="Helvetica", fontSize=8.5,
    textColor=DARK_TEXT, leading=11
)
STYLE_KPI = ParagraphStyle(
    "KPI", fontName="Helvetica-Bold", fontSize=36,
    textColor=ELECTRIC_BLUE, alignment=TA_CENTER, leading=42,
    spaceAfter=2
)
STYLE_KPI_LABEL = ParagraphStyle(
    "KPILabel", fontName="Helvetica", fontSize=11,
    textColor=MUTED_TEXT, alignment=TA_CENTER, spaceAfter=6
)


# ==============================================================================
# FUNÇÕES AUXILIARES DE DESENHO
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
        return u"ATENÇÃO", STATUS_ORANGE
    return u"CRÍTICO", STATUS_RED


def _draw_badge(c, x, y, text, color):
    tw = c.stringWidth(text, "Helvetica-Bold", 11) + 24
    c.saveState()
    c.setFillColor(Color(color.red, color.green, color.blue, alpha=0.15))
    c.roundRect(x - tw / 2, y - 6, tw, 22, 4, fill=1, stroke=0)
    c.setFont("Helvetica-Bold", 11)
    c.setFillColor(color)
    c.drawCentredString(x, y, text)
    c.restoreState()


def _draw_small_badge(c, x, y, text, color):
    tw = c.stringWidth(text, "Helvetica-Bold", 7) + 12
    c.saveState()
    c.setFillColor(Color(color.red, color.green, color.blue, alpha=0.15))
    c.roundRect(x, y, tw, 14, 3, fill=1, stroke=0)
    c.setFont("Helvetica-Bold", 7)
    c.setFillColor(color)
    c.drawString(x + 6, y + 3, text)
    c.restoreState()


def _draw_gauge(c, cx, cy, r, score, max_score=100, line_w=14,
                score_font_size=36, score_color=None, sub_font_size=14):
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
    c.setFont("Helvetica-Bold", score_font_size)
    c.setFillColor(score_color)
    c.drawCentredString(cx, cy + score_font_size * 0.35, str(score))
    c.setFont("Helvetica", sub_font_size)
    c.setFillColor(MUTED_TEXT)
    c.drawCentredString(cx, cy - sub_font_size * 0.5, f"/{max_score}")


def _status_dot(status_text, color):
    hex_c = (f"#{int(color.red * 255):02x}"
             f"{int(color.green * 255):02x}"
             f"{int(color.blue * 255):02x}")
    return Paragraph(
        f'<font color="{hex_c}">\u25cf</font> {status_text}',
        STYLE_TABLE_CELL
    )


def _make_table(data, col_widths=None, has_header=True):
    if col_widths is None:
        col_widths = [CONTENT_WIDTH / len(data[0])] * len(data[0])
    wrapped = []
    for i, row in enumerate(data):
        new_row = []
        for cell in row:
            if isinstance(cell, str):
                style = STYLE_TABLE_HEADER if (i == 0 and has_header) else STYLE_TABLE_CELL
                new_row.append(Paragraph(cell, style))
            else:
                new_row.append(cell)
        wrapped.append(new_row)
    table = Table(wrapped, colWidths=col_widths,
                  repeatRows=1 if has_header else 0)
    style_cmds = [
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDER_GRAY),
    ]
    if has_header:
        style_cmds.append(('BACKGROUND', (0, 0), (-1, 0), ELECTRIC_BLUE))
        start_row = 1
    else:
        start_row = 0
    for i in range(start_row, len(data)):
        if (i - start_row) % 2 == 1:
            style_cmds.append(('BACKGROUND', (0, i), (-1, i), LIGHT_GRAY_BG))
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
        c.setFont("Helvetica-Bold", 56)
        c.drawRightString(self.width, 6, self.number)
        c.restoreState()
        c.setFont("Helvetica-Bold", 22)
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
        self.height = radius + 55

    def draw(self):
        c = self.canv
        cx = self.width / 2
        cy = 38
        _draw_gauge(c, cx, cy, self.radius, self.score, self.max_score,
                    line_w=14, score_font_size=34, score_color=DARK_TEXT)
        if self.show_label:
            label, color = _score_label(self.score)
            _draw_badge(c, cx, cy - self.radius * 0.35, label, color)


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
            c.setFont("Helvetica-Bold", 11)
            c.setFillColor(DARK_TEXT)
            c.drawString(0, y, self.title)
            y -= 22
        max_val = max(v for _, v in self.data) if self.data else 1
        label_w = 100
        bar_area = self.max_width
        for label, val in self.data:
            bw = (val / max_val) * bar_area
            c.setFont("Helvetica", 9)
            c.setFillColor(DARK_TEXT)
            c.drawString(0, y + 4, label)
            c.setFillColor(ELECTRIC_BLUE)
            c.roundRect(label_w, y, bw, self.bar_height - 4, 3,
                       fill=1, stroke=0)
            c.setFont("Helvetica-Bold", 9)
            c.setFillColor(DARK_TEXT)
            c.drawString(label_w + bw + 8, y + 4, str(val))
            y -= (self.bar_height + self.spacing)


class LineChart(Flowable):
    def __init__(self, data, chart_width=None, chart_height=120,
                 y_min=70, y_max=100, ref_line=None, ref_label=None,
                 line_color=None, fill=True, title=None):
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
            c.setFont("Helvetica-Bold", 10)
            c.setFillColor(DARK_TEXT)
            c.drawString(0, self.height - 12, self.title)
        y_range = self.y_max - self.y_min
        c.setFont("Helvetica", 7)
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
        c.setFont("Helvetica", 7)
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
                c.setFont("Helvetica", 7)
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
            c.circle(points[min_idx][0], points[min_idx][1], 3.5,
                    fill=1, stroke=0)


class Sparkline(Flowable):
    def __init__(self, data, spark_width=None, spark_height=50,
                 line_color=None, highlight_min=True, title=None):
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
            c.setFont("Helvetica-Bold", 10)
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
            min_idx = min(range(len(self.data)),
                         key=lambda i: self.data[i])
            c.setFillColor(STATUS_RED)
            c.circle(points[min_idx][0], points[min_idx][1], 4,
                    fill=1, stroke=0)
            c.setFont("Helvetica", 7)
            c.setFillColor(STATUS_RED)
            c.drawCentredString(points[min_idx][0],
                                points[min_idx][1] - 10,
                                f"{self.data[min_idx]:.1f}%")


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
            c.setFont("Helvetica-Bold", 22)
            c.setFillColor(ELECTRIC_BLUE)
            c.drawCentredString(x + bw / 2, 22, str(val))
            c.setFont("Helvetica", 8)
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
            c.setFont("Helvetica-Bold", 26)
            c.setFillColor(tc)
            c.drawCentredString(x + bw / 2, 22, str(val))
            c.setFont("Helvetica", 9)
            c.setFillColor(DARK_TEXT)
            c.drawCentredString(x + bw / 2, 8, label)


class InfoBox(Flowable):
    def __init__(self, lines, border_color=None, bg_color=None,
                 box_width=None):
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
        c.roundRect(0, 0, self.box_width, self.box_height, 3,
                   fill=1, stroke=0)
        c.setFillColor(self.border_color)
        c.rect(0, 0, 4, self.box_height, fill=1, stroke=0)
        y = self.box_height - 14
        max_w = self.box_width - 24
        for text, font, size, color in self.lines:
            c.setFont(font, size)
            c.setFillColor(color)
            display = text
            while (c.stringWidth(display, font, size) > max_w
                   and len(display) > 10):
                display = display[:-1]
            c.drawString(14, y, display)
            y -= 16


class RecommendationCard(Flowable):
    def __init__(self, number, title, description, priority,
                 priority_color, prazo, setor):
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
        c.setFont("Helvetica-Bold", 20)
        c.setFillColor(ELECTRIC_BLUE)
        c.drawString(14, self.height - 28, str(self.number))
        c.setFont("Helvetica-Bold", 9.5)
        c.setFillColor(DARK_TEXT)
        max_tw = self.width - 60
        t = self.title
        if c.stringWidth(t, "Helvetica-Bold", 9.5) > max_tw:
            while c.stringWidth(t + "...", "Helvetica-Bold", 9.5) > max_tw:
                t = t[:-1]
            t += "..."
        c.drawString(44, self.height - 17, t)
        c.setFont("Helvetica", 8)
        c.setFillColor(MUTED_TEXT)
        max_dw = self.width - 60
        d = self.description
        line1 = d[:100]
        while c.stringWidth(line1, "Helvetica", 8) > max_dw and len(line1) > 10:
            line1 = line1[:-1]
        c.drawString(44, self.height - 31, line1)
        if len(d) > len(line1):
            line2 = d[len(line1):len(line1) + 100]
            while c.stringWidth(line2, "Helvetica", 8) > max_dw and len(line2) > 10:
                line2 = line2[:-1]
            c.drawString(44, self.height - 43, line2)
        tag_y = 6
        _draw_small_badge(c, 44, tag_y, self.priority, self.priority_color)
        badge_w = c.stringWidth(self.priority, "Helvetica-Bold", 7) + 18
        c.setFont("Helvetica", 7)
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
                c.setFont("Helvetica-Bold", 8)
                c.drawCentredString(8, y + 2, "V")
            else:
                c.setFillColor(STATUS_ORANGE)
                c.circle(8, y + 5, 6, fill=1, stroke=0)
                c.setFillColor(HexColor("#FFFFFF"))
                c.setFont("Helvetica-Bold", 9)
                c.drawCentredString(8, y + 2, "!")
            c.setFont("Helvetica", 9.5)
            c.setFillColor(DARK_TEXT)
            c.drawString(20, y + 1, text)
            y -= self.line_h


# ==============================================================================
# PÁGINA 1 — CAPA
# ==============================================================================
def build_cover(c, doc):
    c.setFillColor(ORBIT_NAVY)
    c.rect(0, 0, WIDTH, HEIGHT, fill=1, stroke=0)
    center_x = WIDTH / 2

    # Logo CYPHRON
    y = HEIGHT - 130
    c.setFont("Helvetica-Bold", 28)
    c.setFillColor(ELECTRIC_BLUE)
    logo = "CYPHRON"
    spacing = 5
    total_w = sum(c.stringWidth(ch, "Helvetica-Bold", 28) for ch in logo)
    total_w += spacing * (len(logo) - 1)
    sx = center_x - total_w / 2
    for ch in logo:
        c.drawString(sx, y, ch)
        sx += c.stringWidth(ch, "Helvetica-Bold", 28) + spacing

    y -= 18
    c.setStrokeColor(ELECTRIC_BLUE)
    c.setLineWidth(2)
    c.line(center_x - 40, y, center_x + 40, y)

    y -= 20
    c.setFont("Helvetica", 10)
    c.setFillColor(MUTED_TEXT)
    c.drawCentredString(center_x, y, "Security Monitoring Platform")

    y -= 60
    c.setFont("Helvetica", 9)
    c.setFillColor(MUTED_TEXT)
    c.drawCentredString(center_x, y, "CLIENTE")
    y -= 28
    c.setFont("Helvetica-Bold", 20)
    c.setFillColor(HexColor("#FFFFFF"))
    c.drawCentredString(center_x, y, "TechCorp Brasil Ltda.")

    y -= 55
    c.setFont("Helvetica", 16)
    c.setFillColor(HexColor("#FFFFFF"))
    c.drawCentredString(center_x, y, u"Relatório de Segurança Mensal")
    y -= 24
    c.setFont("Helvetica", 12)
    c.setFillColor(MUTED_TEXT)
    c.drawCentredString(center_x, y, "01/03/2026 a 31/03/2026")

    gauge_y = y - 170
    _draw_gauge(c, center_x, gauge_y, 80, 87, 100,
                line_w=16, score_font_size=48,
                score_color=HexColor("#FFFFFF"), sub_font_size=16)
    _draw_badge(c, center_x, gauge_y - 36, "BOM", STATUS_GREEN)

    c.setFont("Helvetica", 9)
    c.setFillColor(MUTED_TEXT)
    c.drawCentredString(center_x, 65, u"Gerado em 28/03/2026 às 14:30")
    c.setFont("Helvetica", 8)
    c.drawCentredString(center_x, 48,
                        u"\u00a9 2026 Cyphron. Todos os direitos reservados.")


# ==============================================================================
# HEADER E FOOTER
# ==============================================================================
def header_footer(canvas_obj, doc):
    canvas_obj.saveState()
    canvas_obj.setFont("Helvetica-Bold", 12)
    canvas_obj.setFillColor(ELECTRIC_BLUE)
    canvas_obj.drawString(MARGIN_LEFT, HEIGHT - 40, "CYPHRON")
    canvas_obj.setFont("Helvetica", 10)
    canvas_obj.setFillColor(MUTED_TEXT)
    canvas_obj.drawRightString(WIDTH - MARGIN_RIGHT, HEIGHT - 40,
                               "TechCorp Brasil Ltda.")
    canvas_obj.setStrokeColor(BORDER_GRAY)
    canvas_obj.setLineWidth(0.5)
    canvas_obj.line(MARGIN_LEFT, HEIGHT - 50,
                    WIDTH - MARGIN_RIGHT, HEIGHT - 50)
    canvas_obj.setStrokeColor(BORDER_GRAY)
    canvas_obj.line(MARGIN_LEFT, 45, WIDTH - MARGIN_RIGHT, 45)
    canvas_obj.setFont("Helvetica", 8)
    canvas_obj.setFillColor(MUTED_TEXT)
    canvas_obj.drawString(MARGIN_LEFT, 32,
                          u"Gerado por Cyphron \u00b7 Confidencial")
    canvas_obj.drawRightString(WIDTH - MARGIN_RIGHT, 32,
                               f"Página {doc.page + 1} de 14")
    canvas_obj.restoreState()


# ==============================================================================
# CONTEÚDO (STORY) — Páginas 2-14
# ==============================================================================
def build_story():
    story = []
    cw = CONTENT_WIDTH

    # === PÁGINA 2 — SUMÁRIO ===
    story.append(Spacer(1, 6))
    story.append(Paragraph(u"Sumário", STYLE_SECTION_TITLE))
    story.append(Spacer(1, 10))
    sections = [
        ("01", u"Resumo Executivo", "3"),
        ("02", "Security Score", "4"),
        ("03", "Uptime", "5"),
        ("04", "SSL", "6"),
        ("05", u"Domínio", "7"),
        ("06", "CVEs", "8"),
        ("07", "Logs", "9"),
        ("08", "Blacklist", "10"),
        ("09", "Cloudflare", "11"),
        ("10", "LGPD", "12"),
        ("11", u"Resumo IA", "13"),
        ("12", u"Recomendações", "14"),
    ]
    toc_num = ParagraphStyle("TN", fontName="Helvetica-Bold", fontSize=12,
                             leading=28, textColor=ELECTRIC_BLUE)
    toc_txt = ParagraphStyle("TT", fontName="Helvetica", fontSize=12,
                             leading=28, textColor=DARK_TEXT)
    toc_pg = ParagraphStyle("TP", fontName="Helvetica", fontSize=12,
                            leading=28, textColor=MUTED_TEXT,
                            alignment=TA_RIGHT)
    for num, title, page in sections:
        dots = "  " + u"\u00b7 " * 30
        t = Table(
            [[Paragraph(num, toc_num),
              Paragraph(title + dots, toc_txt),
              Paragraph(page, toc_pg)]],
            colWidths=[35, cw - 70, 35]
        )
        t.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 1),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 1),
            ('LEFTPADDING', (0, 0), (-1, -1), 0),
            ('RIGHTPADDING', (0, 0), (-1, -1), 0),
        ]))
        story.append(t)
    story.append(PageBreak())

    # === PÁGINA 3 — Resumo Executivo ===
    story.append(SectionHeader("01", u"Resumo Executivo"))
    story.append(Spacer(1, 14))
    for txt in [
        (u"Durante o período de março de 2026, a infraestrutura web da "
         u"TechCorp Brasil apresentou desempenho satisfatório em termos de "
         u"segurança, com score geral de 87/100. Os principais indicadores "
         u"mantiveram-se estáveis, com destaque para a disponibilidade de "
         u"99.94% e a renovação bem-sucedida dos certificados SSL."),
        (u"Foram identificadas 3 vulnerabilidades CVE de severidade média "
         u"que requerem atenção nos próximos 30 dias. A análise de logs "
         u"detectou 1.247 tentativas de acesso malicioso, todas bloqueadas "
         u"pelo WAF da Cloudflare. Nenhum IP do cliente foi identificado "
         u"em blacklists durante o período."),
        (u"A conformidade com a LGPD manteve-se em nível adequado, com "
         u"apenas uma recomendação pendente relacionada à política de "
         u"cookies. Recomenda-se priorizar a correção das CVEs "
         u"identificadas e a atualização da política de privacidade."),
    ]:
        story.append(Paragraph(txt, STYLE_BODY))
        story.append(Spacer(1, 4))
    story.append(Spacer(1, 16))
    story.append(InfoBox([
        (u"Analista responsável", "Helvetica", 9, MUTED_TEXT),
        ("Cyphron AI Engine v2.4", "Helvetica-Bold", 11, DARK_TEXT),
    ]))
    story.append(PageBreak())

    # === PÁGINA 4 — Security Score ===
    story.append(SectionHeader("02", "Security Score"))
    story.append(Spacer(1, 6))
    story.append(GaugeChart(87, radius=50))
    story.append(Spacer(1, 6))
    trend = [84, 85, 85, 86, 84, 83, 84, 85, 86, 85,
             84, 83, 82, 80, 78, 80, 82, 84, 85, 86,
             87, 86, 87, 88, 87, 87, 88, 87, 88, 87]
    story.append(LineChart(trend, chart_height=100, y_min=70, y_max=100,
                           ref_line=80, ref_label=u"Mínimo aceitável",
                           title=u"Tendência do Score — Últimos 30 dias"))
    story.append(Spacer(1, 8))
    story.append(Paragraph(u"<b>Categorias do Score</b>", STYLE_BODY))
    story.append(Spacer(1, 4))
    story.append(_make_table(
        [["Categoria", "Score", "Peso (%)", "Status"],
         ["SSL/TLS", "95", "20", _status_dot("Bom", STATUS_GREEN)],
         ["Uptime", "92", "20", _status_dot("Bom", STATUS_GREEN)],
         [u"Vulnerabilidades", "68", "25",
          _status_dot(u"Atenção", STATUS_ORANGE)],
         [u"Configuração WAF", "90", "15",
          _status_dot("Bom", STATUS_GREEN)],
         [u"Reputação (Blacklist)", "100", "10",
          _status_dot("Bom", STATUS_GREEN)],
         ["LGPD", "82", "10", _status_dot("Bom", STATUS_GREEN)]],
        [cw * 0.35, cw * 0.12, cw * 0.14, cw * 0.39]
    ))
    story.append(Spacer(1, 10))
    story.append(InfoBox([
        (u"Penalidades Ativas", "Helvetica-Bold", 10, STATUS_ORANGE),
        (u"CVE-2026-1234 não corrigida (>15 dias) -> -5 pontos",
         "Helvetica", 9, DARK_TEXT),
        (u"Política de cookies desatualizada -> -3 pontos",
         "Helvetica", 9, DARK_TEXT),
    ], border_color=STATUS_ORANGE, bg_color=BG_ORANGE_LIGHT))
    story.append(PageBreak())

    # === PÁGINA 5 — Uptime (CORRIGIDO: espaçamento adequado) ===
    story.append(SectionHeader("03", "Uptime"))
    story.append(Spacer(1, 20))
    story.append(Paragraph("99.94%", STYLE_KPI))
    story.append(Paragraph(u"Disponibilidade no período", STYLE_KPI_LABEL))
    story.append(Spacer(1, 24))
    uptime = [99.99, 100, 100, 99.98, 100, 100, 99.99, 100, 100, 99.98,
              99.99, 99.2, 99.8, 99.99, 100, 100, 100, 99.99, 100, 100,
              99.99, 99.95, 100, 100, 99.99, 100, 100, 100, 99.99, 100]
    story.append(Sparkline(uptime, spark_height=50, line_color=STATUS_GREEN,
                           title=u"Uptime diário — 30 dias"))
    story.append(Spacer(1, 20))
    story.append(Paragraph(
        u"<b>Incidentes de Indisponibilidade</b>", STYLE_BODY))
    story.append(Spacer(1, 4))
    story.append(_make_table(
        [["Data", u"Início", u"Duração", u"URL Afetada", "Causa"],
         ["12/03/2026", "03:42", "47 min", "api.techcorp.com.br",
          "Timeout upstream"],
         ["12/03/2026", "04:15", "12 min", "app.techcorp.com.br",
          "Deploy falho"],
         ["22/03/2026", "14:08", "3 min", "techcorp.com.br",
          u"DNS propagation"]],
        [cw * 0.16, cw * 0.10, cw * 0.11, cw * 0.33, cw * 0.30]
    ))
    story.append(Spacer(1, 10))
    story.append(Paragraph(
        u"<b>Total de downtime:</b> 62 minutos", STYLE_BODY))
    story.append(PageBreak())

    # === PÁGINA 6 — SSL ===
    story.append(SectionHeader("04", "Certificados SSL/TLS"))
    story.append(Spacer(1, 12))
    story.append(_make_table(
        [[u"Domínio", "Emissor", u"Emissão", u"Expiração",
          "Dias Rest.", "Status"],
         ["techcorp.com.br", "Let's Encrypt", "01/02/2026",
          "02/05/2026", "35", _status_dot(u"Válido", STATUS_GREEN)],
         ["api.techcorp.com.br", "Let's Encrypt", "15/02/2026",
          "16/05/2026", "49", _status_dot(u"Válido", STATUS_GREEN)],
         ["app.techcorp.com.br", "Let's Encrypt", "01/03/2026",
          "30/05/2026", "63", _status_dot(u"Válido", STATUS_GREEN)],
         ["staging.techcorp.com.br", "Let's Encrypt", "10/12/2025",
          "10/03/2026", "-18", _status_dot("Expirado", STATUS_RED)]],
        [cw * 0.25, cw * 0.16, cw * 0.14, cw * 0.14, cw * 0.11, cw * 0.20]
    ))
    story.append(Spacer(1, 16))
    story.append(InfoBox([
        ("Protocolo: TLS 1.3 | Cipher: TLS_AES_256_GCM_SHA384 | HSTS: Ativo",
         "Courier", 8, DARK_TEXT),
    ]))
    story.append(PageBreak())

    # === PÁGINA 7 — Domínio ===
    story.append(SectionHeader("05", u"Monitoramento de Domínios"))
    story.append(Spacer(1, 12))
    story.append(_make_table(
        [[u"Domínio", "Registrador", "Registro", u"Expiração",
          "Auto-Renov.", "Status"],
         ["techcorp.com.br", "Registro.br", "15/06/2019",
          "15/06/2026", "Sim", _status_dot("Ativo", STATUS_GREEN)],
         ["techcorp.com", "GoDaddy", "20/03/2020",
          "20/03/2027", "Sim", _status_dot("Ativo", STATUS_GREEN)],
         ["techcorp.io", "Namecheap", "01/01/2024",
          "01/01/2025", u"Não", _status_dot("Expirado", STATUS_RED)]],
        [cw * 0.22, cw * 0.15, cw * 0.14, cw * 0.14, cw * 0.14, cw * 0.21]
    ))
    story.append(Spacer(1, 16))
    story.append(InfoBox([
        ("WHOIS — techcorp.com.br", "Helvetica-Bold", 10, DARK_TEXT),
        ("Titular: TechCorp Brasil Ltda. | CNPJ: 12.345.678/0001-90",
         "Courier", 8, DARK_TEXT),
        ("DNS: ns1.cloudflare.com, ns2.cloudflare.com",
         "Courier", 8, DARK_TEXT),
        ("DNSSEC: Ativo", "Courier", 8, DARK_TEXT),
    ]))
    story.append(PageBreak())

    # === PÁGINA 8 — CVEs ===
    story.append(SectionHeader("06", "Vulnerabilidades (CVEs)"))
    story.append(Spacer(1, 8))
    story.append(StatusBoxes([
        ("3", u"Críticas", BG_RED_LIGHT, STATUS_RED),
        ("5", u"Médias", BG_ORANGE_LIGHT, STATUS_ORANGE),
        ("12", "Baixas", BG_GREEN_LIGHT, STATUS_GREEN),
    ]))
    story.append(Spacer(1, 12))
    story.append(_make_table(
        [["CVE ID", "CVSS", "Severidade", "Componente",
          u"Descrição", "Status"],
         ["CVE-2026-1234", "9.1", u"Crítica", "OpenSSL 3.0.x",
          "Buffer overflow em handshake TLS",
          _status_dot("Aberta", STATUS_RED)],
         ["CVE-2026-0892", "7.5", "Alta", "nginx 1.24",
          "HTTP request smuggling",
          _status_dot(u"Em correção", STATUS_ORANGE)],
         ["CVE-2026-0456", "6.3", u"Média", "Node.js 20.x",
          u"Prototype pollution em módulo",
          _status_dot(u"Em correção", STATUS_ORANGE)],
         ["CVE-2025-9871", "4.2", u"Média", "PostgreSQL 16",
          "Info disclosure em pg_stat",
          _status_dot("Corrigida", STATUS_GREEN)],
         ["CVE-2025-8834", "3.1", "Baixa", "Redis 7.2",
          "Timing attack em AUTH",
          _status_dot("Corrigida", STATUS_GREEN)]],
        [cw * 0.18, cw * 0.08, cw * 0.12, cw * 0.16, cw * 0.28, cw * 0.18]
    ))
    story.append(PageBreak())

    # === PÁGINA 9 — Logs ===
    story.append(SectionHeader("07", u"Análise de Logs e Detecções"))
    story.append(Spacer(1, 8))
    story.append(KPIBoxes([
        ("1.247", "Total de eventos bloqueados"),
        ("89", u"IPs únicos bloqueados"),
        ("0", u"Invasões confirmadas"),
    ]))
    story.append(Spacer(1, 16))
    story.append(HorizontalBarChart(
        [("SQL Injection", 423), ("XSS", 312), ("Path Traversal", 198),
         ("Brute Force", 187), ("Bot Scraping", 127)],
        title="Eventos por tipo de ataque"
    ))
    story.append(Spacer(1, 14))
    story.append(Paragraph(u"<b>Top 5 IPs Bloqueados</b>", STYLE_BODY))
    story.append(Spacer(1, 4))
    story.append(_make_table(
        [["IP", u"País", "Eventos", "Tipo Principal", u"Ação"],
         ["185.220.101.42", u"Rússia", "312", "SQL Injection", "Bloqueado"],
         ["45.33.32.156", "EUA", "198", "Brute Force", "Bloqueado"],
         ["103.152.220.1", "China", "156", "XSS", "Bloqueado"],
         ["91.240.118.72", u"Ucrânia", "134", "Path Traversal", "Bloqueado"],
         ["23.94.56.89", "EUA", "112", "Bot Scraping", "Rate Limited"]],
        [cw * 0.22, cw * 0.12, cw * 0.11, cw * 0.28, cw * 0.27]
    ))
    story.append(PageBreak())

    # === PÁGINA 10 — Blacklist ===
    story.append(SectionHeader("08", "Monitoramento de Blacklists"))
    story.append(Spacer(1, 10))
    story.append(Paragraph("LIMPO", ParagraphStyle(
        "L", fontName="Helvetica-Bold", fontSize=18,
        textColor=STATUS_GREEN, alignment=TA_CENTER, spaceAfter=4)))
    story.append(Paragraph(
        u"Nenhum IP monitorado está listado em blacklists",
        ParagraphStyle("L2", fontName="Helvetica", fontSize=10,
                       textColor=MUTED_TEXT, alignment=TA_CENTER,
                       spaceAfter=6)))
    story.append(Spacer(1, 10))
    bl_data = [["Blacklist Provider", "IP Verificado", "Status",
                u"Última Verificação"]]
    for p in ["Spamhaus ZEN", "Barracuda", "SORBS", "Spamcop",
              "CBL", "UCEPROTECT", "DNSBL"]:
        ip = "203.0.113.11" if p == "DNSBL" else "203.0.113.10"
        bl_data.append([p, ip, _status_dot("Limpo", STATUS_GREEN),
                        "28/03/2026 12:00"])
    story.append(_make_table(bl_data,
                             [cw * 0.25, cw * 0.22, cw * 0.22, cw * 0.31]))
    story.append(Spacer(1, 10))
    story.append(Paragraph(
        u"Nenhum IP monitorado foi encontrado em listas de bloqueio "
        u"durante o período analisado.", STYLE_MUTED))
    story.append(PageBreak())

    # === PÁGINA 11 — Cloudflare ===
    story.append(SectionHeader("09",
                               u"Cloudflare — Proteção e Performance"))
    story.append(Spacer(1, 8))
    story.append(StatusBoxes([
        ("ATIVO", "WAF", BG_GREEN_LIGHT, STATUS_GREEN),
        ("ATIVO", u"DDoS Protection", BG_GREEN_LIGHT, STATUS_GREEN),
        ("ATIVO", "Bot Management", BG_GREEN_LIGHT, STATUS_GREEN),
    ], box_height=50))
    story.append(Spacer(1, 14))
    story.append(Paragraph(u"<b>Regras WAF Ativas</b>", STYLE_BODY))
    story.append(Spacer(1, 4))
    story.append(_make_table(
        [["Regra", u"Ações no Período", "Modo", "Status"],
         ["OWASP Core Ruleset", "847", "Block",
          _status_dot("Ativo", STATUS_GREEN)],
         ["Rate Limiting (100 req/s)", "234", "Challenge",
          _status_dot("Ativo", STATUS_GREEN)],
         ["Managed Bot Rules", "156", "Block",
          _status_dot("Ativo", STATUS_GREEN)],
         ["Custom Rule: Block /admin", "89", "Block",
          _status_dot("Ativo", STATUS_GREEN)],
         ["IP Access Rules", "12", "Block",
          _status_dot("Ativo", STATUS_GREEN)]],
        [cw * 0.35, cw * 0.20, cw * 0.15, cw * 0.30]
    ))
    story.append(Spacer(1, 14))
    story.append(InfoBox([
        (u"Resumo de Tráfego", "Helvetica-Bold", 10, DARK_TEXT),
        ("Total de requests: 2.4M", "Helvetica", 9, DARK_TEXT),
        ("Requests bloqueados: 1.338 (0.056%)", "Helvetica", 9, DARK_TEXT),
        ("Cache hit ratio: 94.2%", "Helvetica", 9, DARK_TEXT),
    ]))
    story.append(PageBreak())

    # === PÁGINA 12 — LGPD (CORRIGIDO: ícones desenhados) ===
    story.append(SectionHeader("10", u"Conformidade LGPD"))
    story.append(Spacer(1, 10))
    story.append(Paragraph("82%", ParagraphStyle(
        "LS", fontName="Helvetica-Bold", fontSize=28,
        textColor=ELECTRIC_BLUE, alignment=TA_CENTER, leading=34)))
    story.append(Paragraph("ADEQUADO", ParagraphStyle(
        "LA", fontName="Helvetica-Bold", fontSize=14,
        textColor=STATUS_ORANGE, alignment=TA_CENTER, spaceAfter=10)))
    story.append(Spacer(1, 8))
    story.append(LGPDChecklist([
        (True, u"Política de Privacidade publicada e acessível"),
        (True, u"Consentimento para coleta de dados implementado"),
        (True, u"Canal de contato com DPO disponível"),
        (True, u"Registro de operações de tratamento atualizado"),
        (False, u"Banner de cookies necessita atualização"),
        (True, u"Criptografia de dados em trânsito (TLS 1.3)"),
        (True, u"Criptografia de dados em repouso (AES-256)"),
        (False, u"Prazo de retenção de logs não documentado"),
        (True, u"Processo de exclusão de dados implementado"),
        (True, u"Relatório de Impacto (RIPD) vigente"),
    ]))
    story.append(Spacer(1, 14))
    story.append(InfoBox([
        (u"Pendências Identificadas", "Helvetica-Bold", 10, STATUS_ORANGE),
        (u"1. Atualizar banner de cookies com categorias granulares",
         "Helvetica", 9, DARK_TEXT),
        (u"2. Documentar formalmente a política de retenção de logs",
         "Helvetica", 9, DARK_TEXT),
    ], border_color=STATUS_ORANGE, bg_color=BG_ORANGE_LIGHT))
    story.append(PageBreak())

    # === PÁGINA 13 — Resumo IA ===
    story.append(SectionHeader("11", u"Análise por Inteligência Artificial"))
    story.append(Spacer(1, 8))
    story.append(Paragraph("Cyphron AI Engine v2.4", ParagraphStyle(
        "IA", fontName="Helvetica-Bold", fontSize=10,
        textColor=ELECTRIC_BLUE, borderColor=ELECTRIC_BLUE,
        borderWidth=1, borderPadding=6, spaceAfter=8)))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        u"Com base na análise automatizada dos dados coletados no período "
        u"de março de 2026, o Cyphron AI Engine identificou os seguintes "
        u"padrões e insights:", STYLE_BODY))
    story.append(Spacer(1, 4))
    ai_lbl = ParagraphStyle("AL", fontName="Helvetica-Bold", fontSize=10,
                            textColor=ELECTRIC_BLUE, leading=14,
                            spaceBefore=4)
    ai_bdy = ParagraphStyle("AB", fontName="Helvetica", fontSize=9.5,
                            textColor=DARK_TEXT, leading=13,
                            alignment=TA_JUSTIFY, spaceAfter=4)
    for label, body in [
        (u"TENDÊNCIA DE SEGURANÇA",
         u"A postura de segurança da TechCorp Brasil apresenta tendência "
         u"estável com viés de alta. O score médio do período (85.3) está "
         u"4.2 pontos acima da média dos últimos 6 meses, indicando "
         u"maturidade crescente nos processos de segurança."),
        (u"PADRÃO DE ATAQUES",
         u"Observou-se um aumento de 23% em tentativas de SQL Injection "
         u"comparado ao mês anterior, predominantemente originadas de IPs "
         u"na Europa Oriental. Padrão sugere campanha automatizada de "
         u"scanning, sem evidências de ataque dirigido."),
        (u"RISCO PRINCIPAL",
         u"A CVE-2026-1234 (CVSS 9.1) no OpenSSL 3.0.x representa o "
         u"risco mais significativo. Buffer overflow durante handshake TLS "
         u"com exploits públicos disponíveis. Correção imediata "
         u"recomendada (SLA: 48 horas)."),
        (u"PONTO POSITIVO",
         u"Zero incidentes de segurança confirmados pelo terceiro mês "
         u"consecutivo. WAF Cloudflare com eficácia de 99.9% na "
         u"contenção de ameaças automatizadas."),
        (u"PREVISÃO",
         u"Mantido o ritmo atual de correções e monitoramento, o score "
         u"de segurança deve atingir 90+ no próximo ciclo de avaliação."),
    ]:
        story.append(Paragraph(label, ai_lbl))
        story.append(Paragraph(body, ai_bdy))
    story.append(Spacer(1, 10))
    story.append(InfoBox([
        ("Modelo: Cyphron AI v2.4 | Confianca: 94% | Dados: 2.4M eventos",
         "Courier", 8, MUTED_TEXT),
    ]))
    story.append(PageBreak())

    # === PÁGINA 14 — Recomendações ===
    story.append(SectionHeader("12", u"Recomendações Prioritárias"))
    story.append(Spacer(1, 8))
    for num, title, desc, prio, color, prazo, setor in [
        (1, u"Atualizar OpenSSL para versão 3.0.15+",
         u"Corrige CVE-2026-1234 (CVSS 9.1). Buffer overflow ativo com "
         u"exploit público.",
         u"CRÍTICA", STATUS_RED, "48 horas", "Infraestrutura"),
        (2, u"Aplicar patch nginx 1.24.1",
         u"Corrige HTTP request smuggling (CVE-2026-0892).",
         "ALTA", STATUS_ORANGE, "7 dias", "Infraestrutura"),
        (3, u"Renovar certificado SSL staging.techcorp.com.br",
         u"Certificado expirado há 18 dias. Staging exposto.",
         "ALTA", STATUS_ORANGE, "Imediato", "DevOps"),
        (4, u"Atualizar banner de cookies",
         u"Implementar categorias granulares conforme requisitos LGPD.",
         u"MÉDIA", HexColor("#F59E0B"), "15 dias", u"Jurídico/Dev"),
        (5, u"Renovar domínio techcorp.io",
         u"Domínio expirado pode ser registrado por terceiros "
         u"(typosquatting risk).",
         u"MÉDIA", HexColor("#F59E0B"), "7 dias", "TI"),
        (6, u"Documentar política de retenção de logs",
         u"Formalizar prazos de retenção conforme LGPD Art. 16.",
         u"MÉDIA", HexColor("#F59E0B"), "30 dias", u"Jurídico/Compliance"),
        (7, u"Investigar aumento de SQL Injection",
         u"Analisar origem do aumento de 23% e considerar regras WAF "
         u"adicionais.",
         "BAIXA", STATUS_GREEN, "30 dias", u"Segurança"),
    ]:
        story.append(RecommendationCard(num, title, desc, prio, color,
                                        prazo, setor))
        story.append(Spacer(1, 5))

    return story


# ==============================================================================
# MAIN
# ==============================================================================
def main():
    output_file = "cyphron_relatorio_seguranca.pdf"
    story = build_story()

    content_file = tempfile.mktemp(suffix=".pdf")
    doc = SimpleDocTemplate(
        content_file, pagesize=A4,
        leftMargin=MARGIN_LEFT, rightMargin=MARGIN_RIGHT,
        topMargin=MARGIN_TOP + 20, bottomMargin=MARGIN_BOTTOM + 10,
    )
    doc.build(story, onFirstPage=header_footer, onLaterPages=header_footer)

    cover_file = tempfile.mktemp(suffix=".pdf")
    c = Canvas(cover_file, pagesize=A4)
    build_cover(c, None)
    c.save()

    writer = PdfWriter()
    cover_reader = PdfReader(cover_file)
    writer.add_page(cover_reader.pages[0])
    content_reader = PdfReader(content_file)
    for page in content_reader.pages:
        writer.add_page(page)

    with open(output_file, "wb") as f:
        writer.write(f)

    os.unlink(cover_file)
    os.unlink(content_file)

    total = len(cover_reader.pages) + len(content_reader.pages)
    print(f"PDF gerado com sucesso: {output_file}")
    print(f"Total de páginas: {total}")


if __name__ == "__main__":
    main()
