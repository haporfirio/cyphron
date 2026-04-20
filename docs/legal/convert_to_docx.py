"""Convert the service-agreement markdown draft into a Word document.

Output goes to docs/legal/contrato-prestacao-servicos.docx so the lawyer
can revise it with Word's track-changes / comments. The internal
"NOTAS PARA REVISÃO DO ADVOGADO" section is stripped on the way out
because it is guidance for Henrique, not part of the contract that
should reach the lawyer.

Run from the repo root:
    python docs/legal/convert_to_docx.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, Cm

SRC = Path(__file__).parent / "contrato-prestacao-servicos.md"
DST = Path(__file__).parent / "contrato-prestacao-servicos.docx"

# Lines starting at this header (inclusive) are dropped — they are notes
# meant for Henrique, not part of the contract a lawyer should see.
INTERNAL_NOTES_HEADER = "# NOTAS PARA REVISÃO DO ADVOGADO"

BOLD_RE = re.compile(r"\*\*([^*]+)\*\*")
INLINE_CODE_RE = re.compile(r"`([^`]+)`")


def load_contract_lines(path: Path) -> list[str]:
    raw = path.read_text(encoding="utf-8").splitlines()
    cleaned: list[str] = []
    for line in raw:
        if line.strip().startswith(INTERNAL_NOTES_HEADER):
            break
        cleaned.append(line)
    # Trim trailing blockquote / DRAFT banner — that note is also internal.
    return [
        l for l in cleaned
        if not l.strip().startswith(">")
    ]


def add_runs_with_formatting(paragraph, text: str) -> None:
    """Render **bold** and `code` inside one paragraph as separate runs."""
    pos = 0
    pattern = re.compile(r"(\*\*[^*]+\*\*|`[^`]+`)")
    for match in pattern.finditer(text):
        start, end = match.span()
        if start > pos:
            paragraph.add_run(text[pos:start])
        token = match.group(0)
        if token.startswith("**"):
            run = paragraph.add_run(token[2:-2])
            run.bold = True
        else:
            run = paragraph.add_run(token[1:-1])
            run.italic = True  # placeholders [PREENCHER] still read as `code`
        pos = end
    if pos < len(text):
        paragraph.add_run(text[pos:])


def add_heading(doc: Document, text: str, level: int) -> None:
    h = doc.add_heading(level=level)
    h.alignment = WD_ALIGN_PARAGRAPH.LEFT
    add_runs_with_formatting(h, text)


def add_table_row(table, cells: list[str], header: bool = False) -> None:
    row = table.add_row().cells if table.rows else table.rows[0].cells
    if not table.rows or len(table.rows) == 1:
        # First add_row already added a row — recover correctly
        pass
    # Simplify: re-create each call
    for idx, content in enumerate(cells):
        cell = row[idx]
        cell.text = ""
        p = cell.paragraphs[0]
        add_runs_with_formatting(p, content)
        if header:
            for run in p.runs:
                run.bold = True


def parse_table_block(lines: list[str], start: int) -> tuple[list[list[str]], int]:
    """Read a markdown pipe table starting at `start`. Returns (rows, next_index).

    Skips the alignment row (`| --- | --- |`).
    """
    rows: list[list[str]] = []
    i = start
    while i < len(lines):
        line = lines[i].rstrip()
        if not line.startswith("|"):
            break
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        # Detect alignment row
        if all(re.fullmatch(r":?-+:?", c) for c in cells):
            i += 1
            continue
        rows.append(cells)
        i += 1
    return rows, i


def convert() -> None:
    if not SRC.exists():
        sys.exit(f"Source markdown not found: {SRC}")

    lines = load_contract_lines(SRC)
    doc = Document()

    # Tighter base font for legal density
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)
    section = doc.sections[0]
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)
    section.top_margin = Cm(2.0)
    section.bottom_margin = Cm(2.0)

    i = 0
    while i < len(lines):
        line = lines[i].rstrip()

        # Heading levels
        if line.startswith("# "):
            add_heading(doc, line[2:].strip(), level=0)
            i += 1
            continue
        if line.startswith("## "):
            add_heading(doc, line[3:].strip(), level=1)
            i += 1
            continue
        if line.startswith("### "):
            add_heading(doc, line[4:].strip(), level=2)
            i += 1
            continue

        # Horizontal rule -> empty paragraph + page break-ish separator
        if line.strip() in {"---", "***"}:
            doc.add_paragraph()
            i += 1
            continue

        # Pipe table
        if line.startswith("|"):
            rows, next_i = parse_table_block(lines, i)
            if rows:
                ncols = max(len(r) for r in rows)
                table = doc.add_table(rows=0, cols=ncols)
                table.style = "Light Grid Accent 1"
                for ridx, row_cells in enumerate(rows):
                    while len(row_cells) < ncols:
                        row_cells.append("")
                    word_row = table.add_row().cells
                    for cidx, content in enumerate(row_cells):
                        cell = word_row[cidx]
                        cell.text = ""
                        p = cell.paragraphs[0]
                        add_runs_with_formatting(p, content)
                        if ridx == 0:
                            for run in p.runs:
                                run.bold = True
            i = next_i
            continue

        # Bullet list
        if line.lstrip().startswith("- "):
            bullet_text = line.lstrip()[2:]
            p = doc.add_paragraph(style="List Bullet")
            add_runs_with_formatting(p, bullet_text)
            i += 1
            continue

        # Numbered list
        if re.match(r"^\d+\.\s+", line.lstrip()):
            content = re.sub(r"^\d+\.\s+", "", line.lstrip())
            p = doc.add_paragraph(style="List Number")
            add_runs_with_formatting(p, content)
            i += 1
            continue

        # Empty line -> spacer
        if not line.strip():
            doc.add_paragraph()
            i += 1
            continue

        # Default paragraph
        p = doc.add_paragraph()
        add_runs_with_formatting(p, line)
        i += 1

    doc.save(DST)
    print(f"OK -> {DST.relative_to(Path.cwd()) if DST.is_relative_to(Path.cwd()) else DST}")


if __name__ == "__main__":
    convert()
