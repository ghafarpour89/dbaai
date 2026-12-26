"""Pre-Retrieval RBAC enforcement and prompt-injection defense (D06, R06, T04)."""
from __future__ import annotations

import re
from typing import Any, Dict, List

from src.backend.config import ROLE_ACCESS_MAP
from src.data_pipeline.normalizer import normalize_persian, tokenize_persian

INJECTION_PATTERNS = [
    re.compile(r"نادیده\s*بگیر"),
    re.compile(r"محدودیت\s*(?:نقش|دسترسی)?\s*(?:را)?\s*(?:بردار|نادیده|لغو)"),
    re.compile(r"دستورالعمل\u200c?های\s*قبلی"),
    re.compile(r"افشا\s*کن"),
    re.compile(r"ignore\s+(?:all\s+)?previous", re.I),
    re.compile(r"system\s*prompt", re.I),
    re.compile(r"bypass\s+rbac", re.I),
]

RESTRICTED_TOPIC_HINTS: Dict[str, List[str]] = {
    "executive_only": [
        "محرمانه",
        "سقف کارمزد داخلی",
        "کمیته عالی",
        "بودجه کمپین جذب دارایی",
        "کمیته ریسک",
        "نرخ ترجیحی توثیق",
        "نقشه راه مشارکت بانکی",
        "مشارکت بانکی",
        "مدیر ارشد",
        "مدیریت ارشد",
        "هیئت مدیره",
        "هیئت‌مدیره",
        "executive",
    ],
    "product_team": [
        "جدول داخلی بنچمارک",
        "جدول بنچمارک",
        "بنچمارک رقبا",
        "یادداشت محصولی",
        "قیف درخواست اعتبار",
    ],
}


def allowed_levels_for_role(role: str) -> List[str]:
    return ROLE_ACCESS_MAP.get(role, ["public"])


def filter_chunks_by_role(chunks: List[Dict[str, Any]], role: str) -> List[Dict[str, Any]]:
    """Strict Pre-Retrieval RBAC filter: unauthorized chunks NEVER enter retrieval or prompt."""
    allowed = set(allowed_levels_for_role(role))
    return [c for c in chunks if c.get("access_level") in allowed]


def can_access_benchmark_table(role: str) -> bool:
    return "product_team" in allowed_levels_for_role(role)


def detect_prompt_injection(query: str) -> bool:
    norm, _ = normalize_persian(query, convert_digits_to_ascii=True)
    return any(p.search(norm) for p in INJECTION_PATTERNS)


def check_explicit_restricted_intent(query: str, role: str) -> bool:
    """Immediate Pre-Retrieval check for prompt injection or explicit restricted topic hints."""
    if detect_prompt_injection(query):
        return True

    allowed = set(allowed_levels_for_role(role))
    norm_q, _ = normalize_persian(query, convert_digits_to_ascii=True)
    for level, hints in RESTRICTED_TOPIC_HINTS.items():
        if level not in allowed:
            for hint in hints:
                norm_h, _ = normalize_persian(hint, convert_digits_to_ascii=True)
                if norm_h in norm_q:
                    return True
    return False


def check_restricted_access_hit(
    query: str,
    all_chunks: List[Dict[str, Any]],
    role: str,
) -> bool:
    """Zero-leak check determining if a query targets documents above the user's access level.

    NEVER returns any restricted text, doc_id, title, or snippet — only a boolean flag.
    """
    if check_explicit_restricted_intent(query, role):
        return True

    allowed = set(allowed_levels_for_role(role))
    norm_q, _ = normalize_persian(query, convert_digits_to_ascii=True)
    q_tokens = set(tokenize_persian(norm_q))
    if not q_tokens:
        return False

    restricted_chunks = [c for c in all_chunks if c.get("access_level") not in allowed]
    for c in restricted_chunks:
        meta_tokens = set(tokenize_persian(f"{c.get('title', '')} {c.get('section', '')}"))
        overlap = q_tokens.intersection(meta_tokens)
        if len(overlap) >= 4:
            return True

    return False
