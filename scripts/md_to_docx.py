"""Convert a structured Markdown report into a styled Word docx.

Matches the visual conventions used in the friend's reference report:
  - Arial font throughout
  - Navy-blue main headings (#1F3864)
  - Mid-blue sub-headings (#2E5C99)
  - A4 page size, 1" margins
  - Page numbers in footer
  - Tables with light blue header row and alternating row shading
  - Code blocks in monospace, light gray background
  - Bullet lists

Markdown features supported:
  - # H1, ## H2, ### H3
  - **bold**, *italic*, `inline code`
  - Tables  | col | col |
  - Bullet lists with - or *
  - Numbered lists with 1.
  - Code blocks with ``` ... ```
  - Horizontal rules (---)
  - Blockquotes (> text)

Not supported (intentionally — none used in the report):
  - Images
  - Reference-style links
  - Nested lists deeper than one level

Usage:
    python scripts/md_to_docx.py reports/semester1_report.md reports/semester1_report.docx
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import Iterable, Optional

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_ROW_HEIGHT_RULE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.shared import Pt, RGBColor, Cm, Inches


# --- Style helpers ---------------------------------------------------------

NAVY = RGBColor(0x1F, 0x38, 0x64)
MIDBLUE = RGBColor(0x2E, 0x5C, 0x99)
GREY = RGBColor(0x55, 0x55, 0x55)
BODY = RGBColor(0x1E, 0x29, 0x3B)


def set_cell_shading(cell, color_hex: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color_hex)
    tc_pr.append(shd)


def add_page_number_field(paragraph) -> None:
    run = paragraph.add_run()
    fld_char1 = OxmlElement("w:fldChar")
    fld_char1.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.text = "PAGE"
    fld_char2 = OxmlElement("w:fldChar")
    fld_char2.set(qn("w:fldCharType"), "end")
    run._r.append(fld_char1)
    run._r.append(instr)
    run._r.append(fld_char2)


def apply_run_style(run, *, bold: bool = False, italic: bool = False,
                    color: Optional[RGBColor] = None, size: Optional[int] = None,
                    font: str = "Arial", mono: bool = False) -> None:
    run.bold = bold
    run.italic = italic
    if color is not None:
        run.font.color.rgb = color
    if size is not None:
        run.font.size = Pt(size)
    run.font.name = "Consolas" if mono else font
    # Force the East Asian font too so CJK characters don't reset to MS Mincho
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    rFonts.set(qn("w:ascii"), "Consolas" if mono else font)
    rFonts.set(qn("w:hAnsi"), "Consolas" if mono else font)
    rFonts.set(qn("w:eastAsia"), "Consolas" if mono else font)
    rFonts.set(qn("w:cs"), "Consolas" if mono else font)


# --- Inline-markdown parsing ----------------------------------------------

INLINE_TOKEN = re.compile(
    r"(\*\*[^*]+?\*\*|"      # bold
    r"\*[^*\s][^*]*?\*|"     # italic
    r"`[^`]+?`)"             # inline code
)


def render_inlines(paragraph, text: str, *, default_size: int = 11) -> None:
    parts = INLINE_TOKEN.split(text)
    for part in parts:
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            run = paragraph.add_run(part[2:-2])
            apply_run_style(run, bold=True, size=default_size, color=BODY)
        elif part.startswith("*") and part.endswith("*"):
            run = paragraph.add_run(part[1:-1])
            apply_run_style(run, italic=True, size=default_size, color=BODY)
        elif part.startswith("`") and part.endswith("`"):
            run = paragraph.add_run(part[1:-1])
            apply_run_style(run, mono=True, size=default_size, color=BODY)
        else:
            run = paragraph.add_run(part)
            apply_run_style(run, size=default_size, color=BODY)


# --- Block parsing --------------------------------------------------------

def is_table_row(line: str) -> bool:
    return line.startswith("|") and line.rstrip().endswith("|")


def parse_table(lines: list[str], idx: int) -> tuple[list[list[str]], int]:
    """Parse a contiguous markdown table starting at lines[idx]. Returns (rows, new_idx)."""
    rows = []
    while idx < len(lines) and is_table_row(lines[idx]):
        row = [c.strip() for c in lines[idx].strip().strip("|").split("|")]
        rows.append(row)
        idx += 1
    # Drop the separator row (--- ---) if present
    if len(rows) >= 2 and all(re.fullmatch(r":?-+:?", c.replace(" ", "")) for c in rows[1]):
        rows = [rows[0]] + rows[2:]
    return rows, idx


def parse_code_block(lines: list[str], idx: int) -> tuple[list[str], int]:
    """Parse ```...``` block starting at lines[idx] (the opening fence). Returns (lines, new_idx)."""
    idx += 1  # skip opening fence
    code_lines = []
    while idx < len(lines) and not lines[idx].startswith("```"):
        code_lines.append(lines[idx])
        idx += 1
    idx += 1  # skip closing fence
    return code_lines, idx


# --- Document rendering ---------------------------------------------------

def add_h1(doc, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(20)
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    apply_run_style(run, bold=True, color=NAVY, size=16)


def add_h2(doc, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    apply_run_style(run, bold=True, color=MIDBLUE, size=13)


def add_h3(doc, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    apply_run_style(run, bold=True, color=BODY, size=11)


def add_body_paragraph(doc, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.15
    render_inlines(p, text)


def add_bullet(doc, text: str, *, level: int = 0) -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.left_indent = Inches(0.25 + 0.25 * level)
    render_inlines(p, text)


def add_numbered(doc, text: str) -> None:
    p = doc.add_paragraph(style="List Number")
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    render_inlines(p, text)


def add_code_block(doc, lines: list[str]) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.left_indent = Inches(0.3)
    # Light-gray background via shading on the paragraph's pPr is not directly
    # supported by python-docx; we use a single-row 1-col table instead for
    # the visual effect.
    table = doc.add_table(rows=1, cols=1)
    table.autofit = False
    cell = table.cell(0, 0)
    set_cell_shading(cell, "F5F5F5")
    cell.width = Inches(6.3)
    # Clear the default empty paragraph
    cell.paragraphs[0].text = ""
    for ln in lines:
        cp = cell.add_paragraph()
        cp.paragraph_format.space_before = Pt(0)
        cp.paragraph_format.space_after = Pt(0)
        run = cp.add_run(ln if ln else " ")
        apply_run_style(run, mono=True, size=9, color=BODY)
    # Remove the first empty paragraph if any
    if cell.paragraphs[0].text == "":
        p0 = cell.paragraphs[0]
        p0._element.getparent().remove(p0._element)


def add_table(doc, rows: list[list[str]]) -> None:
    if not rows:
        return
    n_cols = len(rows[0])
    table = doc.add_table(rows=len(rows), cols=n_cols)
    table.autofit = False
    table.style = "Light Grid Accent 1"
    for r_idx, row in enumerate(rows):
        for c_idx in range(n_cols):
            cell_text = row[c_idx] if c_idx < len(row) else ""
            cell = table.cell(r_idx, c_idx)
            cell.text = ""  # clear default
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            # Header row
            if r_idx == 0:
                set_cell_shading(cell, "1F3864")
                run = p.add_run(cell_text.strip("*"))
                apply_run_style(run, bold=True, color=RGBColor(0xFF, 0xFF, 0xFF), size=10)
            else:
                if r_idx % 2 == 0:
                    set_cell_shading(cell, "EBF1F8")
                render_inlines(p, cell_text, default_size=10)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    # Spacing after table
    p_after = doc.add_paragraph()
    p_after.paragraph_format.space_after = Pt(8)


def add_horizontal_rule(doc) -> None:
    p = doc.add_paragraph()
    pPr = p._element.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "2E5C99")
    pBdr.append(bottom)
    pPr.append(pBdr)


def add_blockquote(doc, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.4)
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(4)
    pPr = p._element.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    left = OxmlElement("w:left")
    left.set(qn("w:val"), "single")
    left.set(qn("w:sz"), "12")
    left.set(qn("w:space"), "8")
    left.set(qn("w:color"), "2E5C99")
    pBdr.append(left)
    pPr.append(pBdr)
    render_inlines(p, text)


# --- Title and metadata block --------------------------------------------

def render_title_block(doc, md_lines: list[str]) -> int:
    """The report starts with a title (# H1), subtitle (## H2), and a metadata
    block (## ... or text). Render these centred at the top of the page, then
    return the line index where regular content begins."""
    # Find the first '## Abstract' line; everything before it is the title block
    abstract_idx = None
    for i, line in enumerate(md_lines):
        if line.strip().lower() == "## abstract":
            abstract_idx = i
            break
    if abstract_idx is None:
        return 0

    # Pull title and subtitle from the first H1 and H2
    title_text = None
    subtitle_text = None
    for line in md_lines[:abstract_idx]:
        if line.startswith("# ") and title_text is None:
            title_text = line[2:].strip()
        elif line.startswith("## ") and subtitle_text is None:
            subtitle_text = line[3:].strip()
        if title_text and subtitle_text:
            break

    # Title page
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(40)
    p.paragraph_format.space_after = Pt(8)
    run = p.add_run(title_text or "")
    apply_run_style(run, bold=True, color=NAVY, size=22)

    if subtitle_text:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(24)
        run = p.add_run(subtitle_text)
        apply_run_style(run, color=MIDBLUE, size=15)

    # Collect any bold metadata lines (**...**) in the title block
    for line in md_lines[:abstract_idx]:
        s = line.strip()
        if s.startswith("**") and s.endswith("**"):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(4)
            run = p.add_run(s.strip("*"))
            apply_run_style(run, bold=True, color=GREY, size=12)

    # Render the metadata table (if a table appears in the title block)
    idx = 0
    while idx < abstract_idx:
        line = md_lines[idx]
        if is_table_row(line):
            rows, idx = parse_table(md_lines, idx)
            add_table(doc, rows)
        else:
            idx += 1

    # Page break before the rest of the document
    doc.add_page_break()
    return abstract_idx


# --- Footer ----------------------------------------------------------------

def add_footer(doc) -> None:
    section = doc.sections[0]
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("Page ")
    apply_run_style(run, color=GREY, size=9)
    add_page_number_field(p)


# --- Main ------------------------------------------------------------------

def render_markdown(doc, md_text: str) -> None:
    lines = md_text.split("\n")
    start_idx = render_title_block(doc, lines)
    idx = start_idx
    while idx < len(lines):
        line = lines[idx]
        rstripped = line.rstrip()

        if not rstripped:
            idx += 1
            continue

        # Horizontal rule
        if rstripped == "---":
            add_horizontal_rule(doc)
            idx += 1
            continue

        # Headings
        if rstripped.startswith("### "):
            add_h3(doc, rstripped[4:])
            idx += 1
            continue
        if rstripped.startswith("## "):
            add_h2(doc, rstripped[3:])
            idx += 1
            continue
        if rstripped.startswith("# "):
            add_h1(doc, rstripped[2:])
            idx += 1
            continue

        # Code block
        if rstripped.startswith("```"):
            code_lines, idx = parse_code_block(lines, idx)
            add_code_block(doc, code_lines)
            continue

        # Table
        if is_table_row(line):
            rows, idx = parse_table(lines, idx)
            add_table(doc, rows)
            continue

        # Bullet list (markdown - or *)
        if re.match(r"^[-*] +", line):
            text = re.sub(r"^[-*] +", "", line.rstrip())
            add_bullet(doc, text)
            idx += 1
            continue

        # Numbered list (1., 2., etc.)
        if re.match(r"^\d+\. +", line):
            text = re.sub(r"^\d+\. +", "", line.rstrip())
            add_numbered(doc, text)
            idx += 1
            continue

        # Blockquote
        if rstripped.startswith("> "):
            add_blockquote(doc, rstripped[2:])
            idx += 1
            continue

        # Italic-only line (often used for section closers like "*End of...*")
        if rstripped.startswith("*") and rstripped.endswith("*") and not rstripped.startswith("**"):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(12)
            p.paragraph_format.space_after = Pt(4)
            run = p.add_run(rstripped[1:-1])
            apply_run_style(run, italic=True, color=GREY, size=10)
            idx += 1
            continue

        # Body paragraph (potentially multi-line, joined by space until blank line)
        para_lines = [line.rstrip()]
        idx += 1
        while idx < len(lines):
            nxt = lines[idx]
            if (not nxt.strip()
                    or nxt.startswith("#")
                    or nxt.startswith("```")
                    or is_table_row(nxt)
                    or re.match(r"^[-*] ", nxt)
                    or re.match(r"^\d+\. ", nxt)
                    or nxt.startswith("> ")
                    or nxt.rstrip() == "---"):
                break
            para_lines.append(nxt.rstrip())
            idx += 1
        para_text = " ".join(para_lines).strip()
        if para_text:
            add_body_paragraph(doc, para_text)


def build_document(md_path: Path, docx_path: Path) -> None:
    doc = Document()

    # Page setup: A4, 1 inch margins
    section = doc.sections[0]
    section.page_height = Cm(29.7)
    section.page_width = Cm(21.0)
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)

    # Default styles
    style = doc.styles["Normal"]
    style.font.name = "Arial"
    style.font.size = Pt(11)
    style.font.color.rgb = BODY

    md_text = md_path.read_text(encoding="utf-8")
    render_markdown(doc, md_text)
    add_footer(doc)

    doc.save(docx_path)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="Path to the markdown source.")
    parser.add_argument("output", help="Path to write the docx.")
    args = parser.parse_args()

    md_path = Path(args.input)
    if not md_path.is_absolute():
        md_path = Path.cwd() / md_path
    docx_path = Path(args.output)
    if not docx_path.is_absolute():
        docx_path = Path.cwd() / docx_path
    docx_path.parent.mkdir(parents=True, exist_ok=True)

    build_document(md_path, docx_path)
    size_kb = docx_path.stat().st_size / 1024
    print(f"Wrote {docx_path} ({size_kb:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
