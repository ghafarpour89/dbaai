"""Configuration, paths, RBAC hierarchy, and feature flags for Ablation/Dev/Frozen runs."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

DATA_PROCESSED_DIR = ROOT / "data" / "processed"
DATA_RUNTIME_DIR = ROOT / "data" / "runtime"
EVAL_DIR = ROOT / "docs" / "03_evaluation"

CHUNKS_PATH = DATA_PROCESSED_DIR / "chunks.json"
NAIVE_CHUNKS_PATH = DATA_PROCESSED_DIR / "naive_chunks.json"
DOCUMENTS_PATH = DATA_PROCESSED_DIR / "documents.json"
BENCHMARK_PATH = DATA_PROCESSED_DIR / "benchmark_funds.json"
AUDIT_DB_PATH = DATA_RUNTIME_DIR / "dba_audit.sqlite3"
EVAL_SUMMARY_PATH = EVAL_DIR / "eval_results_summary.json"
LOCKED_TEST_PATH = EVAL_DIR / "locked_test_set.json"
LOCKED_SHA_PATH = EVAL_DIR / "locked_test_set.sha256"

ROLE_ACCESS_MAP: Dict[str, List[str]] = {
    "public": ["public"],
    "product_team": ["public", "product_team"],
    "executive_only": ["public", "product_team", "executive_only"],
}

VALID_ROLES = tuple(ROLE_ACCESS_MAP.keys())

# LLM settings from .env (optional; defaults cleanly to extractive_offline)
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "extractive_offline").strip()
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").strip().rstrip("/")
LLM_API_KEY = os.getenv("LLM_API_KEY", "").strip()
LLM_MODEL_ECONOMY = os.getenv("LLM_MODEL_ECONOMY", "gpt-4o-mini").strip()
LLM_MODEL_PREMIUM = os.getenv("LLM_MODEL_PREMIUM", "gpt-4o").strip()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL_ECONOMY = os.getenv("GEMINI_MODEL_ECONOMY", "gemini-2.0-flash").strip()
GEMINI_MODEL_PREMIUM = os.getenv("GEMINI_MODEL_PREMIUM", "gemini-2.5-pro").strip()


@dataclass
class EngineConfig:
    """Toggleable configuration enabling clean v0.9-dev, v1.0-frozen, B1, and Ablation runs."""
    name: str = "MVP_v1_0_frozen"
    version_tag: str = "v1.0-frozen"
    use_dense_rrf: bool = True
    use_synonym_expansion: bool = True
    use_python_engine: bool = True
    use_guardrail: bool = True
    use_rbac: bool = True
    use_normalized_chunks: bool = True
    rrf_k: int = 60
    bm25_weight: float = 0.52
    dense_weight: float = 0.48
    top_k: int = 5
    min_evidence_score: float = 0.24
    min_lexical_overlap: float = 0.14
    llm_mode: str = "extractive_offline"  # extractive_offline | economy_api | premium_api
    log_to_db: bool = True
