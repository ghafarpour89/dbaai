"""Pydantic v2 request/response schemas for the DBA FastAPI backend."""
from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field

UserRole = Literal["public", "product_team", "executive_only"]
LlmMode = Literal["extractive_offline", "economy_api", "premium_api"]
QueryStatus = Literal["answered", "abstained", "rbac_denied"]
HitlStatus = Literal["pending", "approved", "rejected"]


class QueryRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=1500)
    user_role: UserRole = Field(default="product_team")
    llm_mode: LlmMode = Field(default="extractive_offline")
    top_k: int = Field(default=5, ge=1, le=10)


class CitationItem(BaseModel):
    chunk_id: str
    doc_id: str
    title: str
    version: str
    effective_date: str
    section: str
    chunk_type: str
    source_type: Literal["PUBLIC_REAL", "SYNTHETIC"]
    access_level: UserRole
    quote: str
    bm25_score: float = 0.0
    dense_score: float = 0.0
    rrf_score: float = 0.0
    evidence_confidence: float = 0.0


class AnalyticsPayload(BaseModel):
    operation: str
    formula_fa: str
    metrics: Dict[str, Any] = Field(default_factory=dict)
    columns: List[Dict[str, str]] = Field(default_factory=list)
    rows: List[Dict[str, Any]] = Field(default_factory=list)
    source_type: Literal["SYNTHETIC"] = "SYNTHETIC"


class MetricsPayload(BaseModel):
    latency_ms: float
    provider: str
    model_name: str
    fallback_used: bool = False
    prompt_tokens: int = 0
    completion_tokens: int = 0
    estimated_cost_usd: float = 0.0
    persian_quality_score: float = 5.0
    persian_quality_issues: List[str] = Field(default_factory=list)
    evidence_confidence: float = 0.0


class QueryResponse(BaseModel):
    query_id: str
    query: str
    user_role: UserRole
    route: str
    status: QueryStatus
    answer: str
    source_types: List[str] = Field(default_factory=list)
    contains_synthetic: bool = False
    synthetic_disclaimer: Optional[str] = None
    citations: List[CitationItem] = Field(default_factory=list)
    analytics: Optional[AnalyticsPayload] = None
    metrics: MetricsPayload


class FeedbackRequest(BaseModel):
    query_id: str
    hitl_status: Literal["approved", "rejected"]
    error_category: Optional[str] = None
    comment: Optional[str] = None


class FeedbackResponse(BaseModel):
    ok: bool
    query_id: str
    hitl_status: str


class UserEvalTaskItem(BaseModel):
    task_id: str
    method: Literal["B0_manual", "MVP"]
    duration_seconds: float = Field(..., ge=0.0)
    completed: bool = True
    accuracy_self_check: bool = True


class UserEvalSubmission(BaseModel):
    evaluator_code: str = Field(..., min_length=2, max_length=40)
    evaluator_role: str = Field(default="مدیر محصول / تحلیل‌گر فین‌تک")
    order_group: Literal["A_manual_first", "B_mvp_first"]
    tasks: List[UserEvalTaskItem]
    likert_trust: int = Field(..., ge=1, le=5)
    likert_citation: int = Field(..., ge=1, le=5)
    likert_speed: int = Field(..., ge=1, le=5)
    likert_persian: int = Field(..., ge=1, le=5)
    likert_overall: int = Field(..., ge=1, le=5)
    qualitative_comment: str = ""
