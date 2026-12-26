"""Automated audit & verification script for Proposal_Alireza_Ghaffarpour_DSR_v2.docx."""
from pathlib import Path
import sys
import zipfile
from docx import Document

sys.stdout.reconfigure(encoding="utf-8")

BASE = Path(__file__).resolve().parent.parent
DEFAULT_DOCX = BASE / "docs" / "01_proposal" / "Proposal_Alireza_Ghaffarpour_DSR_v2.docx"


def main():
    docx_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_DOCX
    assert docx_path.exists(), f"Missing output file: {docx_path}"
    doc = Document(str(docx_path))

    all_para_text = "\n".join(p.text for p in doc.paragraphs)
    all_table_text = "\n".join(
        cell.text
        for tbl in doc.tables
        for row in tbl.rows
        for cell in row.cells
    )
    all_header_text = "\n".join(
        p.text
        for sec in doc.sections
        for hdr in (sec.header, sec.first_page_header)
        for p in hdr.paragraphs
    )
    full_text = all_para_text + "\n" + all_table_text

    errors = []

    # 1. Forbidden strings check (body + tables)
    forbidden = [
        "0507",
        "Vibe Coding",
        "۱۲۰ همت",
        "۲۶۰ همت",
        "راهنمای تکمیل",
        "برای ثبت موارد بیشتر",
        "[متن خود را اینجا وارد کنید",
        "قالب خام قابل ویرایش",
        "راهنمای استفاده از قالب",
        "≥ ۴/۵",
        "≤ ۵/۴",
        "۵/۴",
    ]
    for f in forbidden:
        if f in full_text:
            errors.append(f"FORBIDDEN STRING FOUND: {f!r}")

    # 2. Running header must NOT retain raw template text
    if "قالب پروپوزال" in all_header_text:
        errors.append("RAW TEMPLATE HEADER STILL PRESENT: 'قالب پروپوزال'")

    # 3. Check [تکمیل کنید] ONLY appears in Section 11.2 supervisor block (at most 2 paragraphs)
    takmil_paras = [p.text for p in doc.paragraphs if "تکمیل کنید" in p.text]
    takmil_tables = [
        cell.text for tbl in doc.tables for row in tbl.rows for cell in row.cells if "تکمیل کنید" in cell.text
    ]
    if takmil_tables:
        errors.append(f"Unfilled [تکمیل کنید] in tables: {len(takmil_tables)}")
    if len(takmil_paras) > 2:
        errors.append(f"Unexpected [تکمیل کنید] in paragraphs: {takmil_paras}")

    # 4. Check 13 official tables all populated with zero empty cells
    if len(doc.tables) != 13:
        errors.append(f"Expected 13 tables, got {len(doc.tables)}")
    empty_cells = 0
    for ti, tbl in enumerate(doc.tables):
        if len(tbl.rows) < 2:
            errors.append(f"Table T{ti:02d} has fewer than 2 rows")
        for ri, row in enumerate(tbl.rows):
            for ci, cell in enumerate(row.cells):
                if not cell.text.strip():
                    empty_cells += 1
                    errors.append(f"Empty cell at T{ti:02d}[{ri},{ci}]")

    # 5. Check all Traceability IDs in body AND in T12
    t12_text = "\n".join(cell.text for row in doc.tables[12].rows for cell in row.cells)
    required_ids = [
        "Q01", "Q02", "Q03", "Q04",
        "R01", "R02", "R03", "R04", "R05", "R06", "R07", "R08",
        "D01", "D02", "D03", "D04", "D05", "D06", "D07",
        "F01", "F02", "F03", "F04", "F05", "F06", "F07",
        "T01", "T02", "T03", "T04", "T05", "T06",
    ]
    for rid in required_ids:
        if rid not in full_text:
            errors.append(f"Missing ID in document: {rid}")
        if rid not in t12_text and not (rid in ("Q02", "Q03") and "Q01–Q04" in t12_text):
            errors.append(f"Missing ID in T12 Traceability Matrix: {rid}")

    # 6. Check embedded media images
    with zipfile.ZipFile(docx_path) as z:
        media = [n for n in z.namelist() if n.startswith("word/media/")]
    if len(media) < 2:
        errors.append(f"Expected 2 embedded figures in word/media/, found {media}")

    word_count = len(full_text.split())
    print("=== PROPOSAL DOCX VERIFICATION REPORT ===")
    print(f"File: {docx_path}")
    print(f"File Size: {docx_path.stat().st_size:,} bytes")
    print(f"Paragraphs: {len(doc.paragraphs)} | Tables: {len(doc.tables)} | Empty cells: {empty_cells}")
    print(f"Embedded media: {media}")
    print(f"Word count: {word_count:,} words")
    print(f"Remaining [تکمیل کنید] (Section 11.2 supervisor block only): {len(takmil_paras)}")
    for tp in takmil_paras:
        print("  ->", tp)

    if errors:
        print("FAILURES:")
        for e in errors:
            print("  [X]", e)
        sys.exit(1)
    else:
        print("STATUS: ALL AUTOMATED CHECKS PASSED (0 ERRORS)")


if __name__ == "__main__":
    main()
