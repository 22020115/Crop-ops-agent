"""
Lớp 04: Vector Search & Hybrid Search (Vector + BM25 RRF) kèm RBAC Pre-filtering (ADR-03).
"""

from __future__ import annotations

import math
from collections import Counter
from typing import Literal

from pydantic import BaseModel

from src.core.tracing import get_current_tracer
from src.rag.chunker import DocumentChunk
from src.rag.embeddings import Embedder, HashTfidfEmbedder, tokenize

SearchMode = Literal["vector", "hybrid"]


class RetrievalResult(BaseModel):
    """Một kết quả truy xuất kèm điểm xếp hạng và phương pháp tìm kiếm."""

    chunk: DocumentChunk
    score: float
    method: SearchMode


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


class BM25Index:
    """Chỉ mục từ khóa BM25 thuần Python (tối ưu cho exact match mã lỗi, tên tài liệu)."""

    def __init__(self, documents: list[str], k1: float = 1.5, b: float = 0.75) -> None:
        self.k1 = k1
        self.b = b
        self.doc_tokens = [tokenize(doc) for doc in documents]
        self.doc_freqs: list[Counter[str]] = [Counter(toks) for toks in self.doc_tokens]
        self.doc_lens = [len(toks) for toks in self.doc_tokens]
        self.avg_dl = (sum(self.doc_lens) / len(self.doc_lens)) if self.doc_lens else 1.0

        df: Counter[str] = Counter()
        for freq in self.doc_freqs:
            for term in freq:
                df[term] += 1

        n_docs = len(documents)
        self.idf: dict[str, float] = {
            term: math.log(1.0 + (n_docs - count + 0.5) / (count + 0.5))
            for term, count in df.items()
        }

    def score(self, query_tokens: list[str], doc_idx: int) -> float:
        freq = self.doc_freqs[doc_idx]
        dl = self.doc_lens[doc_idx]
        total = 0.0
        for term in query_tokens:
            if term not in freq:
                continue
            tf = freq[term]
            idf = self.idf.get(term, 0.0)
            denom = tf + self.k1 * (1.0 - self.b + self.b * (dl / self.avg_dl))
            total += idf * ((tf * (self.k1 + 1.0)) / denom)
        return total


class HybridRetriever:
    """
    Retriever hỗ trợ cả 2 phương pháp trong kiến trúc:
    1) `vector`: Dense Vector Search
    2) `hybrid`: Kết hợp Vector Search + BM25 bằng Reciprocal Rank Fusion (RRF)
    Luôn thực thi lọc quyền `user_role in chunk.acl_roles` TRƯỚC khi xếp hạng (ADR-03).
    """

    def __init__(
        self,
        chunks: list[DocumentChunk],
        embedder: Embedder | None = None,
        *,
        rrf_k: int = 60,
    ) -> None:
        self.chunks = chunks
        self.embedder: Embedder = embedder or HashTfidfEmbedder()
        self.rrf_k = rrf_k

        texts = [c.text for c in chunks]
        self._vectors = self.embedder.embed_documents(texts)
        self._bm25 = BM25Index(texts)

    def retrieve(
        self,
        query: str,
        *,
        user_role: str,
        mode: SearchMode = "hybrid",
        top_k: int = 5,
        boost_title_match: bool = True,
    ) -> list[RetrievalResult]:
        """Truy xuất `top_k` chunk hợp lệ theo `user_role` bằng `vector` hoặc `hybrid`."""
        tracer = get_current_tracer()
        if tracer is None:
            return self._retrieve_impl(
                query=query,
                user_role=user_role,
                mode=mode,
                top_k=top_k,
                boost_title_match=boost_title_match,
            )

        with tracer.start_span("rag.retrieve", mode=mode, user_role=user_role, top_k=top_k) as span:
            results = self._retrieve_impl(
                query=query,
                user_role=user_role,
                mode=mode,
                top_k=top_k,
                boost_title_match=boost_title_match,
            )
            span.attributes["returned_count"] = len(results)
            return results

    def _retrieve_impl(
        self,
        *,
        query: str,
        user_role: str,
        mode: SearchMode,
        top_k: int,
        boost_title_match: bool,
    ) -> list[RetrievalResult]:
        # ADR-03: Pre-filtering quyền truy cập trước khi tính điểm
        allowed_indices = [i for i, c in enumerate(self.chunks) if user_role in c.acl_roles]
        if not allowed_indices:
            return []

        q_vec = self.embedder.embed_query(query)
        vector_scores = {i: _cosine_similarity(q_vec, self._vectors[i]) for i in allowed_indices}

        if mode == "vector":
            ranked = sorted(allowed_indices, key=lambda i: vector_scores[i], reverse=True)[:top_k]
            return [
                RetrievalResult(chunk=self.chunks[i], score=round(vector_scores[i], 6), method="vector")
                for i in ranked
            ]

        # Hybrid Search: RRF kết hợp Vector Rank + BM25 Rank
        q_tokens = tokenize(query)
        bm25_scores = {i: self._bm25.score(q_tokens, i) for i in allowed_indices}

        vec_ranked = sorted(allowed_indices, key=lambda i: vector_scores[i], reverse=True)
        bm25_ranked = sorted(allowed_indices, key=lambda i: bm25_scores[i], reverse=True)

        rrf_scores: dict[int, float] = {i: 0.0 for i in allowed_indices}
        for rank, idx in enumerate(vec_ranked, start=1):
            rrf_scores[idx] += 1.0 / (self.rrf_k + rank)
        for rank, idx in enumerate(bm25_ranked, start=1):
            if bm25_scores[idx] > 0:
                rrf_scores[idx] += 1.0 / (self.rrf_k + rank)

        # Nhánh "Có cần tăng độ chính xác?": cộng điểm nhẹ nếu từ khóa khớp tên tài liệu/section
        if boost_title_match and q_tokens:
            q_set = set(q_tokens)
            for idx in allowed_indices:
                meta_tokens = set(tokenize(f"{self.chunks[idx].doc_id} {self.chunks[idx].section}"))
                overlap = len(q_set & meta_tokens)
                if overlap > 0:
                    rrf_scores[idx] += 0.004 * overlap

        ranked = sorted(allowed_indices, key=lambda i: rrf_scores[i], reverse=True)[:top_k]
        return [
            RetrievalResult(chunk=self.chunks[i], score=round(rrf_scores[i], 6), method="hybrid")
            for i in ranked
        ]
