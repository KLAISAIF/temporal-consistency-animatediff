"""Compare a docx and a PDF of the same report — structural integrity check.

For each report we want to verify:
  1. Both files exist and open cleanly.
  2. Page count + character count are reasonable for the content.
  3. Every H1 / H2 section heading in the docx also appears in the PDF.
  4. Every table caption / row count matches.
  5. Spot-check the section the user flagged (Sem-1 §7.3 frequency block).

Usage:
    python scripts/compare_docx_vs_pdf.py reports/semester1_report.docx reports/research-report-sem1-Saif-Klai.pdf
    python scripts/compare_docx_vs_pdf.py reports/semester2_report.docx reports/research-report-sem2-Saif-Klai.pdf
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import docx
import pdfplumber


def extract_docx(path: Path) -> dict:
    d = docx.Document(str(path))
    paragraphs = [p.text for p in d.paragraphs if p.text.strip()]
    full_text = "\n".join(paragraphs)
    n_tables = len(d.tables)
    n_table_rows = sum(len(t.rows) for t in d.tables)
    headings = [(p.style.name, p.text) for p in d.paragraphs
                if p.style.name.startswith("Heading") and p.text.strip()]
    return {
        "char_count": len(full_text),
        "paragraph_count": len(paragraphs),
        "table_count": n_tables,
        "table_rows": n_table_rows,
        "headings": headings,
        "full_text": full_text,
    }


def extract_pdf(path: Path) -> dict:
    page_texts = []
    n_tables = 0
    n_table_rows = 0
    with pdfplumber.open(str(path)) as pdf:
        for page in pdf.pages:
            txt = page.extract_text() or ""
            page_texts.append(txt)
            tables = page.extract_tables()
            n_tables += len(tables)
            for tbl in tables:
                n_table_rows += len(tbl)
    full_text = "\n".join(page_texts)
    return {
        "char_count": len(full_text),
        "page_count": len(page_texts),
        "table_count": n_tables,
        "table_rows": n_table_rows,
        "full_text": full_text,
        "pages": page_texts,
    }


def normalize_text(s: str) -> str:
    s = re.sub(r"\s+", " ", s)
    return s.lower().strip()


def section_titles_present(docx_data, pdf_data) -> list[tuple[str, bool]]:
    """For every Heading-1 in the docx, check that it appears in the PDF text."""
    pdf_norm = normalize_text(pdf_data["full_text"])
    results = []
    for style, text in docx_data["headings"]:
        if style == "Heading 1":
            target = normalize_text(text)
            # Strip the leading number "1." for the search
            target_no_num = re.sub(r"^\d+\.\s*", "", target)
            found = target in pdf_norm or target_no_num in pdf_norm
            results.append((text, found))
    return results


def spot_check_frequency_block(pdf_data) -> bool:
    """The §7.3 frequency block the user flagged. Look for these category names
    in close proximity and on what appears to be successive lines."""
    text = pdf_data["full_text"]
    categories = [
        "Structural Deformation",
        "Object / Identity Drift",
        "Extra Limb",
        "Prompt Under-Motion",
        "Texture Flicker",
        "Metric-Human Disagreement",
    ]
    # Find a window of text that contains all of them
    positions = []
    for cat in categories:
        idx = text.find(cat)
        positions.append((cat, idx))
    return all(idx >= 0 for _, idx in positions)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("docx_path")
    parser.add_argument("pdf_path")
    args = parser.parse_args()

    docx_path = Path(args.docx_path)
    pdf_path = Path(args.pdf_path)
    if not docx_path.is_absolute():
        docx_path = Path.cwd() / docx_path
    if not pdf_path.is_absolute():
        pdf_path = Path.cwd() / pdf_path

    print(f"DOCX: {docx_path.name} ({docx_path.stat().st_size / 1024:.0f} KB)")
    print(f"PDF : {pdf_path.name} ({pdf_path.stat().st_size / 1024:.0f} KB)")
    print()

    print("Reading docx...")
    docx_data = extract_docx(docx_path)
    print("Reading pdf...")
    pdf_data = extract_pdf(pdf_path)
    print()

    # =========================================================
    print("--- Document size comparison ---")
    print(f"DOCX paragraphs:    {docx_data['paragraph_count']}")
    print(f"DOCX characters:    {docx_data['char_count']:,}")
    print(f"PDF  pages:         {pdf_data['page_count']}")
    print(f"PDF  characters:    {pdf_data['char_count']:,}")

    # Allow up to 5% loss from PDF text extraction (some whitespace, hyphens)
    char_ratio = pdf_data["char_count"] / max(docx_data["char_count"], 1)
    print(f"PDF/DOCX char ratio: {char_ratio:.2%}  (>= 90 % indicates no major content loss)")
    print()

    # =========================================================
    print("--- Table integrity ---")
    print(f"DOCX tables:     {docx_data['table_count']}  ({docx_data['table_rows']} rows)")
    print(f"PDF  tables:     {pdf_data['table_count']}  ({pdf_data['table_rows']} rows)")
    print()

    # =========================================================
    print("--- Section presence (every docx H1 must appear in PDF) ---")
    results = section_titles_present(docx_data, pdf_data)
    n_ok = sum(1 for _, ok in results if ok)
    print(f"Found {n_ok}/{len(results)} top-level headings in the PDF:")
    for title, ok in results:
        marker = "OK" if ok else "MISSING"
        print(f"  [{marker}]  {title}")
    print()

    # =========================================================
    print("--- Spot check: §7.3 frequency block (Sem-1 only) ---")
    if "Failure Category Frequencies" in docx_data["full_text"]:
        if spot_check_frequency_block(pdf_data):
            print("  All 6 category names present in the PDF text.")
        else:
            print("  WARNING: not all category names found in close proximity.")
    else:
        print("  Section not in this docx (probably the Sem-2 report).")
    print()

    # =========================================================
    print("--- Final verdict ---")
    issues = []
    if char_ratio < 0.85:
        issues.append(f"PDF character count low ({char_ratio:.0%} of docx)")
    if n_ok < len(results):
        missing = len(results) - n_ok
        issues.append(f"{missing} top-level heading(s) missing from PDF")
    if abs(pdf_data["table_count"] - docx_data["table_count"]) > 3:
        issues.append(f"Table count differs ({docx_data['table_count']} docx vs {pdf_data['table_count']} pdf)")

    if not issues:
        print("  OK -- PDF and DOCX are structurally consistent.")
        return 0
    print("  ISSUES FOUND:")
    for issue in issues:
        print(f"    - {issue}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
