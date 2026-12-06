"""Final integrity check on the two PDFs before delivery.

Checks:
  1. Every Markdown # H1 and ## H2 from the source appears in the PDF text.
  2. AnimateZero is correctly cited (Sem-1 lit review + Sem-2 related work).
  3. Headline statistics are present in Sem-2.
  4. No suspiciously short pages (would indicate broken page breaks).
  5. References section is intact at the end.

Usage:
    python scripts/final_pdf_check.py
"""

from __future__ import annotations

import re
from pathlib import Path

import pdfplumber

ROOT = Path(__file__).resolve().parents[1]


def md_headings(md_path: Path) -> list[tuple[int, str]]:
    headings = []
    in_code = False
    for line in md_path.read_text(encoding="utf-8").splitlines():
        if line.startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        m = re.match(r"^(#{1,3})\s+(.*)$", line)
        if m:
            headings.append((len(m.group(1)), m.group(2).strip()))
    return headings


def read_pdf(pdf_path: Path) -> tuple[str, list[str]]:
    pages = []
    with pdfplumber.open(str(pdf_path)) as pdf:
        for page in pdf.pages:
            txt = page.extract_text() or ""
            pages.append(txt)
    return "\n".join(pages), pages


def normalize(s: str) -> str:
    return re.sub(r"\s+", " ", s).lower().strip()


def check_headings_in_pdf(md_path: Path, pdf_text: str) -> dict:
    headings = md_headings(md_path)
    pdf_norm = normalize(pdf_text)
    missing = []
    n_total = 0
    n_found = 0
    for level, heading in headings:
        if level > 2:
            continue
        n_total += 1
        norm = normalize(heading)
        # strip leading "1.", "1.2", etc. for the search
        norm_no_num = re.sub(r"^\d+(\.\d+)?\.?\s*", "", norm)
        if norm in pdf_norm or norm_no_num in pdf_norm:
            n_found += 1
        else:
            missing.append((level, heading))
    return {"total": n_total, "found": n_found, "missing": missing}


def check_terms(pdf_text: str, terms: list[str]) -> list[tuple[str, bool]]:
    pdf_norm = normalize(pdf_text)
    results = []
    for t in terms:
        results.append((t, normalize(t) in pdf_norm))
    return results


def check_no_tiny_pages(pages: list[str]) -> list[int]:
    """Return page indices that have suspiciously little text (<200 chars).
    These could indicate broken layout — accept page 1 (title) and the last
    page (closing) as legitimately short."""
    suspicious = []
    for i, txt in enumerate(pages):
        if i == 0 or i == len(pages) - 1:
            continue
        if len(txt) < 200:
            suspicious.append((i + 1, len(txt)))
    return suspicious


def banner(text):
    print()
    print("=" * 70)
    print("  " + text)
    print("=" * 70)


def report(report_name: str, md_path: Path, pdf_path: Path,
           must_have: list[str]) -> bool:
    banner(report_name)
    print(f"MD : {md_path.name}")
    print(f"PDF: {pdf_path.name}  ({pdf_path.stat().st_size/1024:.0f} KB)")
    pdf_text, pages = read_pdf(pdf_path)
    print(f"     {len(pages)} pages, {len(pdf_text):,} characters of extracted text")
    print()

    issues = []

    # 1. Headings
    h = check_headings_in_pdf(md_path, pdf_text)
    print(f"--- Headings in PDF ({h['found']}/{h['total']}) ---")
    if h["missing"]:
        for level, heading in h["missing"]:
            print(f"  MISSING  H{level}  {heading!r}")
        issues.append(f"{len(h['missing'])} headings missing")
    else:
        print("  All Markdown H1/H2 headings appear in PDF text.")
    print()

    # 2. Must-have terms
    print("--- Must-have terms ---")
    terms = check_terms(pdf_text, must_have)
    for term, ok in terms:
        marker = "OK" if ok else "MISS"
        print(f"  [{marker}]  {term}")
        if not ok:
            issues.append(f"missing term: {term}")
    print()

    # 3. Page-length sanity
    tiny = check_no_tiny_pages(pages)
    print("--- Page-length sanity ---")
    if tiny:
        for pg, n in tiny:
            print(f"  WARNING  page {pg} has only {n} chars (broken layout?)")
        issues.append(f"{len(tiny)} suspiciously short pages")
    else:
        print("  No suspiciously short pages.")
    print()

    # 4. References at the end
    print("--- References section ---")
    last_2_pages = " ".join(pages[-2:])
    if "references" in normalize(last_2_pages):
        print("  References section found in the last two pages.")
    else:
        print("  WARNING: 'References' heading NOT found in last two pages.")
        issues.append("references section may be missing or mislocated")

    # Final verdict
    print()
    if not issues:
        print("RESULT:  CLEAN. PDF ready to upload.")
        return True
    print(f"RESULT:  {len(issues)} issue(s) flagged:")
    for issue in issues:
        print(f"  - {issue}")
    return False


def main() -> int:
    sem1_ok = report(
        "SEMESTER 1",
        ROOT / "reports" / "semester1_report.md",
        ROOT / "reports" / "research-report-sem1-Saif-Klai.pdf",
        must_have=[
            "AnimateDiff",
            "AnimateZero",
            "IP-Adapter",
            "Structural Deformation",
            "Identity Drift",
            "Extra Limb",
            "metric-human disagreement",
            "ArcFace",
            "Holm-Bonferroni",
            "Yu et al.",  # AnimateZero citation
        ],
    )
    sem2_ok = report(
        "SEMESTER 2",
        ROOT / "reports" / "semester2_report.md",
        ROOT / "reports" / "research-report-sem2-Saif-Klai.pdf",
        must_have=[
            "AnimateDiff",
            "AnimateZero",
            "IP-Adapter",
            "carry-over",
            "Holm-Bonferroni",
            "ArcFace identity",
            "Spearman",
            "RAFT",
            "0.7",                # operating lambda
            "lambda sweep",       # extension name
            "failure-targeted",   # extension E4
            "predicted-bad",      # E4 terminology
            "−28",                # LPIPS-anchor improvement
            "+17",                # ArcFace improvement (will only fail if symbols mangled)
            "Yu et al.",          # AnimateZero citation
        ],
    )

    print()
    print("=" * 70)
    print("  OVERALL")
    print("=" * 70)
    if sem1_ok and sem2_ok:
        print("Both PDFs pass integrity checks. Ready to upload.")
        return 0
    print("One or both PDFs have flagged issues — review the output above.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
