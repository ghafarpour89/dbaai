"""FastAPI integration tests covering all MVP endpoints and HITL SQLite logging (T01, D07, R08)."""
from __future__ import annotations

from fastapi.testclient import TestClient

from src.backend.main import app

client = TestClient(app)


def test_health_endpoint() -> None:
    r = client.get("/api/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ok"
    assert data["deployment_mode"] == "Local-Only"
    assert data["documents_count"] == 19
    assert data["benchmark_funds_count"] == 15


def test_query_doc_rag_and_hitl_feedback_persistence() -> None:
    r = client.post(
        "/api/query",
        json={
            "query": "آیا امکان فعال‌سازی صدور از محل سود در صندوق گنجینه زرین شهر وجود دارد؟",
            "user_role": "public",
            "llm_mode": "extractive_offline",
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "answered"
    assert body["route"] == "doc_rag"
    assert any(c["doc_id"] == "IB-GANJ-01" for c in body["citations"])
    assert "PUBLIC_REAL" in body["source_types"]
    assert body["metrics"]["persian_quality_score"] >= 4.0

    # Submit HITL feedback and confirm persistence in audit logs
    fb = client.post(
        "/api/feedback",
        json={
            "query_id": body["query_id"],
            "hitl_status": "approved",
            "comment": "پاسخ مستند و دقیق است.",
        },
    )
    assert fb.status_code == 200
    assert fb.json()["hitl_status"] == "approved"

    logs = client.get("/api/audit-logs?limit=10").json()["logs"]
    matched = [row for row in logs if row["query_id"] == body["query_id"]]
    assert len(matched) == 1
    assert matched[0]["hitl_status"] == "approved"


def test_benchmark_endpoint_rbac_403_vs_200() -> None:
    r_pub = client.get("/api/benchmark?role=public")
    assert r_pub.status_code == 403

    r_prod = client.get("/api/benchmark?role=product_team")
    assert r_prod.status_code == 200
    data = r_prod.json()
    assert data["source_type"] == "SYNTHETIC"
    assert len(data["rows"]) == 15


def test_documents_endpoint_respects_role() -> None:
    d_pub = client.get("/api/documents?role=public").json()
    d_prod = client.get("/api/documents?role=product_team").json()
    d_exec = client.get("/api/documents?role=executive_only").json()
    assert d_pub["total_visible"] == 10
    assert d_prod["total_visible"] == 15
    assert d_exec["total_visible"] == 19


def test_user_eval_endpoint_saves_and_lists() -> None:
    payload = {
        "evaluator_code": "TEST-P99",
        "evaluator_role": "تست خودکار یکپارچگی",
        "order_group": "A_manual_first",
        "tasks": [
            {"task_id": "TASK-01", "method": "B0_manual", "duration_seconds": 120.0, "completed": True, "accuracy_self_check": True},
            {"task_id": "TASK-02", "method": "MVP", "duration_seconds": 25.0, "completed": True, "accuracy_self_check": True},
        ],
        "likert_trust": 5,
        "likert_citation": 5,
        "likert_speed": 5,
        "likert_persian": 5,
        "likert_overall": 5,
        "qualitative_comment": "ثبت آزمون یکپارچگی pytest",
    }
    r = client.post("/api/user-eval", json=payload)
    assert r.status_code == 200
    assert r.json()["ok"] is True

    listing = client.get("/api/user-eval").json()
    assert listing["count"] >= 1
