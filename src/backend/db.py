"""SQLite persistence for Audit Log (R08) and 5-minute Human User Evaluation sessions (T06)."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.backend.config import AUDIT_DB_PATH


class AuditDatabase:
    def __init__(self, db_path: Path = AUDIT_DB_PATH) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS audit_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    query_id TEXT UNIQUE NOT NULL,
                    created_at TEXT NOT NULL,
                    user_role TEXT NOT NULL,
                    query_text TEXT NOT NULL,
                    route TEXT NOT NULL,
                    status TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    model_name TEXT NOT NULL,
                    latency_ms REAL NOT NULL,
                    prompt_tokens INTEGER NOT NULL DEFAULT 0,
                    completion_tokens INTEGER NOT NULL DEFAULT 0,
                    estimated_cost_usd REAL NOT NULL DEFAULT 0.0,
                    source_types_json TEXT NOT NULL,
                    citations_count INTEGER NOT NULL DEFAULT 0,
                    persian_quality_score REAL NOT NULL DEFAULT 5.0,
                    hitl_status TEXT NOT NULL DEFAULT 'pending',
                    hitl_error_category TEXT,
                    hitl_comment TEXT
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS user_eval_sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    evaluator_code TEXT NOT NULL,
                    evaluator_role TEXT NOT NULL,
                    order_group TEXT NOT NULL,
                    tasks_json TEXT NOT NULL,
                    likert_trust INTEGER NOT NULL,
                    likert_citation INTEGER NOT NULL,
                    likert_speed INTEGER NOT NULL,
                    likert_persian INTEGER NOT NULL,
                    likert_overall INTEGER NOT NULL,
                    qualitative_comment TEXT
                )
                """
            )

    def log_query(self, record: Dict[str, Any]) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO audit_logs (
                    query_id, created_at, user_role, query_text, route, status,
                    provider, model_name, latency_ms, prompt_tokens, completion_tokens,
                    estimated_cost_usd, source_types_json, citations_count,
                    persian_quality_score, hitl_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending')
                """,
                (
                    record["query_id"],
                    now,
                    record["user_role"],
                    record["query_text"],
                    record["route"],
                    record["status"],
                    record["provider"],
                    record["model_name"],
                    record["latency_ms"],
                    record.get("prompt_tokens", 0),
                    record.get("completion_tokens", 0),
                    record.get("estimated_cost_usd", 0.0),
                    json.dumps(record.get("source_types", []), ensure_ascii=False),
                    record.get("citations_count", 0),
                    record.get("persian_quality_score", 5.0),
                ),
            )

    def update_feedback(
        self,
        query_id: str,
        hitl_status: str,
        error_category: Optional[str] = None,
        comment: Optional[str] = None,
    ) -> bool:
        with self._connect() as conn:
            cur = conn.execute(
                """
                UPDATE audit_logs
                SET hitl_status = ?, hitl_error_category = ?, hitl_comment = ?
                WHERE query_id = ?
                """,
                (hitl_status, error_category, comment, query_id),
            )
            return cur.rowcount > 0

    def list_logs(self, limit: int = 50) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM audit_logs ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        out: List[Dict[str, Any]] = []
        for r in rows:
            d = dict(r)
            d["source_types"] = json.loads(d.pop("source_types_json", "[]"))
            out.append(d)
        return out

    def save_user_eval(self, payload: Dict[str, Any]) -> int:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO user_eval_sessions (
                    created_at, evaluator_code, evaluator_role, order_group, tasks_json,
                    likert_trust, likert_citation, likert_speed, likert_persian,
                    likert_overall, qualitative_comment
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    now,
                    payload["evaluator_code"],
                    payload["evaluator_role"],
                    payload["order_group"],
                    json.dumps(payload["tasks"], ensure_ascii=False),
                    payload["likert_trust"],
                    payload["likert_citation"],
                    payload["likert_speed"],
                    payload["likert_persian"],
                    payload["likert_overall"],
                    payload.get("qualitative_comment", ""),
                ),
            )
            return int(cur.lastrowid or 0)

    def list_user_evals(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM user_eval_sessions ORDER BY id DESC"
            ).fetchall()
        out: List[Dict[str, Any]] = []
        for r in rows:
            d = dict(r)
            d["tasks"] = json.loads(d.pop("tasks_json", "[]"))
            out.append(d)
        return out
