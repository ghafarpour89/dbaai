"""Multi-Provider LLM Router: extractive_offline + OpenAI-compatible + Gemini (D04)."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import httpx

from src.backend.analytics_engine import AnalyticsResult
from src.backend.config import (
    GEMINI_API_KEY,
    GEMINI_MODEL_ECONOMY,
    GEMINI_MODEL_PREMIUM,
    LLM_API_KEY,
    LLM_BASE_URL,
    LLM_MODEL_ECONOMY,
    LLM_MODEL_PREMIUM,
    LLM_PROVIDER,
)
from src.backend.retriever import RetrievedChunk
from src.data_pipeline.normalizer import normalize_persian, tokenize_persian

SENT_SPLIT_RE = re.compile(r"(?<=[.؟!])\s+|\n+")

SYSTEM_PROMPT_FA = """تو دستیار مستند و تحلیلی واحد مدیریت محصول شرکت آی‌بی‌شاپ هستی.
قواعد غیرقابل نقض:
1. پاسخ را صرفاً بر پایه شواهد ارائه‌شده در متن بازیابی‌شده و نتیجه موتور محاسباتی پایتون بنویس و هیچ عدد یا قاعده‌ای از خودت اضافه نکن.
2. کنار هر ادعا، شناسه سند و بخش را به شکل [doc_id | بخش] ذکر کن.
3. از فارسی رسمی، روان و معیار با نیم‌فاصله صحیح استفاده کن (بدون حذف «را» و بدون عربی‌گرایی).
4. اگر شواهد کافی نیست، صراحتاً عدم کفایت شواهد را اعلام کن.
"""


@dataclass
class GenerationResult:
    answer: str
    provider: str
    model_name: str
    fallback_used: bool
    prompt_tokens: int
    completion_tokens: int
    estimated_cost_usd: float


def _extract_grounded_sentences(query: str, retrieved: List[RetrievedChunk], max_sentences: int = 3) -> str:
    """Build a crisp, natural Persian grounded answer directly from top retrieved chunks."""
    q_tokens = set(tokenize_persian(query))
    candidates: List[tuple[float, str, str, str]] = []

    for rank, rc in enumerate(retrieved[:3]):
        chunk = rc.chunk
        body_lines = chunk["text"].splitlines()
        # Skip the first line if it repeats the section heading
        body = "\n".join(body_lines[1:]).strip() if len(body_lines) > 1 else chunk["text"]

        if chunk["chunk_type"] == "table":
            # Pick best matching table rows
            table_lines = [ln for ln in body.splitlines() if ln.strip().startswith("|") and "---" not in ln]
            if len(table_lines) >= 2:
                header = table_lines[0]
                best_rows = sorted(
                    table_lines[1:],
                    key=lambda row: len(q_tokens.intersection(set(tokenize_persian(row)))),
                    reverse=True,
                )[:3]
                snippet = " | ".join(r.strip("| ").replace(" | ", " — ") for r in best_rows)
                candidates.append((rc.evidence_confidence + 0.15 - rank * 0.05, snippet, chunk["doc_id"], chunk["section"]))
            continue

        sentences = [s.strip() for s in SENT_SPLIT_RE.split(body) if len(s.strip()) > 20]
        for s in sentences:
            s_toks = set(tokenize_persian(s))
            overlap = len(q_tokens.intersection(s_toks)) / max(len(q_tokens), 1)
            score = overlap * 0.7 + rc.evidence_confidence * 0.3 - rank * 0.08
            candidates.append((score, s, chunk["doc_id"], chunk["section"]))

    if not candidates:
        top = retrieved[0].chunk
        return f"بر اساس سند «{top['title']}» ([{top['doc_id']} | {top['section']}])، {top['text']}"

    candidates.sort(key=lambda x: x[0], reverse=True)
    chosen_texts: List[str] = []
    seen = set()
    for _, sent, doc_id, section in candidates:
        key = sent[:60]
        if key in seen:
            continue
        seen.add(key)
        clean_sent = sent.rstrip(".")
        chosen_texts.append(f"{clean_sent} ([{doc_id} | {section}]).")
        if len(chosen_texts) >= max_sentences:
            break

    clean_answer, _ = normalize_persian(" ".join(chosen_texts), convert_digits_to_ascii=False)
    return clean_answer


def _call_openai_compatible(prompt: str, model: str) -> Optional[GenerationResult]:
    if not LLM_API_KEY:
        return None
    try:
        resp = httpx.post(
            f"{LLM_BASE_URL}/chat/completions",
            headers={"Authorization": f"Bearer {LLM_API_KEY}", "Content-Type": "application/json"},
            json={
                "model": model,
                "temperature": 0.1,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT_FA},
                    {"role": "user", "content": prompt},
                ],
            },
            timeout=25.0,
        )
        resp.raise_for_status()
        data = resp.json()
        text = data["choices"][0]["message"]["content"].strip()
        usage = data.get("usage", {})
        pt = int(usage.get("prompt_tokens", 0))
        ct = int(usage.get("completion_tokens", 0))
        # Rough economy vs premium USD pricing estimate
        rate_in = 0.00015 if "mini" in model.lower() or "flash" in model.lower() else 0.0025
        rate_out = 0.00060 if "mini" in model.lower() or "flash" in model.lower() else 0.0100
        cost = round((pt / 1000.0) * rate_in + (ct / 1000.0) * rate_out, 6)
        clean_text, _ = normalize_persian(text, convert_digits_to_ascii=False)
        return GenerationResult(
            answer=clean_text,
            provider="openai_compatible",
            model_name=model,
            fallback_used=False,
            prompt_tokens=pt,
            completion_tokens=ct,
            estimated_cost_usd=cost,
        )
    except Exception:
        return None


def _call_gemini(prompt: str, model: str) -> Optional[GenerationResult]:
    if not GEMINI_API_KEY:
        return None
    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={GEMINI_API_KEY}"
        resp = httpx.post(
            url,
            json={
                "system_instruction": {"parts": [{"text": SYSTEM_PROMPT_FA}]},
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.1},
            },
            timeout=25.0,
        )
        resp.raise_for_status()
        data = resp.json()
        text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
        usage = data.get("usageMetadata", {})
        pt = int(usage.get("promptTokenCount", 0))
        ct = int(usage.get("candidatesTokenCount", 0))
        rate_in = 0.00010 if "flash" in model.lower() else 0.00125
        rate_out = 0.00040 if "flash" in model.lower() else 0.00500
        cost = round((pt / 1000.0) * rate_in + (ct / 1000.0) * rate_out, 6)
        clean_text, _ = normalize_persian(text, convert_digits_to_ascii=False)
        return GenerationResult(
            answer=clean_text,
            provider="gemini",
            model_name=model,
            fallback_used=False,
            prompt_tokens=pt,
            completion_tokens=ct,
            estimated_cost_usd=cost,
        )
    except Exception:
        return None


def generate_grounded_answer(
    query: str,
    retrieved: List[RetrievedChunk],
    analytics: Optional[AnalyticsResult],
    llm_mode: str = "extractive_offline",
) -> GenerationResult:
    """Route generation across extractive_offline, economy_api, or premium_api with safe fallback."""
    # Build context prompt for live API modes
    if llm_mode in ("economy_api", "premium_api"):
        ctx_parts: List[str] = []
        if analytics is not None:
            ctx_parts.append(f"[نتیجه قطعی موتور محاسباتی پایتون — SYN-BENCH-01]:\n{analytics.summary_fa}\nفرمول: {analytics.formula_fa}")
        for rc in retrieved[:4]:
            c = rc.chunk
            ctx_parts.append(f"[{c['doc_id']} | {c['section']} | {c['source_type']}]:\n{c['text']}")
        prompt = f"پرسش کاربر:\n{query}\n\nشواهد مجاز:\n" + "\n\n".join(ctx_parts)

        live_res: Optional[GenerationResult] = None
        if LLM_PROVIDER == "gemini" or (GEMINI_API_KEY and not LLM_API_KEY):
            model = GEMINI_MODEL_ECONOMY if llm_mode == "economy_api" else GEMINI_MODEL_PREMIUM
            live_res = _call_gemini(prompt, model)
        elif LLM_API_KEY:
            model = LLM_MODEL_ECONOMY if llm_mode == "economy_api" else LLM_MODEL_PREMIUM
            live_res = _call_openai_compatible(prompt, model)

        if live_res is not None:
            return live_res
        # Graceful fallback to extractive_offline
        fallback = True
    else:
        fallback = False

    # Deterministic grounded extractive offline mode
    parts: List[str] = []
    if analytics is not None:
        parts.append(f"{analytics.summary_fa} ([SYN-BENCH-01 | موتور محاسباتی قطعی پایتون]).")
    if retrieved:
        parts.append(_extract_grounded_sentences(query, retrieved, max_sentences=2 if analytics else 3))

    answer_text = "\n\n".join(p for p in parts if p).strip()
    clean_answer, _ = normalize_persian(answer_text, convert_digits_to_ascii=False)
    return GenerationResult(
        answer=clean_answer,
        provider="extractive_offline",
        model_name="deterministic-grounded-v1.0",
        fallback_used=fallback,
        prompt_tokens=0,
        completion_tokens=0,
        estimated_cost_usd=0.0,
    )
