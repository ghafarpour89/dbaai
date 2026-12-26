"""FastAPI application for iBshop Grounded Analytical Assistant MVP (localhost:8100)."""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from src.backend.config import (
    EVAL_SUMMARY_PATH,
    GEMINI_API_KEY,
    LLM_API_KEY,
    LOCKED_SHA_PATH,
    LOCKED_TEST_PATH,
    EngineConfig,
)
from src.backend.db import AuditDatabase
from src.backend.pipeline import AssistantPipeline
from src.backend.rbac import allowed_levels_for_role, can_access_benchmark_table
from src.backend.schemas import (
    FeedbackRequest,
    FeedbackResponse,
    QueryRequest,
    QueryResponse,
    UserEvalSubmission,
    UserRole,
)

app = FastAPI(
    title="دستیار مستند و تحلیلی پایش صندوق‌ها و تحلیل رقبا (آی‌بی‌شاپ — DBA MVP)",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5178",
        "http://127.0.0.1:5178",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

db = AuditDatabase()
pipeline = AssistantPipeline(config=EngineConfig(), db=db)


@app.get("/api/health")
def health() -> Dict[str, Any]:
    return {
        "status": "ok",
        "version": pipeline.config.version_tag,
        "deployment_mode": "Local-Only",
        "documents_count": len(pipeline.documents),
        "chunks_count": len(pipeline.chunks),
        "benchmark_funds_count": len(pipeline.analytics_engine.df),
        "live_llm_configured": bool(LLM_API_KEY or GEMINI_API_KEY),
    }


@app.post("/api/query", response_model=QueryResponse)
def run_query(req: QueryRequest) -> QueryResponse:
    return pipeline.answer_query(
        query=req.query,
        user_role=req.user_role,
        llm_mode=req.llm_mode,
        top_k=req.top_k,
    )


@app.get("/api/documents")
def list_documents(role: UserRole = Query(default="product_team")) -> Dict[str, Any]:
    allowed = set(allowed_levels_for_role(role))
    visible_docs = []
    for d in pipeline.documents:
        if d["access_level"] in allowed:
            doc_chunks = [
                {
                    "chunk_id": c["chunk_id"],
                    "section": c["section"],
                    "chunk_type": c["chunk_type"],
                    "text": c["text"],
                }
                for c in pipeline.chunks
                if c["doc_id"] == d["doc_id"]
            ]
            visible_docs.append({
                "doc_id": d["doc_id"],
                "title": d["title"],
                "version": d["version"],
                "effective_date": d["effective_date"],
                "source_type": d["source_type"],
                "access_level": d["access_level"],
                "source_ref": d["source_ref"],
                "chunk_count": d["chunk_count"],
                "chunks": doc_chunks,
            })
    return {
        "role": role,
        "allowed_levels": list(allowed),
        "total_visible": len(visible_docs),
        "total_corpus": len(pipeline.documents),
        "documents": visible_docs,
    }


@app.get("/api/benchmark")
def get_benchmark(role: UserRole = Query(default="product_team")) -> Dict[str, Any]:
    if not can_access_benchmark_table(role):
        raise HTTPException(
            status_code=403,
            detail="دسترسی به جدول بنچمارک رقبا (SYN-BENCH-01) برای نقش عمومی (public) مجاز نیست.",
        )
    return {
        "table_id": "SYN-BENCH-01",
        "source_type": "SYNTHETIC",
        "access_level": "product_team",
        "disclaimer": "تمام ارقام این جدول ساختگی (SYNTHETIC) بوده و صرفاً برای ارزیابی فنی موتور محاسباتی طراحی شده‌اند.",
        "rows": pipeline.analytics_engine.get_all_rows(),
    }


@app.post("/api/feedback", response_model=FeedbackResponse)
def submit_feedback(req: FeedbackRequest) -> FeedbackResponse:
    ok = db.update_feedback(
        query_id=req.query_id,
        hitl_status=req.hitl_status,
        error_category=req.error_category,
        comment=req.comment,
    )
    if not ok:
        raise HTTPException(status_code=404, detail="شناسه پرسش در لاگ ممیزی یافت نشد.")
    return FeedbackResponse(ok=True, query_id=req.query_id, hitl_status=req.hitl_status)


@app.get("/api/audit-logs")
def get_audit_logs(limit: int = Query(default=50, ge=1, le=200)) -> Dict[str, Any]:
    logs = db.list_logs(limit=limit)
    return {"count": len(logs), "logs": logs}


@app.get("/api/eval/summary")
def get_eval_summary() -> Dict[str, Any]:
    sha_ok = False
    sha_value = ""
    if LOCKED_TEST_PATH.exists() and LOCKED_SHA_PATH.exists():
        expected = LOCKED_SHA_PATH.read_text(encoding="utf-8").strip().split()[0]
        actual = hashlib.sha256(LOCKED_TEST_PATH.read_bytes()).hexdigest()
        sha_ok = expected == actual
        sha_value = actual

    if not EVAL_SUMMARY_PATH.exists():
        return {
            "available": False,
            "locked_sha256_verified": sha_ok,
            "locked_sha256": sha_value,
            "message": "اسکریپت ارزیابی قفل‌شده هنوز اجرا نشده است.",
        }

    data = json.loads(EVAL_SUMMARY_PATH.read_text(encoding="utf-8"))
    data["available"] = True
    data["locked_sha256_verified"] = sha_ok
    data["locked_sha256"] = sha_value
    return data


@app.post("/api/user-eval")
def save_user_eval(req: UserEvalSubmission) -> Dict[str, Any]:
    row_id = db.save_user_eval(req.model_dump())
    return {"ok": True, "session_id": row_id, "evaluator_code": req.evaluator_code}


@app.get("/api/user-eval")
def list_user_evals() -> Dict[str, Any]:
    sessions = db.list_user_evals()
    return {"count": len(sessions), "sessions": sessions}
