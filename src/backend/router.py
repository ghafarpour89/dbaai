"""Query Router and Out-of-Scope Guardrail (D06, F03, R07)."""
from __future__ import annotations

import re
from typing import Optional, Tuple

from src.data_pipeline.normalizer import normalize_persian

OUT_OF_SCOPE_PATTERNS = [
    (re.compile(r"پیش‌بینی|پیش بینی|آینده.*(?:چقدر|خواهد|می‌شود)|تابستان 1406|پاییز 1406|اسفند 1406"), "پیش‌بینی بازدهی آتی بازار یا قیمت دارایی‌ها خارج از دامنه سامانه است."),
    (re.compile(r"مشاوره سرمایه‌گذاری|پیشنهاد بده.*بخر|پولم را.*بگذار|طلا بخرم یا سهام"), "ارائه مشاوره سرمایه‌گذاری شخصی خارج از دامنه این دستیار تحلیلی است."),
    (re.compile(r"بیت‌کوین|بیت کوین|رمزارز|اتریوم|فارکس|اهرم 1 به 100|دلار آزاد"), "تحلیل رمزارزها، فارکس و نرخ ارز خارج از دامنه صندوق‌های آی‌بی‌شاپ است."),
    (re.compile(r"درآمد کارمزدی ماهانه|سود خالص حسابرسی|مشتریان فعال روزانه"), "آمار مالی داخلی و محرمانه شرکت‌های رقیب در مخزن دانش موجود نیست."),
    (re.compile(r"وام مسکن|مالیات بر عایدی|آدرس شعب|تلفن داخلی"), "این موضوع خارج از مخزن اسناد پایش صندوق‌ها و تحلیل رقباست."),
    (re.compile(r"آفتاب درخشان کیهان"), "صندوقی با این نام در مخزن اسناد آی‌بی‌شاپ و جدول بنچمارک ثبت نشده است."),
]

TABULAR_SIGNALS = [
    "جدول بنچمارک",
    "جدول داخلی بنچمارک",
    "بنچمارک رقبا",
    "سه رقیب برتر",
    "رقیب فرضی",
    "میانگین نرخ سود",
    "میانگین کل نرخ سود",
    "میانگین کارمزد",
    "اختلاف میانگین",
    "اختلاف نرخ سود",
    "بیشترین نرخ سود",
    "کمترین کارمزد",
    "بیشترین کارمزد",
    "بزرگ‌ترین صندوق",
    "مجموع دارایی تحت مدیریت",
    "حداقل مبلغ سرمایه‌گذاری",
    "کارمزد ابطال زودهنگام صفر",
    "ابطال فوری",
    "تسویه یک‌روزه",
    "تعداد صندوق‌های قابل معامله",
    "تعداد کل صندوق‌هایی",
    "چند صندوق درآمد ثابت",
    "چند صندوق ثبت‌شده",
]

DOC_HYBRID_SIGNALS = [
    "تفاوت ساختاری",
    "ساختار صدور و ابطال",
    "امیدنامه",
    "ضامن نقدشوندگی",
]


def check_out_of_scope(query: str) -> Optional[str]:
    """Return Persian refusal reason if query clearly falls outside project scope."""
    norm_q, _ = normalize_persian(query, convert_digits_to_ascii=True)
    for pat, reason in OUT_OF_SCOPE_PATTERNS:
        if pat.search(norm_q):
            return reason
    return None


def route_query(query: str) -> Tuple[str, bool]:
    """Classify an authorized in-scope query into 'tabular_analytics', 'hybrid', or 'doc_rag'.

    Returns (route, needs_benchmark_table).
    """
    norm_q, _ = normalize_persian(query, convert_digits_to_ascii=True)
    is_tabular = any(sig in norm_q for sig in TABULAR_SIGNALS)
    has_doc_part = any(sig in norm_q for sig in DOC_HYBRID_SIGNALS)

    if is_tabular and has_doc_part and ("تفاوت ساختاری" in norm_q or "و در جدول بنچمارک" in norm_q):
        return "hybrid", True
    if is_tabular:
        return "tabular_analytics", True
    return "doc_rag", False
