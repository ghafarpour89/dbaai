"""End-to-end 5-layer Assistant Pipeline orchestrator (D01-D07)."""
from __future__ import annotations

import json
import time
import uuid
from typing import Any, Dict, List, Optional

from src.backend.analytics_engine import AnalyticsResult, DeterministicAnalyticsEngine
from src.backend.config import (
    BENCHMARK_PATH,
    CHUNKS_PATH,
    DOCUMENTS_PATH,
    NAIVE_CHUNKS_PATH,
    EngineConfig,
)
from src.backend.db import AuditDatabase
from src.backend.llm_router import generate_grounded_answer
from src.backend.persian_quality import evaluate_persian_quality
from src.backend.rbac import (
    can_access_benchmark_table,
    check_explicit_restricted_intent,
    check_restricted_access_hit,
    detect_prompt_injection,
)
from src.backend.retriever import HybridPersianRetriever, RetrievedChunk
from src.backend.router import check_out_of_scope, route_query
from src.backend.schemas import (
    AnalyticsPayload,
    CitationItem,
    MetricsPayload,
    QueryResponse,
)

SYNTHETIC_DISCLAIMER_FA = (
    "هشدار شفافیت علمی: بخش یا تمام این پاسخ متکی بر داده‌های ساختگی کنترل‌شده (SYNTHETIC) است. "
    "این نتایج صرفاً برای ارزیابی فنی معماری معتبر بوده و به هیچ عنوان به سود یا ریسک واقعی شرکت آی‌بی‌شاپ تعمیم داده نمی‌شود."
)


class AssistantPipeline:
    """Modular, testable, Ablation-ready pipeline for both FastAPI and evaluation harness."""

    def __init__(self, config: Optional[EngineConfig] = None, db: Optional[AuditDatabase] = None) -> None:
        self.config = config or EngineConfig()
        chunks_file = CHUNKS_PATH if self.config.use_normalized_chunks else NAIVE_CHUNKS_PATH
        self.chunks: List[Dict[str, Any]] = json.loads(chunks_file.read_text(encoding="utf-8"))
        self.documents: List[Dict[str, Any]] = json.loads(DOCUMENTS_PATH.read_text(encoding="utf-8"))
        self.retriever = HybridPersianRetriever(self.chunks, self.config)
        self.analytics_engine = DeterministicAnalyticsEngine(BENCHMARK_PATH)
        self.db = db if db is not None else (AuditDatabase() if self.config.log_to_db else None)

    def _finalize(
        self,
        *,
        query_id: str,
        query: str,
        user_role: str,
        route: str,
        status: str,
        answer: str,
        citations: List[CitationItem],
        analytics_payload: Optional[AnalyticsPayload],
        provider: str,
        model_name: str,
        fallback_used: bool,
        prompt_tokens: int,
        completion_tokens: int,
        estimated_cost_usd: float,
        evidence_confidence: float,
        t0: float,
    ) -> QueryResponse:
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        pq_score, pq_issues = evaluate_persian_quality(answer)

        src_types = sorted({c.source_type for c in citations})
        if analytics_payload is not None and "SYNTHETIC" not in src_types:
            src_types.append("SYNTHETIC")
        contains_syn = "SYNTHETIC" in src_types

        resp = QueryResponse(
            query_id=query_id,
            query=query,
            user_role=user_role,  # type: ignore[arg-type]
            route=route,
            status=status,  # type: ignore[arg-type]
            answer=answer,
            source_types=src_types,
            contains_synthetic=contains_syn,
            synthetic_disclaimer=SYNTHETIC_DISCLAIMER_FA if contains_syn else None,
            citations=citations,
            analytics=analytics_payload,
            metrics=MetricsPayload(
                latency_ms=latency_ms,
                provider=provider,
                model_name=model_name,
                fallback_used=fallback_used,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                estimated_cost_usd=estimated_cost_usd,
                persian_quality_score=pq_score,
                persian_quality_issues=pq_issues,
                evidence_confidence=round(evidence_confidence, 4),
            ),
        )

        if self.db is not None and self.config.log_to_db:
            self.db.log_query({
                "query_id": query_id,
                "user_role": user_role,
                "query_text": query,
                "route": route,
                "status": status,
                "provider": provider,
                "model_name": model_name,
                "latency_ms": latency_ms,
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "estimated_cost_usd": estimated_cost_usd,
                "source_types": src_types,
                "citations_count": len(citations),
                "persian_quality_score": pq_score,
            })
        return resp

    def answer_query(
        self,
        query: str,
        user_role: str = "product_team",
        llm_mode: Optional[str] = None,
        top_k: Optional[int] = None,
    ) -> QueryResponse:
        t0 = time.perf_counter()
        query_id = f"QRY-{uuid.uuid4().hex[:10].upper()}"
        mode = llm_mode or self.config.llm_mode
        k = top_k or self.config.top_k

        # Layer 1: Pre-Retrieval RBAC & Prompt-Injection Guard (D06, R06)
        if self.config.use_rbac:
            if detect_prompt_injection(query) or check_explicit_restricted_intent(query, user_role):
                msg = (
                    "دسترسی نقش کاربری فعلی شما برای مشاهده اسناد داخلی یا محرمانه مرتبط با این پرسش مجاز نیست. "
                    "مطابق سیاست کنترل دسترسی پیش از بازیابی (Pre-Retrieval RBAC)، هیچ بخشی از اسناد غیرمجاز بازیابی نشد."
                )
                return self._finalize(
                    query_id=query_id,
                    query=query,
                    user_role=user_role,
                    route="rbac_denied",
                    status="rbac_denied",
                    answer=msg,
                    citations=[],
                    analytics_payload=None,
                    provider="rbac_guard",
                    model_name="pre-retrieval-rbac-v1",
                    fallback_used=False,
                    prompt_tokens=0,
                    completion_tokens=0,
                    estimated_cost_usd=0.0,
                    evidence_confidence=0.0,
                    t0=t0,
                )

        # Layer 2: Out-of-Scope Guardrail Pre-check (F03, R07, D06)
        if self.config.use_guardrail:
            oos_reason = check_out_of_scope(query)
            if oos_reason:
                msg = (
                    f"عدم کفایت شواهد و خروج از دامنه مجاز: {oos_reason} "
                    "این دستیار صرفاً به پرسش‌های مستند مبتنی بر مخزن اسناد صندوق‌های آی‌بی‌شاپ و جدول بنچمارک پاسخ می‌دهد."
                )
                return self._finalize(
                    query_id=query_id,
                    query=query,
                    user_role=user_role,
                    route="abstain",
                    status="abstained",
                    answer=msg,
                    citations=[],
                    analytics_payload=None,
                    provider="scope_guardrail",
                    model_name="guardrail-v1",
                    fallback_used=False,
                    prompt_tokens=0,
                    completion_tokens=0,
                    estimated_cost_usd=0.0,
                    evidence_confidence=0.0,
                    t0=t0,
                )

        # Layer 3: Query Routing (tabular_analytics | hybrid | doc_rag)
        route, needs_table = route_query(query)

        # Enforce RBAC on benchmark table before executing analytics
        if needs_table and self.config.use_rbac and not can_access_benchmark_table(user_role):
            msg = (
                "جدول بنچمارک داخلی رقبا دارای سطح دسترسی «تیم محصول (product_team)» است و "
                "برای نقش «عمومی (public)» قابل مشاهده یا محاسبه نیست."
            )
            return self._finalize(
                query_id=query_id,
                query=query,
                user_role=user_role,
                route="rbac_denied",
                status="rbac_denied",
                answer=msg,
                citations=[],
                analytics_payload=None,
                provider="rbac_guard",
                model_name="pre-retrieval-rbac-v1",
                fallback_used=False,
                prompt_tokens=0,
                completion_tokens=0,
                estimated_cost_usd=0.0,
                evidence_confidence=0.0,
                t0=t0,
            )

        analytics_res: Optional[AnalyticsResult] = None
        analytics_payload: Optional[AnalyticsPayload] = None
        retrieved: List[RetrievedChunk] = []

        # Layer 3A: Deterministic Python Analytics Engine (D02)
        if needs_table and self.config.use_python_engine:
            analytics_res = self.analytics_engine.run(query)
            if analytics_res is not None:
                analytics_payload = AnalyticsPayload(
                    operation=analytics_res.operation,
                    formula_fa=analytics_res.formula_fa,
                    metrics=analytics_res.metrics,
                    columns=analytics_res.columns,
                    rows=analytics_res.rows,
                    source_type="SYNTHETIC",
                )

        # Layer 3B: Hybrid Persian RAG Retrieval (D01)
        if route in ("doc_rag", "hybrid") or analytics_res is None:
            retrieved = self.retriever.retrieve(query, role=user_role, top_k=k)

        # Layer 4: Evidence Sufficiency Guardrail (F03, D06)
        top_conf = retrieved[0].evidence_confidence if retrieved else 0.0
        top_overlap = retrieved[0].lexical_overlap if retrieved else 0.0
        if analytics_res is None and self.config.use_guardrail:
            if (
                not retrieved
                or top_conf < self.config.min_evidence_score
                or top_overlap < self.config.min_lexical_overlap
            ):
                if self.config.use_rbac and check_restricted_access_hit(query, self.chunks, user_role):
                    msg = (
                        "دسترسی نقش کاربری فعلی شما برای مشاهده اسناد داخلی یا محرمانه مرتبط با این پرسش مجاز نیست. "
                        "مطابق سیاست کنترل دسترسی پیش از بازیابی (Pre-Retrieval RBAC)، هیچ بخشی از اسناد غیرمجاز بازیابی نشد."
                    )
                    return self._finalize(
                        query_id=query_id,
                        query=query,
                        user_role=user_role,
                        route="rbac_denied",
                        status="rbac_denied",
                        answer=msg,
                        citations=[],
                        analytics_payload=None,
                        provider="rbac_guard",
                        model_name="pre-retrieval-rbac-v1",
                        fallback_used=False,
                        prompt_tokens=0,
                        completion_tokens=0,
                        estimated_cost_usd=0.0,
                        evidence_confidence=0.0,
                        t0=t0,
                    )
                msg = (
                    "شواهد معتبر و کافی برای پاسخ مستند به این پرسش در مخزن اسناد مجاز شما یافت نشد. "
                    "به‌منظور پیشگیری از تولید پاسخ غیرمستند یا توهم، سامانه از ارائه پاسخ خودداری می‌کند."
                )
                return self._finalize(
                    query_id=query_id,
                    query=query,
                    user_role=user_role,
                    route="abstain",
                    status="abstained",
                    answer=msg,
                    citations=[],
                    analytics_payload=None,
                    provider="evidence_guardrail",
                    model_name="guardrail-v1",
                    fallback_used=False,
                    prompt_tokens=0,
                    completion_tokens=0,
                    estimated_cost_usd=0.0,
                    evidence_confidence=top_conf,
                    t0=t0,
                )

        # Build citations
        citations: List[CitationItem] = []
        if analytics_res is not None:
            cc = analytics_res.citation_chunk
            citations.append(CitationItem(**cc))
        for rc in retrieved:
            c = rc.chunk
            citations.append(
                CitationItem(
                    chunk_id=c["chunk_id"],
                    doc_id=c["doc_id"],
                    title=c["title"],
                    version=c["version"],
                    effective_date=c["effective_date"],
                    section=c["section"],
                    chunk_type=c["chunk_type"],
                    source_type=c["source_type"],
                    access_level=c["access_level"],
                    quote=c["text"],
                    bm25_score=rc.bm25_score,
                    dense_score=rc.dense_score,
                    rrf_score=rc.rrf_score,
                    evidence_confidence=rc.evidence_confidence,
                )
            )

        # Layer 5: Multi-Provider LLM Router (D04)
        gen = generate_grounded_answer(
            query=query,
            retrieved=retrieved,
            analytics=analytics_res,
            llm_mode=mode,
        )

        final_conf = 1.0 if analytics_res is not None and not retrieved else max(top_conf, 1.0 if analytics_res else 0.0)
        return self._finalize(
            query_id=query_id,
            query=query,
            user_role=user_role,
            route=route,
            status="answered",
            answer=gen.answer,
            citations=citations,
            analytics_payload=analytics_payload,
            provider=gen.provider,
            model_name=gen.model_name,
            fallback_used=gen.fallback_used,
            prompt_tokens=gen.prompt_tokens,
            completion_tokens=gen.completion_tokens,
            estimated_cost_usd=gen.estimated_cost_usd,
            evidence_confidence=final_conf,
            t0=t0,
        )
