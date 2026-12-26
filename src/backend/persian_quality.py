"""Automated Persian language quality analyzer (T04, Dr. Mousavian's Persian quality check)."""
from __future__ import annotations

import re
from typing import List, Tuple

ARABIC_LEAK_RE = re.compile(r"[يكةأإؤ]")
MISSING_ZWNJ_RE = re.compile(r"\b(?:می|نمی)\s+[آ-ی]{2,}|[آ-ی]{2,}\s+(?:ها|های|ترین)\b")
ARABICISM_RE = re.compile(r"(?:قطعاً و یقیناً|بسیار زیاداً|علی‌ایحال|فلذا|لازم به ذکر است که بسیار)")
BAD_PUNCT_SPACE_RE = re.compile(r"\s+[،؛؟.!:]")


def evaluate_persian_quality(text: str) -> Tuple[float, List[str]]:
    """Score Persian prose quality on a 1.0–5.0 scale and return concrete diagnostic issues."""
    if not text or not text.strip():
        return 1.0, ["پاسخ خالی است."]

    score = 5.0
    issues: List[str] = []

    arabic_hits = ARABIC_LEAK_RE.findall(text)
    if arabic_hits:
        penalty = min(1.0, 0.25 * len(arabic_hits))
        score -= penalty
        issues.append(f"وجود {len(arabic_hits)} نویسه عربی غیراستاندارد (ي/ك/ة).")

    zwnj_hits = MISSING_ZWNJ_RE.findall(text)
    if zwnj_hits:
        penalty = min(1.0, 0.2 * len(zwnj_hits))
        score -= penalty
        issues.append(f"نبود نیم‌فاصله استاندارد در {len(zwnj_hits)} ترکیب فارسی.")

    arabicism_hits = ARABICISM_RE.findall(text)
    if arabicism_hits:
        score -= 0.5
        issues.append("کاربرد قید یا عبارت غیرطبیعی/عربی‌گرا در متن فارسی.")

    punct_hits = BAD_PUNCT_SPACE_RE.findall(text)
    if punct_hits:
        score -= min(0.5, 0.15 * len(punct_hits))
        issues.append(f"فاصله‌گذاری نادرست پیش از علائم نگارشی ({len(punct_hits)} مورد).")

    if len(text.strip()) < 20:
        score -= 0.5
        issues.append("طول پاسخ بیش از حد کوتاه است.")

    return round(max(1.0, min(5.0, score)), 2), issues
