"""Persian text normalizer and tokenizer (D05, R05)."""
from __future__ import annotations

import re
from typing import Dict, List, Tuple

ARABIC_CHAR_MAP = str.maketrans({
    "ي": "ی",
    "ى": "ی",
    "ئ": "ئ",
    "ك": "ک",
    "ة": "ه",
    "ۀ": "ه",
    "ؤ": "و",
    "أ": "ا",
    "إ": "ا",
    "ٱ": "ا",
    "ـ": "",
})

DIACRITICS_RE = re.compile(r"[\u064B-\u065F\u0670\u06D6-\u06ED]")

PERSIAN_ARABIC_DIGITS_TO_ASCII = str.maketrans(
    "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩",
    "01234567890123456789",
)

ASCII_ARABIC_DIGITS_TO_PERSIAN = str.maketrans(
    "0123456789٠١٢٣٤٥٦٧٨٩",
    "۰۱۲۳۴۵۶۷۸۹۰۱۲۳۴۵۶۷۸۹",
)

ZWNJ_RULES: List[Tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b(ن?می)\s+([آ-ی]{2,})"), "\\1\u200c\\2"),
    (re.compile(r"([آ-ی]{2,})\s+(ها(?:ی|یی|یش|یم|یتان|یشان)?)\b"), "\\1\u200c\\2"),
    (re.compile(r"([آ-ی]{2,})\s+(ترین)\b"), "\\1\u200c\\2"),
    (re.compile(r"آی\s*بی\s*شاپ"), "آی‌بی‌شاپ"),
    (re.compile(r"آی\s*بی\s*تریدر"), "آی‌بی‌تریدر"),
    (re.compile(r"ای\s*بی\s*شاپ"), "آی‌بی‌شاپ"),
    (re.compile(r"\u200c{2,}"), "\u200c"),
]

PERSIAN_STOPWORDS = {
    "از", "در", "به", "با", "که", "این", "آن", "است", "هست", "را", "و", "یا",
    "برای", "تا", "بر", "شد", "شود", "شده", "دارد", "دارند", "آیا", "چه", "چند",
    "کدام", "چگونه", "چطور", "چیست", "یک", "هم", "نیز", "اما", "ولی", "اگر",
    "شود", "می", "نمی", "های", "ها", "ای", "خود", "آنها", "اینها", "روی", "توسط",
    "همه", "بیش", "کم", "بین", "میان", "ضمن", "طبق", "براساس", "مورد", "نظر",
    "باشد", "باشند", "بود", "بوده", "کند", "کنند", "کرد", "کرده", "گیرد", "گیرند",
}

TOKEN_RE = re.compile(r"[آ-یa-zA-Z0-9\u200c]+(?:-[a-zA-Z0-9]+)*")


def normalize_persian(
    text: str,
    convert_digits_to_ascii: bool = True,
) -> Tuple[str, Dict[str, int]]:
    """Normalize Persian text while preserving Markdown structure and tables.

    Returns (normalized_text, stats) where stats counts concrete cleaning actions.
    """
    stats = {
        "arabic_chars_fixed": 0,
        "diacritics_removed": 0,
        "digits_unified": 0,
        "zwnj_fixed": 0,
        "whitespace_fixed": 0,
    }

    # 1. Arabic letters & tatweel
    step1 = text.translate(ARABIC_CHAR_MAP)
    if step1 != text:
        stats["arabic_chars_fixed"] = sum(
            1 for a, b in zip(text, step1) if a != b
        ) + abs(len(text) - len(step1))

    # 2. Diacritics
    step2, n_diac = DIACRITICS_RE.subn("", step1)
    stats["diacritics_removed"] = n_diac

    # 3. Digits
    if convert_digits_to_ascii:
        step3 = step2.translate(PERSIAN_ARABIC_DIGITS_TO_ASCII)
    else:
        step3 = step2
    if step3 != step2:
        stats["digits_unified"] = sum(1 for a, b in zip(step2, step3) if a != b)

    # 4. ZWNJ standardization
    step4 = step3
    zwnj_count = 0
    for pattern, repl in ZWNJ_RULES:
        step4, cnt = pattern.subn(repl, step4)
        zwnj_count += cnt
    stats["zwnj_fixed"] = zwnj_count

    # 5. Clean horizontal whitespace per line while preserving Markdown tables
    cleaned_lines: List[str] = []
    ws_fixes = 0
    for line in step4.splitlines():
        raw_line = line
        # Collapse repeated spaces/tabs (outside leading indentation)
        new_line = re.sub(r"[ \t]{2,}", " ", line.strip())
        # Clean spacing around Persian punctuation
        new_line = re.sub(r"\s+([،؛؟.!:])", r"\1", new_line)
        if new_line != raw_line:
            ws_fixes += 1
        cleaned_lines.append(new_line)
    step5 = "\n".join(cleaned_lines)
    step5 = re.sub(r"\n{3,}", "\n\n", step5).strip()
    stats["whitespace_fixed"] = ws_fixes

    return step5, stats


def tokenize_persian(text: str, remove_stopwords: bool = True) -> List[str]:
    """Tokenize normalized Persian + financial English terms for BM25 indexing."""
    norm, _ = normalize_persian(text, convert_digits_to_ascii=True)
    raw_tokens = TOKEN_RE.findall(norm.lower())
    tokens: List[str] = []
    for tok in raw_tokens:
        # Remove ZWNJ inside plural/prefix forms for flexible matching
        base = tok
        for suf in ("\u200cهای", "\u200cها", "\u200cهایی"):
            if base.endswith(suf) and len(base) > len(suf) + 2:
                base = base[: -len(suf)]
                break
        if base.startswith("می\u200c") and len(base) > 5:
            base = base[3:]
        clean = base.replace("\u200c", "")
        if len(clean) < 2 and not clean.isdigit():
            continue
        if remove_stopwords and (clean in PERSIAN_STOPWORDS or base in PERSIAN_STOPWORDS):
            continue
        tokens.append(clean)
    return tokens
