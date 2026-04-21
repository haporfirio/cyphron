"""Render OPERACOES.md as a printable PDF via Playwright.

Usage:
    python docs/convert_md_to_pdf.py [source.md] [output.pdf]

Defaults to docs/OPERACOES.md -> docs/OPERACOES.pdf. The markdown is
rendered with the standard `markdown` library (fenced_code + tables
extensions) and wrapped in a small HTML template with inline CSS that
targets both mobile reading and A4 printing. Playwright then drives a
headless Chromium through `page.pdf()` to produce the final document.

This mirrors the stack the backend already uses for report generation
(Playwright), so there's no new heavy dependency and the output
matches the look-and-feel of client-facing PDFs.
"""
from __future__ import annotations

import sys
from pathlib import Path
from html import escape

import markdown
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
DEFAULT_SRC = ROOT / "OPERACOES.md"
DEFAULT_DST = ROOT / "OPERACOES.pdf"


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="utf-8">
    <title>{title}</title>
    <style>
        @page {{
            size: A4;
            margin: 20mm 18mm 20mm 18mm;
        }}
        html, body {{
            font-family: -apple-system, 'Segoe UI', 'Helvetica Neue', Arial, sans-serif;
            color: #111827;
            line-height: 1.55;
            font-size: 10.5pt;
            margin: 0;
            padding: 0;
        }}
        h1 {{
            font-size: 22pt;
            margin: 0 0 6pt 0;
            color: #0B1220;
            border-bottom: 3px solid #00C853;
            padding-bottom: 6pt;
        }}
        h2 {{
            font-size: 15pt;
            margin: 22pt 0 8pt 0;
            color: #0B1220;
            border-bottom: 1px solid #E5E7EB;
            padding-bottom: 3pt;
            page-break-after: avoid;
        }}
        h3 {{
            font-size: 12.5pt;
            margin: 14pt 0 6pt 0;
            color: #1F2937;
            page-break-after: avoid;
        }}
        h4 {{
            font-size: 11pt;
            margin: 10pt 0 4pt 0;
            color: #374151;
            page-break-after: avoid;
        }}
        p, li {{
            margin: 4pt 0;
        }}
        ul, ol {{
            margin: 6pt 0 6pt 18pt;
            padding: 0;
        }}
        li {{
            margin: 2pt 0;
        }}
        code {{
            font-family: 'SF Mono', 'Consolas', 'Monaco', monospace;
            background: #F3F4F6;
            padding: 1pt 4pt;
            border-radius: 3pt;
            font-size: 9.5pt;
            color: #0F172A;
        }}
        pre {{
            background: #F3F4F6;
            padding: 10pt 12pt;
            border-left: 3px solid #00C853;
            border-radius: 4pt;
            font-size: 9.5pt;
            overflow-x: auto;
            page-break-inside: avoid;
        }}
        pre code {{
            background: transparent;
            padding: 0;
            font-size: 9.5pt;
        }}
        blockquote {{
            margin: 10pt 0;
            padding: 8pt 14pt;
            border-left: 3px solid #00C853;
            background: #F0FDF4;
            color: #374151;
            font-style: italic;
        }}
        table {{
            border-collapse: collapse;
            width: 100%;
            margin: 10pt 0;
            font-size: 9.5pt;
            page-break-inside: auto;
        }}
        thead {{
            background: #F3F4F6;
        }}
        th, td {{
            border: 1px solid #D1D5DB;
            padding: 5pt 8pt;
            text-align: left;
            vertical-align: top;
        }}
        th {{
            font-weight: 600;
            color: #0B1220;
        }}
        a {{
            color: #0066FF;
            text-decoration: none;
        }}
        hr {{
            border: none;
            border-top: 1px solid #E5E7EB;
            margin: 18pt 0;
        }}
        strong {{
            color: #0B1220;
        }}
    </style>
</head>
<body>
{body}
</body>
</html>
"""


def convert(src: Path, dst: Path) -> None:
    if not src.exists():
        sys.exit(f"Arquivo fonte nao encontrado: {src}")

    md_text = src.read_text(encoding="utf-8")
    html_body = markdown.markdown(
        md_text,
        extensions=[
            "fenced_code",
            "tables",
            "sane_lists",
            "toc",
        ],
        output_format="html5",
    )

    title = src.stem.replace("_", " ").replace("-", " ").title()
    html_doc = HTML_TEMPLATE.format(title=escape(title), body=html_body)

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            page = browser.new_page()
            page.set_content(html_doc, wait_until="domcontentloaded")
            page.pdf(
                path=str(dst),
                format="A4",
                print_background=True,
                margin={"top": "20mm", "bottom": "20mm", "left": "18mm", "right": "18mm"},
            )
        finally:
            browser.close()

    size_kb = dst.stat().st_size / 1024
    rel = dst.relative_to(Path.cwd()) if dst.is_relative_to(Path.cwd()) else dst
    print(f"OK -> {rel} ({size_kb:.0f} KB)")


if __name__ == "__main__":
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_SRC
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT_DST
    convert(src, dst)
