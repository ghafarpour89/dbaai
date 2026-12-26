"""Unit tests for Persian normalizer and structure/table-aware chunker (T01, D05, R05)."""
from __future__ import annotations

import json
from pathlib import Path

from src.data_pipeline.build_corpus import REQUIRED_CHUNK_FIELDS
from src.data_pipeline.chunker import chunk_document_structure_aware
from src.data_pipeline.normalizer import normalize_persian, tokenize_persian

ROOT = Path(__file__).resolve().parents[3]


def test_persian_normalizer_fixes_arabic_digits_and_zwnj() -> None:
    raw = "صندوق سرمايه‌گذاري گنجينه زرين شهر با ١٥٠ همت در آی بی شاپ فعال می شود و صندوق ها را پوشش می دهد."
    norm, stats = normalize_persian(raw, convert_digits_to_ascii=True)
    assert "ي" not in norm
    assert "ك" not in norm
    assert "150" in norm
    assert "آی‌بی‌شاپ" in norm
    assert "می‌شود" in norm
    assert "صندوق‌ها" in norm
    assert stats["arabic_chars_fixed"] > 0
    assert stats["digits_unified"] == 3
    assert stats["zwnj_fixed"] >= 3


def test_tokenizer_handles_financial_terms_and_stopwords() -> None:
    toks = tokenize_persian("آیا صندوق‌های ETF مانند تابش نیاز به NAV دارند؟")
    assert "etf" in toks
    assert "nav" in toks
    assert "تابش" in toks
    assert "صندوق" in toks
    assert "آیا" not in toks


def test_table_aware_chunker_never_splits_markdown_tables() -> None:
    sample_doc = {
        "doc_id": "TEST-01",
        "title": "سند آزمون جدول",
        "version": "1405-Q3",
        "effective_date": "1405/09/15",
        "source_type": "PUBLIC_REAL",
        "access_level": "public",
        "raw_text": (
            "## مقدمه\nاین یک متن نمونه برای بررسی قطعه‌بندی است.\n\n"
            "## جدول مقایسه\n"
            "| ستون ۱ | ستون ۲ |\n"
            "| :--- | :--- |\n"
            "| ردیف اول | مقدار الف |\n"
            "| ردیف دوم | مقدار ب |\n"
        ),
    }
    chunks = chunk_document_structure_aware(sample_doc)
    table_chunks = [c for c in chunks if c["chunk_type"] == "table"]
    assert len(table_chunks) == 1
    assert "ردیف اول" in table_chunks[0]["text"]
    assert "ردیف دوم" in table_chunks[0]["text"]


def test_processed_corpus_metadata_100_percent_complete() -> None:
    chunks = json.loads((ROOT / "data" / "processed" / "chunks.json").read_text(encoding="utf-8"))
    assert len(chunks) >= 30
    for c in chunks:
        assert REQUIRED_CHUNK_FIELDS.issubset(c.keys())
        for f in REQUIRED_CHUNK_FIELDS:
            assert str(c[f]).strip() != "", f"Empty metadata field {f} in {c['chunk_id']}"
        assert c["source_type"] in ("PUBLIC_REAL", "SYNTHETIC")
        assert c["access_level"] in ("public", "product_team", "executive_only")
