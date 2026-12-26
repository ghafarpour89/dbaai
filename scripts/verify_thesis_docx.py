"""Automated pre-submission audit for the 6-Chapter DSR Thesis Word document.

Checks:
  - 17/17 tables populated, 0 empty cells
  - 0 leftover template placeholders or guidance prompts
  - 0 forbidden terms
  - 5/5 PNG figures embedded in word/media/
  - All traceability IDs (Q01-Q04, R01-R08, D01-D07, F01-F07, T01-T06, DP01-DP05)
  - Exact numeric consistency with docs/03_evaluation/eval_results_summary.json

Usage:
    .\.venv\Scripts\python.exe scripts/verify_thesis_docx.py
"""
from __future__ import annotations

import json
import re
import sys
import zipfile
from pathlib import Path
from docx import Document

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
DOCX_PATH = ROOT / "docs" / "04_thesis_defense" / "Thesis_Alireza_Ghaffarpour_DSR_v1.docx"
SUMMARY_PATH = ROOT / "docs" / "03_evaluation" / "eval_results_summary.json"


def main() -> None:
    doc = Document(str(DOCX_PATH))
    full_text_parts = [p.text for p in doc.paragraphs]
    empty_cells = 0
    for ti, tbl in enumerate(doc.tables):
        for ri, row in enumerate(tbl.rows):
            for ci, cell in enumerate(row.cells):
                txt = cell.text.strip()
                full_text_parts.append(txt)
                if not txt:
                    empty_cells += 1
                    print(f"EMPTY CELL: T{ti:02d} R{ri} C{ci}")

    full_text = "\n".join(full_text_parts)
    word_count = len(full_text.split())

    errors = []
    if len(doc.tables) != 17:
        errors.append(f"Expected 17 tables, found {len(doc.tables)}")
    if empty_cells > 0:
        errors.append(f"Found {empty_cells} empty table cells")

    placeholders = [
        "[تکمیل کنید]",
        "[متن خود را اینجا وارد کنید",
        "[ادامه متن",
        "[شماره صفحه",
        "راهنمای تکمیل:",
        "برای ثبت موارد بیشتر",
    ]
    for ph in placeholders:
        if ph in full_text:
            errors.append(f"Leftover placeholder found: {ph}")

    forbidden = ["0507", "Vibe Coding", "۱۲۰ همت", "۲۶۰ همت"]
    for fb in forbidden:
        if fb in full_text:
            errors.append(f"Forbidden term found: {fb}")
    if re.search(r"\b193\.151\.\d{1,3}\.\d{1,3}\b", full_text):
        errors.append("Corporate IP pattern found in thesis document")

    # Check embedded figures in word/media/
    with zipfile.ZipFile(DOCX_PATH, "r") as zf:
        media = [n for n in zf.namelist() if n.startswith("word/media/")]
    if len(media) < 5:
        errors.append(f"Expected >=5 embedded figures in word/media/, found {len(media)}: {media}")

    # Check traceability IDs
    required_ids = (
        [f"Q0{i}" for i in range(1, 5)]
        + [f"R0{i}" for i in range(1, 9)]
        + [f"D0{i}" for i in range(1, 8)]
        + [f"F0{i}" for i in range(1, 8)]
        + [f"T0{i}" for i in range(1, 7)]
        + [f"DP0{i}" for i in range(1, 6)]
    )
    missing_ids = [rid for rid in required_ids if rid not in full_text]
    if missing_ids:
        errors.append(f"Missing traceability IDs: {missing_ids}")

    # Verify exact numeric consistency with eval_results_summary.json
    ev = json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))
    mvp = ev["runs"]["MVP_v1_0_frozen"]
    b1 = ev["runs"]["B1_bm25_only"]
    ab_py = ev["runs"]["Ablation_no_python_engine"]
    ab_g = ev["runs"]["Ablation_no_guardrail"]

    required_nums = [
        str(mvp["mrr"]),
        str(mvp["citation_faithfulness_pct"]),
        str(mvp["latency_p95_ms"]),
        str(b1["critical_error_rate_pct"]),
        str(ab_py["critical_error_rate_pct"]),
        str(ab_g["critical_error_rate_pct"]),
    ]
    missing_nums = [n for n in required_nums if n not in full_text]
    if missing_nums:
        errors.append(f"Missing verified evaluation numbers: {missing_nums}")

    report = {
        "paragraphs": len(doc.paragraphs),
        "tables": len(doc.tables),
        "empty_cells": empty_cells,
        "word_count": word_count,
        "embedded_media_count": len(media),
        "errors": errors,
        "status": "PASS" if not errors else "FAIL",
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
