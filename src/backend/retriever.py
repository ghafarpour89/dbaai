"""Hybrid Persian Retriever: BM25Okapi + Dense Char-Ngram/Word SVD + RRF (D01, D05, D06)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List

import numpy as np
from rank_bm25 import BM25Okapi
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from src.backend.config import EngineConfig
from src.backend.rbac import filter_chunks_by_role
from src.data_pipeline.normalizer import normalize_persian, tokenize_persian

PERSIAN_FINANCIAL_SYNONYMS: Dict[str, List[str]] = {
    "سود مرکب": ["صدور از محل سود", "صدور مجدد", "سود مؤثر"],
    "صدور از محل سود": ["سود مرکب", "صدور مجدد", "سود ماهانه"],
    "وثیقه": ["توثیق", "توثیق واحد", "اعتبار توثیقی"],
    "وثیقه‌گذاری": ["توثیق", "توثیق واحد", "اعتبار توثیقی"],
    "توثیق": ["وثیقه", "اعتبار غیرحضوری", "بدون ضامن"],
    "فروش": ["ابطال", "تسویه ابطال"],
    "خرید": ["صدور", "معامله"],
    "قابل معامله": ["etf", "بورس"],
    "etf": ["قابل معامله", "تابش", "کد بورسی"],
    "مخاطره": ["ریسک", "سطح ریسک"],
    "دارایی تحت مدیریت": ["aum", "همت"],
    "خالص ارزش دارایی": ["nav", "قیمت‌گذاری"],
    "سود ساده": ["سود اسمی", "سود مؤثر"],
}


def expand_persian_query(query: str) -> str:
    """Append lightweight domain synonyms for Persian financial terminology."""
    norm_q, _ = normalize_persian(query, convert_digits_to_ascii=True)
    lower_q = norm_q.lower()
    extras: List[str] = []
    for key, syns in PERSIAN_FINANCIAL_SYNONYMS.items():
        if key in lower_q:
            extras.extend(syns)
    if not extras:
        return norm_q
    return f"{norm_q} {' '.join(extras)}"


@dataclass
class RetrievedChunk:
    chunk: Dict[str, Any]
    bm25_score: float
    dense_score: float
    rrf_score: float
    lexical_overlap: float
    evidence_confidence: float


class HybridPersianRetriever:
    """Pre-Retrieval RBAC + BM25 + Dense Char-Ngram/Word Semantic Vectors + RRF (D01)."""

    def __init__(self, chunks: List[Dict[str, Any]], config: EngineConfig) -> None:
        self.all_chunks = chunks
        self.config = config
        self._role_indices: Dict[str, Dict[str, Any]] = {}

    def _get_or_build_index(self, role: str) -> Dict[str, Any]:
        cache_key = role if self.config.use_rbac else "__UNRESTRICTED__"
        if cache_key in self._role_indices:
            return self._role_indices[cache_key]

        pool = filter_chunks_by_role(self.all_chunks, role) if self.config.use_rbac else list(self.all_chunks)
        if not pool:
            empty = {"chunks": [], "bm25": None}
            self._role_indices[cache_key] = empty
            return empty

        # Build BM25 corpus (include title + section boost)
        tokenized_docs: List[List[str]] = []
        dense_texts: List[str] = []
        for c in pool:
            if self.config.use_normalized_chunks:
                base_text = f"{c['title']} {c['section']} {c['text_normalized']}"
                toks = tokenize_persian(base_text)
            else:
                base_text = c["text"]
                toks = base_text.split()
            tokenized_docs.append(toks if toks else ["empty"])
            dense_texts.append(base_text)

        bm25 = BM25Okapi(tokenized_docs)

        # Build Dense/Semantic branch: char_wb (3..5) + word TF-IDF + TruncatedSVD
        char_vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True, min_df=1)
        word_vec = TfidfVectorizer(analyzer="word", ngram_range=(1, 2), sublinear_tf=True, min_df=1)

        char_mat = char_vec.fit_transform(dense_texts)
        word_mat = word_vec.fit_transform(dense_texts)

        n_comp = min(48, max(2, len(pool) - 1), char_mat.shape[1] - 1)
        svd = TruncatedSVD(n_components=n_comp, random_state=1405)
        dense_svd = svd.fit_transform(char_mat)

        index = {
            "chunks": pool,
            "bm25": bm25,
            "tokenized_docs": tokenized_docs,
            "char_vec": char_vec,
            "word_vec": word_vec,
            "char_mat": char_mat,
            "word_mat": word_mat,
            "svd": svd,
            "dense_svd": dense_svd,
        }
        self._role_indices[cache_key] = index
        return index

    def retrieve(self, query: str, role: str, top_k: int | None = None) -> List[RetrievedChunk]:
        k = top_k or self.config.top_k
        idx = self._get_or_build_index(role)
        pool: List[Dict[str, Any]] = idx["chunks"]
        if not pool:
            return []

        query_for_search = (
            expand_persian_query(query)
            if (self.config.use_synonym_expansion and self.config.use_normalized_chunks)
            else query
        )
        if self.config.use_normalized_chunks:
            q_tokens = tokenize_persian(query_for_search)
            raw_q_tokens = set(tokenize_persian(query))
        else:
            q_tokens = query.split()
            raw_q_tokens = set(q_tokens)

        # 1. BM25 scores
        bm25_scores = np.array(idx["bm25"].get_scores(q_tokens), dtype=float)
        bm25_max = float(bm25_scores.max()) if len(bm25_scores) and bm25_scores.max() > 0 else 1.0
        bm25_norm = bm25_scores / bm25_max
        bm25_ranks = np.argsort(-bm25_scores)
        bm25_rank_map = {int(doc_i): rank + 1 for rank, doc_i in enumerate(bm25_ranks)}

        # 2. Dense / Char-Ngram semantic scores
        if self.config.use_dense_rrf:
            q_char = idx["char_vec"].transform([query_for_search])
            q_word = idx["word_vec"].transform([query_for_search])
            q_svd = idx["svd"].transform(q_char)

            sim_char = cosine_similarity(q_char, idx["char_mat"]).ravel()
            sim_word = cosine_similarity(q_word, idx["word_mat"]).ravel()
            sim_svd = cosine_similarity(q_svd, idx["dense_svd"]).ravel()
            sim_svd = np.clip(sim_svd, 0.0, 1.0)
            dense_scores = 0.45 * sim_char + 0.35 * sim_word + 0.20 * sim_svd

            dense_ranks = np.argsort(-dense_scores)
            dense_rank_map = {int(doc_i): rank + 1 for rank, doc_i in enumerate(dense_ranks)}
        else:
            dense_scores = np.zeros(len(pool), dtype=float)
            dense_rank_map = {i: len(pool) for i in range(len(pool))}

        # 3. RRF Fusion (or BM25-only when use_dense_rrf=False)
        rrf_k = self.config.rrf_k
        scored: List[RetrievedChunk] = []
        for i, chunk in enumerate(pool):
            doc_tok_set = set(idx["tokenized_docs"][i])
            overlap = (
                len(raw_q_tokens.intersection(doc_tok_set)) / max(len(raw_q_tokens), 1)
                if raw_q_tokens
                else 0.0
            )
            if self.config.use_dense_rrf:
                rrf = (
                    self.config.bm25_weight / (rrf_k + bm25_rank_map[i])
                    + self.config.dense_weight / (rrf_k + dense_rank_map[i])
                )
                confidence = round(float(min(1.0, 0.45 * bm25_norm[i] + 0.40 * dense_scores[i] + 0.35 * overlap)), 4)
            else:
                rrf = float(bm25_scores[i])
                confidence = round(float(min(1.0, 0.60 * bm25_norm[i] + 0.40 * overlap)), 4)

            scored.append(
                RetrievedChunk(
                    chunk=chunk,
                    bm25_score=round(float(bm25_scores[i]), 4),
                    dense_score=round(float(dense_scores[i]), 4),
                    rrf_score=round(float(rrf), 6),
                    lexical_overlap=round(float(overlap), 4),
                    evidence_confidence=confidence,
                )
            )

        scored.sort(key=lambda r: (r.rrf_score, r.evidence_confidence), reverse=True)
        return scored[:k]
