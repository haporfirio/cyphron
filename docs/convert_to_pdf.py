"""Convert ARQUITETURA-CYPHRON.md to a styled PDF using reportlab with Unicode support."""
import re
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm, mm
from reportlab.lib.colors import HexColor, white
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    KeepTogether, HRFlowable, XPreformatted,
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# --- Register TTF fonts for Unicode support ---
WINDOWS_FONTS = Path("C:/Windows/Fonts")

# Consolas for code (supports box-drawing chars)
consolas = WINDOWS_FONTS / "consola.ttf"
consolas_b = WINDOWS_FONTS / "consolab.ttf"
if consolas.exists():
    pdfmetrics.registerFont(TTFont("Consolas", str(consolas)))
    if consolas_b.exists():
        pdfmetrics.registerFont(TTFont("Consolas-Bold", str(consolas_b)))
    CODE_FONT = "Consolas"
else:
    CODE_FONT = "Courier"

# Segoe UI for body text
segoe = WINDOWS_FONTS / "segoeui.ttf"
segoe_b = WINDOWS_FONTS / "segoeuib.ttf"
segoe_i = WINDOWS_FONTS / "segoeuii.ttf"
segoe_bi = WINDOWS_FONTS / "segoeuiz.ttf"
if segoe.exists():
    pdfmetrics.registerFont(TTFont("SegoeUI", str(segoe)))
    pdfmetrics.registerFont(TTFont("SegoeUI-Bold", str(segoe_b)))
    pdfmetrics.registerFont(TTFont("SegoeUI-Italic", str(segoe_i)))
    pdfmetrics.registerFont(TTFont("SegoeUI-BoldItalic", str(segoe_bi)))
    from reportlab.pdfbase.pdfmetrics import registerFontFamily
    registerFontFamily(
        "SegoeUI",
        normal="SegoeUI", bold="SegoeUI-Bold",
        italic="SegoeUI-Italic", boldItalic="SegoeUI-BoldItalic",
    )
    BODY_FONT = "SegoeUI"
    BOLD_FONT = "SegoeUI-Bold"
    ITALIC_FONT = "SegoeUI-Italic"
else:
    BODY_FONT = "Helvetica"
    BOLD_FONT = "Helvetica-Bold"
    ITALIC_FONT = "Helvetica-Oblique"

# --- Colors ---
NAVY = HexColor("#0A1024")
BLUE = HexColor("#0066FF")
LIGHT_BG = HexColor("#f0f6ff")
CODE_BG = HexColor("#1e1e2e")
CODE_FG = HexColor("#cdd6f4")
GRAY = HexColor("#666666")
LIGHT_GRAY = HexColor("#f8f9fc")
BORDER_GRAY = HexColor("#dddddd")
WHITE = white

HERE = Path(__file__).parent
MD_PATH = HERE / "ARQUITETURA-CYPHRON.md"
PDF_PATH = HERE / "ARQUITETURA-CYPHRON.pdf"

# --- Styles ---
BODY = ParagraphStyle(
    "body", fontSize=10, leading=14, textColor=NAVY,
    spaceAfter=6, alignment=TA_JUSTIFY, fontName=BODY_FONT,
)
H1 = ParagraphStyle(
    "h1", parent=BODY,
    fontSize=22, leading=26, textColor=NAVY,
    spaceAfter=4, spaceBefore=24, fontName=BOLD_FONT,
    alignment=TA_LEFT,
)
H2 = ParagraphStyle(
    "h2", parent=BODY,
    fontSize=16, leading=20, textColor=NAVY,
    spaceAfter=4, spaceBefore=20, fontName=BOLD_FONT,
)
H3 = ParagraphStyle(
    "h3", parent=BODY,
    fontSize=13, leading=16, textColor=BLUE,
    spaceAfter=4, spaceBefore=14, fontName=BOLD_FONT,
)
H4 = ParagraphStyle(
    "h4", parent=BODY,
    fontSize=11, leading=14, textColor=HexColor("#333333"),
    spaceAfter=3, spaceBefore=10, fontName=BOLD_FONT,
)
CODE_STYLE = ParagraphStyle(
    "code",
    fontName=CODE_FONT, fontSize=7, leading=9,
    textColor=CODE_FG, backColor=CODE_BG,
    leftIndent=6, rightIndent=6,
    spaceBefore=6, spaceAfter=6,
    borderPadding=(6, 8, 6, 8),
)
BLOCKQUOTE = ParagraphStyle(
    "blockquote", parent=BODY,
    fontSize=11, leading=15, textColor=HexColor("#555555"),
    leftIndent=16, borderColor=BLUE, borderWidth=3,
    borderPadding=(8, 12, 8, 12), backColor=LIGHT_BG,
    spaceBefore=8, spaceAfter=8, fontName=ITALIC_FONT,
)
TABLE_HEADER = ParagraphStyle(
    "th", fontSize=9, leading=12, textColor=WHITE,
    fontName=BOLD_FONT, alignment=TA_LEFT,
)
TABLE_CELL = ParagraphStyle(
    "td", fontSize=9, leading=12, textColor=NAVY,
    fontName=BODY_FONT, alignment=TA_LEFT,
)
BULLET = ParagraphStyle(
    "bullet", parent=BODY,
    fontSize=10, leading=14, textColor=NAVY,
    leftIndent=20, bulletIndent=8, spaceAfter=3,
    bulletFontName=BODY_FONT, bulletFontSize=10,
)
TITLE_STYLE = ParagraphStyle(
    "title", fontSize=28, leading=34, textColor=NAVY,
    fontName=BOLD_FONT, alignment=TA_CENTER,
    spaceBefore=80, spaceAfter=4,
)
SUBTITLE_STYLE = ParagraphStyle(
    "subtitle", fontSize=12, leading=16, textColor=GRAY,
    fontName=ITALIC_FONT, alignment=TA_CENTER,
    spaceAfter=40,
)


def escape_xml(text):
    text = text.replace("&", "&amp;")
    text = text.replace("<", "&lt;")
    text = text.replace(">", "&gt;")
    return text


def inline_format(text):
    # Bold + italic
    text = re.sub(r'\*\*\*(.+?)\*\*\*', rf'<font face="{BOLD_FONT}"><i>\1</i></font>', text)
    # Bold
    text = re.sub(r'\*\*(.+?)\*\*', rf'<font face="{BOLD_FONT}">\1</font>', text)
    # Italic
    text = re.sub(r'\*(.+?)\*', r'<i>\1</i>', text)
    # Inline code
    text = re.sub(
        r'`([^`]+)`',
        rf'<font face="{CODE_FONT}" size="8.5" color="#0066FF">\1</font>',
        text,
    )
    return text


def parse_table(lines):
    rows = []
    for line in lines:
        line = line.strip()
        if line.startswith("|"):
            line = line[1:]
        if line.endswith("|"):
            line = line[:-1]
        cells = [c.strip() for c in line.split("|")]
        rows.append(cells)

    if len(rows) < 2:
        return None, None

    header = rows[0]
    data_rows = []
    for row in rows[1:]:
        if all(re.match(r'^[-:]+$', c) for c in row):
            continue
        data_rows.append(row)
    return header, data_rows


def build_table_flowable(header, data_rows):
    col_count = len(header)
    header_cells = [Paragraph(inline_format(escape_xml(h)), TABLE_HEADER) for h in header]

    table_data = [header_cells]
    for row in data_rows:
        while len(row) < col_count:
            row.append("")
        cells = [Paragraph(inline_format(escape_xml(c)), TABLE_CELL) for c in row[:col_count]]
        table_data.append(cells)

    avail_width = A4[0] - 4.4 * cm
    col_widths = [avail_width / col_count] * col_count

    t = Table(table_data, colWidths=col_widths, repeatRows=1)

    style_cmds = [
        ('BACKGROUND', (0, 0), (-1, 0), NAVY),
        ('TEXTCOLOR', (0, 0), (-1, 0), WHITE),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
        ('TOPPADDING', (0, 0), (-1, 0), 8),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 5),
        ('TOPPADDING', (0, 1), (-1, -1), 5),
        ('GRID', (0, 0), (-1, 0), 0.5, NAVY),
        ('LINEBELOW', (0, 1), (-1, -1), 0.5, BORDER_GRAY),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
    ]
    for i in range(1, len(table_data)):
        if i % 2 == 0:
            style_cmds.append(('BACKGROUND', (0, i), (-1, i), LIGHT_GRAY))

    t.setStyle(TableStyle(style_cmds))
    return t


def add_page_decorations(canvas, doc):
    canvas.saveState()
    # Top bar
    canvas.setFillColor(NAVY)
    canvas.rect(0, A4[1] - 12 * mm, A4[0], 12 * mm, fill=1, stroke=0)
    canvas.setFillColor(BLUE)
    canvas.rect(0, A4[1] - 12.5 * mm, A4[0], 0.8 * mm, fill=1, stroke=0)

    # Header text
    canvas.setFillColor(WHITE)
    canvas.setFont(BOLD_FONT, 8)
    canvas.drawString(2.2 * cm, A4[1] - 8.5 * mm, "CYPHRON \u2014 Arquitetura Completa")
    canvas.drawRightString(A4[0] - 2.2 * cm, A4[1] - 8.5 * mm, "v1.0 | Mar\u00e7o 2026")

    # Footer
    canvas.setFillColor(GRAY)
    canvas.setFont(BODY_FONT, 8)
    canvas.drawCentredString(A4[0] / 2, 1.2 * cm, f"P\u00e1gina {doc.page}")

    # Bottom accent
    canvas.setStrokeColor(BLUE)
    canvas.setLineWidth(1)
    canvas.line(2.2 * cm, 1.8 * cm, A4[0] - 2.2 * cm, 1.8 * cm)

    canvas.restoreState()


def convert():
    md_text = MD_PATH.read_text(encoding="utf-8")
    lines = md_text.split("\n")

    story = []
    i = 0
    is_first_h1 = True
    in_code_block = False
    code_lines = []

    while i < len(lines):
        line = lines[i]

        # --- Code blocks ---
        if line.strip().startswith("```"):
            if in_code_block:
                in_code_block = False
                code_text = "\n".join(code_lines)
                code_text_esc = escape_xml(code_text)
                # XPreformatted preserves whitespace AND supports font embedding
                pf = XPreformatted(code_text_esc, CODE_STYLE)
                story.append(pf)
                code_lines = []
            else:
                in_code_block = True
                code_lines = []
            i += 1
            continue

        if in_code_block:
            code_lines.append(line)
            i += 1
            continue

        stripped = line.strip()

        # Skip empty lines
        if not stripped:
            i += 1
            continue

        # Horizontal rule
        if re.match(r'^-{3,}$', stripped):
            story.append(Spacer(1, 6))
            story.append(HRFlowable(
                width="100%", thickness=1.5,
                color=BORDER_GRAY, spaceAfter=6, spaceBefore=6,
            ))
            i += 1
            continue

        # Tables
        if stripped.startswith("|") and i + 1 < len(lines) and "|" in lines[i + 1]:
            table_lines = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                table_lines.append(lines[i])
                i += 1
            header, data_rows = parse_table(table_lines)
            if header and data_rows:
                t = build_table_flowable(header, data_rows)
                story.append(Spacer(1, 4))
                story.append(t)
                story.append(Spacer(1, 4))
            continue

        # Headers
        h_match = re.match(r'^(#{1,4})\s+(.+)$', stripped)
        if h_match:
            level = len(h_match.group(1))
            text = h_match.group(2)
            text = inline_format(escape_xml(text))

            if level == 1:
                if is_first_h1:
                    story.append(Spacer(1, 100))
                    story.append(Paragraph(text, TITLE_STYLE))
                    is_first_h1 = False
                else:
                    story.append(Spacer(1, 8))
                    story.append(Paragraph(text, H1))
                    story.append(HRFlowable(
                        width="100%", thickness=2, color=BLUE,
                        spaceAfter=8, spaceBefore=0,
                    ))
            elif level == 2:
                story.append(Paragraph(text, H2))
                story.append(HRFlowable(
                    width="100%", thickness=1.5, color=BLUE,
                    spaceAfter=6, spaceBefore=0,
                ))
            elif level == 3:
                story.append(Paragraph(text, H3))
            elif level == 4:
                story.append(Paragraph(text, H4))
            i += 1
            continue

        # Blockquote
        if stripped.startswith(">"):
            bq_lines = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                bq_lines.append(lines[i].strip().lstrip(">").strip())
                i += 1
            bq_text = " ".join(bq_lines)
            bq_text = inline_format(escape_xml(bq_text))
            story.append(Paragraph(bq_text, BLOCKQUOTE))
            continue

        # Bullet list
        if re.match(r'^[-*]\s+', stripped):
            text = re.sub(r'^[-*]\s+', '', stripped)
            text = inline_format(escape_xml(text))
            story.append(Paragraph(text, BULLET, bulletText="\u2022"))
            i += 1
            continue

        # Numbered list
        num_match = re.match(r'^(\d+)\.\s+(.+)$', stripped)
        if num_match:
            num = num_match.group(1)
            text = inline_format(escape_xml(num_match.group(2)))
            story.append(Paragraph(text, BULLET, bulletText=f"{num}."))
            i += 1
            continue

        # Regular paragraph — gather continuation lines
        para_lines = [stripped]
        i += 1
        while i < len(lines):
            ns = lines[i].strip()
            if not ns or ns.startswith("#") or ns.startswith("|") or ns.startswith("```"):
                break
            if ns.startswith(">") or re.match(r'^[-*]\s+', ns) or re.match(r'^\d+\.\s+', ns):
                break
            if re.match(r'^-{3,}$', ns):
                break
            para_lines.append(ns)
            i += 1

        text = " ".join(para_lines)
        text = inline_format(escape_xml(text))
        story.append(Paragraph(text, BODY))

    # --- Build PDF ---
    doc = SimpleDocTemplate(
        str(PDF_PATH),
        pagesize=A4,
        topMargin=2 * cm,
        bottomMargin=2.5 * cm,
        leftMargin=2.2 * cm,
        rightMargin=2.2 * cm,
        title="Arquitetura Cyphron v1.0",
        author="Cyphron Team",
        subject="Documenta\u00e7\u00e3o de Arquitetura",
    )

    doc.build(story, onFirstPage=add_page_decorations, onLaterPages=add_page_decorations)
    print(f"PDF gerado com sucesso: {PDF_PATH}")
    print(f"Tamanho: {PDF_PATH.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    convert()
