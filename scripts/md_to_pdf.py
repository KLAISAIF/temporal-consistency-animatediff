"""Convert a Markdown report directly into a styled PDF using reportlab.

Matches the visual conventions used in the docx version:
  - Arial-family fonts (Helvetica fallback)
  - Navy main headings (#1F3864)
  - Mid-blue sub-headings (#2E5C99)
  - A4 page size, 2.5 cm margins
  - Page numbers in footer
  - Tables with light-blue header row and alternating shading
  - Code blocks in monospace with grey background
  - Bullet lists

Markdown features supported:
  - # H1, ## H2, ### H3
  - **bold**, *italic*, `inline code`
  - Tables  | col | col |
  - Bullet lists with - or *
  - Numbered lists with 1.
  - Code blocks with ```
  - Horizontal rules (---)
  - Blockquotes (> text)

Usage:
    python scripts/md_to_pdf.py <input.md> <output.pdf>
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm, mm
from reportlab.lib.enums import TA_JUSTIFY, TA_LEFT, TA_CENTER, TA_RIGHT
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether,
    PageBreak, Flowable, Preformatted,
)
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

NAVY = colors.HexColor("#1F3864")
MIDBLUE = colors.HexColor("#2E5C99")
INK = colors.HexColor("#1E293B")
MUTED = colors.HexColor("#64748B")
LIGHT_BLUE = colors.HexColor("#EBF1F8")
LIGHT_GREY = colors.HexColor("#F5F5F5")
GREY_BORDER = colors.HexColor("#CCCCCC")

# Try to register Arial. Fall back silently to Helvetica if not available.
ARIAL_REGISTERED = False
ARIAL_BOLD_REGISTERED = False
ARIAL_ITALIC_REGISTERED = False
ARIAL_BOLDITALIC_REGISTERED = False
try:
    # Windows Arial paths
    arial_paths = [
        ("Arial", r"C:\Windows\Fonts\arial.ttf"),
        ("Arial-Bold", r"C:\Windows\Fonts\arialbd.ttf"),
        ("Arial-Italic", r"C:\Windows\Fonts\ariali.ttf"),
        ("Arial-BoldItalic", r"C:\Windows\Fonts\arialbi.ttf"),
    ]
    for name, path in arial_paths:
        if Path(path).exists():
            pdfmetrics.registerFont(TTFont(name, path))
            if name == "Arial":
                ARIAL_REGISTERED = True
            elif name == "Arial-Bold":
                ARIAL_BOLD_REGISTERED = True
            elif name == "Arial-Italic":
                ARIAL_ITALIC_REGISTERED = True
            elif name == "Arial-BoldItalic":
                ARIAL_BOLDITALIC_REGISTERED = True
    if ARIAL_REGISTERED and ARIAL_BOLD_REGISTERED:
        from reportlab.pdfbase.pdfmetrics import registerFontFamily
        registerFontFamily(
            "Arial",
            normal="Arial",
            bold="Arial-Bold" if ARIAL_BOLD_REGISTERED else "Arial",
            italic="Arial-Italic" if ARIAL_ITALIC_REGISTERED else "Arial",
            boldItalic="Arial-BoldItalic" if ARIAL_BOLDITALIC_REGISTERED else "Arial",
        )
except Exception:
    pass

BASE_FONT = "Arial" if ARIAL_REGISTERED else "Helvetica"
BASE_BOLD = "Arial-Bold" if ARIAL_BOLD_REGISTERED else "Helvetica-Bold"
BASE_ITALIC = "Arial-Italic" if ARIAL_ITALIC_REGISTERED else "Helvetica-Oblique"
MONO_FONT = "Courier"


def make_styles():
    styles = {}
    styles["body"] = ParagraphStyle(
        "body", fontName=BASE_FONT, fontSize=11,
        leading=15, alignment=TA_JUSTIFY, textColor=INK,
        spaceBefore=4, spaceAfter=4,
    )
    styles["h1"] = ParagraphStyle(
        "h1", fontName=BASE_BOLD, fontSize=18, leading=22,
        textColor=NAVY, spaceBefore=22, spaceAfter=10,
        keepWithNext=1,
    )
    styles["h2"] = ParagraphStyle(
        "h2", fontName=BASE_BOLD, fontSize=14, leading=18,
        textColor=MIDBLUE, spaceBefore=14, spaceAfter=6,
        keepWithNext=1,
    )
    styles["h3"] = ParagraphStyle(
        "h3", fontName=BASE_BOLD, fontSize=12, leading=15,
        textColor=INK, spaceBefore=10, spaceAfter=4,
        keepWithNext=1,
    )
    styles["bullet"] = ParagraphStyle(
        "bullet", fontName=BASE_FONT, fontSize=11, leading=15,
        leftIndent=18, bulletIndent=4, textColor=INK,
        spaceBefore=2, spaceAfter=2,
    )
    styles["title"] = ParagraphStyle(
        "title", fontName=BASE_BOLD, fontSize=22,
        leading=28, textColor=NAVY, alignment=TA_CENTER,
        spaceBefore=20, spaceAfter=8,
    )
    styles["subtitle"] = ParagraphStyle(
        "subtitle", fontName=BASE_FONT, fontSize=15,
        leading=20, textColor=MIDBLUE, alignment=TA_CENTER,
        spaceAfter=24,
    )
    styles["centered_bold"] = ParagraphStyle(
        "centered_bold", fontName=BASE_BOLD, fontSize=12,
        leading=16, textColor=MUTED, alignment=TA_CENTER,
        spaceAfter=4,
    )
    styles["centered_italic"] = ParagraphStyle(
        "centered_italic", fontName=BASE_ITALIC, fontSize=10,
        leading=14, textColor=MUTED, alignment=TA_CENTER,
        spaceBefore=12, spaceAfter=4,
    )
    styles["blockquote"] = ParagraphStyle(
        "blockquote", fontName=BASE_FONT, fontSize=10.5,
        leading=15, textColor=INK, leftIndent=20,
        spaceBefore=4, spaceAfter=4,
        borderColor=MIDBLUE, borderWidth=0, borderPadding=0,
    )
    styles["code"] = ParagraphStyle(
        "code", fontName=MONO_FONT, fontSize=9,
        leading=12, textColor=INK, leftIndent=10,
        backColor=LIGHT_GREY,
        spaceBefore=6, spaceAfter=6,
    )
    return styles


# --- Inline markdown rendering ---------------------------------------------

INLINE_TOKEN = re.compile(
    r"(\*\*[^*]+?\*\*|"
    r"\*[^*\s][^*]*?\*|"
    r"`[^`]+?`)"
)


def render_inlines(text: str) -> str:
    """Convert inline markdown to ReportLab inline tags."""
    # Escape XML/HTML characters first
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    def replace(match):
        token = match.group(0)
        if token.startswith("**"):
            inner = token[2:-2]
            return f'<b>{inner}</b>'
        if token.startswith("*"):
            inner = token[1:-1]
            return f'<i>{inner}</i>'
        if token.startswith("`"):
            inner = token[1:-1]
            return f'<font face="{MONO_FONT}" size="10" color="#1E293B">{inner}</font>'
        return token

    # We need to re-find tokens because we escaped & < > already
    # Re-derive token pattern in escaped space
    inline_pattern = re.compile(
        r"(\*\*[^*]+?\*\*|"
        r"\*[^*\s][^*]*?\*|"
        r"`[^`]+?`)"
    )
    return inline_pattern.sub(replace, text)


# --- Block detection -------------------------------------------------------

def is_table_row(line: str) -> bool:
    return line.startswith("|") and line.rstrip().endswith("|")


def parse_table(lines, idx):
    rows = []
    while idx < len(lines) and is_table_row(lines[idx]):
        row = [c.strip() for c in lines[idx].strip().strip("|").split("|")]
        rows.append(row)
        idx += 1
    if len(rows) >= 2 and all(re.fullmatch(r":?-+:?", c.replace(" ", "")) for c in rows[1]):
        rows = [rows[0]] + rows[2:]
    return rows, idx


def parse_code_block(lines, idx):
    idx += 1
    code_lines = []
    while idx < len(lines) and not lines[idx].startswith("```"):
        code_lines.append(lines[idx])
        idx += 1
    idx += 1
    return code_lines, idx


# --- Flowable builders ------------------------------------------------------

def build_table(rows, styles):
    cell_style = ParagraphStyle(
        "cell", fontName=BASE_FONT, fontSize=9.5, leading=12,
        textColor=INK, alignment=TA_LEFT,
    )
    cell_style_bold = ParagraphStyle(
        "cell_bold", fontName=BASE_BOLD, fontSize=9.5, leading=12,
        textColor=colors.white, alignment=TA_LEFT,
    )
    n_cols = max(len(r) for r in rows)
    data = []
    for r_idx, row in enumerate(rows):
        cells = []
        for c_idx in range(n_cols):
            raw = row[c_idx] if c_idx < len(row) else ""
            if r_idx == 0:
                cell_text = raw.strip("*")
                cells.append(Paragraph(render_inlines(cell_text), cell_style_bold))
            else:
                cells.append(Paragraph(render_inlines(raw), cell_style))
        data.append(cells)

    # Equal column widths across the content width
    content_w = A4[0] - 5 * cm  # ~16 cm
    col_w = content_w / n_cols
    table = Table(data, colWidths=[col_w] * n_cols, hAlign="LEFT")
    cmd = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), BASE_BOLD),
        ("FONTSIZE", (0, 0), (-1, 0), 9.5),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, GREY_BORDER),
        ("BOX", (0, 0), (-1, -1), 0.5, GREY_BORDER),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    # alternating row backgrounds
    for r in range(2, len(rows), 2):
        cmd.append(("BACKGROUND", (0, r), (-1, r), LIGHT_BLUE))
    table.setStyle(TableStyle(cmd))
    return table


def build_horizontal_rule():
    return HRule()


class HRule(Flowable):
    """A simple horizontal-rule flowable."""

    def __init__(self, width=None, thickness=0.75, color=MIDBLUE):
        Flowable.__init__(self)
        self.width = width
        self.thickness = thickness
        self.color = color

    def wrap(self, availWidth, availHeight):
        self.width = availWidth
        return availWidth, self.thickness + 8

    def draw(self):
        self.canv.setStrokeColor(self.color)
        self.canv.setLineWidth(self.thickness)
        y = 4
        self.canv.line(0, y, self.width, y)


# --- Main render loop -------------------------------------------------------

def render_to_flowables(md_text, styles):
    flow = []
    lines = md_text.split("\n")

    # Title block: lines up to "## Abstract"
    abstract_idx = None
    for i, line in enumerate(lines):
        if line.strip().lower() == "## abstract":
            abstract_idx = i
            break
    title_done = False

    if abstract_idx is not None:
        title_text = None
        subtitle_text = None
        title_meta_lines = []
        for line in lines[:abstract_idx]:
            s = line.strip()
            if s.startswith("# ") and title_text is None:
                title_text = s[2:].strip()
            elif s.startswith("## ") and subtitle_text is None:
                subtitle_text = s[3:].strip()
            elif s.startswith("**") and s.endswith("**"):
                title_meta_lines.append(s.strip("*"))

        if title_text:
            flow.append(Spacer(1, 1.5 * cm))
            flow.append(Paragraph(title_text, styles["title"]))
        if subtitle_text:
            flow.append(Paragraph(subtitle_text, styles["subtitle"]))
        for meta in title_meta_lines:
            flow.append(Paragraph(meta, styles["centered_bold"]))

        # Render metadata table from title block if any
        idx = 0
        while idx < abstract_idx:
            line = lines[idx]
            if is_table_row(line):
                rows, idx = parse_table(lines, idx)
                flow.append(Spacer(1, 0.4 * cm))
                flow.append(build_table(rows, styles))
                flow.append(Spacer(1, 0.4 * cm))
            else:
                idx += 1

        flow.append(PageBreak())
        start_idx = abstract_idx
        title_done = True
    else:
        start_idx = 0

    idx = start_idx
    while idx < len(lines):
        line = lines[idx]
        rstripped = line.rstrip()

        if not rstripped:
            idx += 1
            continue

        if rstripped == "---":
            flow.append(build_horizontal_rule())
            idx += 1
            continue

        if rstripped.startswith("### "):
            flow.append(Paragraph(render_inlines(rstripped[4:]), styles["h3"]))
            idx += 1
            continue
        if rstripped.startswith("## "):
            flow.append(Paragraph(render_inlines(rstripped[3:]), styles["h2"]))
            idx += 1
            continue
        if rstripped.startswith("# "):
            flow.append(Paragraph(render_inlines(rstripped[2:]), styles["h1"]))
            idx += 1
            continue

        if rstripped.startswith("```"):
            code_lines, idx = parse_code_block(lines, idx)
            # Use Preformatted: preserves whitespace + line breaks faithfully.
            # Wrap in a grey-backed table for the visual code-block effect.
            code_style = ParagraphStyle(
                "code_pre", fontName=MONO_FONT, fontSize=8.5, leading=11,
                textColor=INK, leftIndent=0, firstLineIndent=0,
            )
            code_pre = Preformatted("\n".join(code_lines), code_style)
            content_w = A4[0] - 5 * cm
            code_tbl = Table([[code_pre]], colWidths=[content_w], hAlign="LEFT")
            code_tbl.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), LIGHT_GREY),
                ("BOX", (0, 0), (-1, -1), 0.25, GREY_BORDER),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]))
            flow.append(Spacer(1, 6))
            flow.append(code_tbl)
            flow.append(Spacer(1, 6))
            continue

        if is_table_row(line):
            rows, idx = parse_table(lines, idx)
            flow.append(Spacer(1, 0.2 * cm))
            flow.append(build_table(rows, styles))
            flow.append(Spacer(1, 0.3 * cm))
            continue

        if re.match(r"^[-*] +", line):
            text = re.sub(r"^[-*] +", "", line.rstrip())
            flow.append(Paragraph(render_inlines(text), styles["bullet"],
                                  bulletText="•"))
            idx += 1
            continue

        m = re.match(r"^(\d+)\. +(.*)$", line)
        if m:
            text = m.group(2).rstrip()
            flow.append(Paragraph(render_inlines(text), styles["bullet"],
                                  bulletText=f"{m.group(1)}."))
            idx += 1
            continue

        if rstripped.startswith("> "):
            text = rstripped[2:]
            flow.append(Paragraph(render_inlines(text), styles["blockquote"]))
            idx += 1
            continue

        # Italic-only line e.g. closing line
        if (rstripped.startswith("*") and rstripped.endswith("*")
                and not rstripped.startswith("**")):
            flow.append(Paragraph(render_inlines(rstripped),
                                  styles["centered_italic"]))
            idx += 1
            continue

        # Body paragraph: collect contiguous non-blank, non-special lines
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
        text = " ".join(para_lines).strip()
        if text:
            flow.append(Paragraph(render_inlines(text), styles["body"]))

    return flow


# --- Page decoration -------------------------------------------------------

class PageDecorator:
    def __init__(self):
        self.total_pages = None

    def first_page(self, canv, doc):
        self._draw_footer(canv, doc)

    def later_page(self, canv, doc):
        self._draw_footer(canv, doc)

    def _draw_footer(self, canv, doc):
        canv.saveState()
        canv.setFont(BASE_FONT, 9)
        canv.setFillColor(MUTED)
        page_text = f"Page {doc.page}"
        canv.drawCentredString(A4[0] / 2, 1.5 * cm, page_text)
        canv.restoreState()


# Characters Windows Arial does NOT have glyphs for — substitute to plain text
# equivalents during PDF rendering. Markdown source is left untouched, so the
# docx and on-screen Markdown views keep the prettier math symbols.
PDF_GLYPH_SUBSTITUTIONS = {
    # Letterlike Symbols (U+21xx) — math double-struck not in Arial
    "ℝ": "R",        # double-struck R (real numbers)
    "ℂ": "C",        # complex numbers
    "ℚ": "Q",        # rationals
    "ℤ": "Z",        # integers
    "ℕ": "N",        # naturals
    # Superscripts (U+207x) — only ² and ³ are in Latin-1; the rest fail
    "⁰": "^0", "¹": "^1", "²": "^2", "³": "^3", "⁴": "^4",
    "⁵": "^5", "⁶": "^6", "⁷": "^7", "⁸": "^8", "⁹": "^9",
    "⁺": "^+", "⁻": "^-",
    # Subscripts — same story
    "₀": "_0", "₁": "_1", "₂": "_2", "₃": "_3", "₄": "_4",
    "₅": "_5", "₆": "_6", "₇": "_7", "₈": "_8", "₉": "_9",
    # Math operators — some may fall back to wrong glyphs in basic Arial
    "∈": " in ",     # element of (rendered as Ogonek otherwise)
    "∉": " not in ", # not element of
    "∀": "for all ",
    "∃": "exists ",
    "∅": "{}",
    "⊂": " subset of ", "⊆": " subset-eq of ",
    "∪": " U ", "∩": " ^ ",
    "∞": "infinity",
    "∂": "d",        # partial derivative
    "∇": "nabla",
    # Star / decorative emoji
    "⭐": "*",
    # Long dashes — keep as is (Arial has them), don't substitute
}


def apply_pdf_glyph_substitutions(text: str) -> str:
    for source, target in PDF_GLYPH_SUBSTITUTIONS.items():
        text = text.replace(source, target)
    return text


def build_pdf(md_path, pdf_path):
    md_text = md_path.read_text(encoding="utf-8")
    md_text = apply_pdf_glyph_substitutions(md_text)
    styles = make_styles()
    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=A4,
        leftMargin=2.5 * cm,
        rightMargin=2.5 * cm,
        topMargin=2.5 * cm,
        bottomMargin=2.5 * cm,
        title=md_path.stem,
    )
    flow = render_to_flowables(md_text, styles)
    decorator = PageDecorator()
    doc.build(flow, onFirstPage=decorator.first_page,
              onLaterPages=decorator.later_page)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="Path to markdown file")
    parser.add_argument("output", help="Path to write the PDF")
    args = parser.parse_args()

    md_path = Path(args.input)
    pdf_path = Path(args.output)
    if not md_path.is_absolute():
        md_path = Path.cwd() / md_path
    if not pdf_path.is_absolute():
        pdf_path = Path.cwd() / pdf_path
    pdf_path.parent.mkdir(parents=True, exist_ok=True)

    build_pdf(md_path, pdf_path)
    size_kb = pdf_path.stat().st_size / 1024
    print(f"Wrote {pdf_path} ({size_kb:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
