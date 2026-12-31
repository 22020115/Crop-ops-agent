"""
Benchmark offline Lớp 04 (RAG): So sánh Vector Search vs Hybrid Search trên 50 file GitLab Handbook.

Không gọi LLM trực tiếp: đo trực tiếp chất lượng truy xuất (Context Recall@5, MRR@5,
RBAC Leak Rate, Latency) trên bộ `eval/rag_qa.jsonl`.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

from src.config import REPO_ROOT
from src.rag.chunker import load_handbook_chunks
from src.rag.retriever import HybridRetriever, SearchMode


def run_benchmark(top_k: int = 5, max_words: int = 350, overlap_words: int = 50) -> None:
    manifest_path = REPO_ROOT / "data" / "raw" / "gitlab_handbook" / "manifest.json"
    eval_path = REPO_ROOT / "eval" / "rag_qa.jsonl"

    t0 = time.perf_counter()
    chunks = load_handbook_chunks(manifest_path, max_words=max_words, overlap_words=overlap_words)
    retriever = HybridRetriever(chunks)
    index_ms = round((time.perf_counter() - t0) * 1000, 2)

    cases = [
        json.loads(line)
        for line in eval_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    print(f"=== max_words={max_words}, overlap={overlap_words} -> {len(chunks)} chunks ({index_ms} ms) ===")

    for mode in ("vector", "hybrid"):
        search_mode: SearchMode = mode  # type: ignore[assignment]
        auth_cases = [c for c in cases if not c["expect_access_denied"]]
        denied_cases = [c for c in cases if c["expect_access_denied"]]

        hits = 0
        mrr_sum = 0.0
        latencies: list[float] = []

        for case in auth_cases:
            q_start = time.perf_counter()
            results = retriever.retrieve(
                case["question"],
                user_role=case["user_role"],
                mode=search_mode,
                top_k=top_k,
            )
            latencies.append((time.perf_counter() - q_start) * 1000)

            pattern = case["expected_doc_pattern"]
            matched_rank = next(
                (rank for rank, r in enumerate(results, start=1) if pattern in r.chunk.doc_id),
                None,
            )
            if matched_rank is not None:
                hits += 1
                mrr_sum += 1.0 / matched_rank

        leaks = 0
        for case in denied_cases:
            results = retriever.retrieve(
                case["question"],
                user_role=case["user_role"],
                mode=search_mode,
                top_k=top_k,
            )
            for r in results:
                if r.chunk.doc_id.startswith("finance__") or r.chunk.doc_id.startswith("total-rewards__"):
                    leaks += 1
                    break

        recall = (hits / len(auth_cases)) * 100 if auth_cases else 0.0
        mrr = mrr_sum / len(auth_cases) if auth_cases else 0.0
        avg_ms = sum(latencies) / len(latencies) if latencies else 0.0
        leak_rate = (leaks / len(denied_cases)) * 100 if denied_cases else 0.0

        print(
            f"[{mode.upper():6s}] Recall@{top_k}: {hits}/{len(auth_cases)} ({recall:.1f}%) | "
            f"MRR@{top_k}: {mrr:.3f} | RBAC Leak: {leaks}/{len(denied_cases)} ({leak_rate:.1f}%) | "
            f"Avg Latency: {avg_ms:.2f} ms"
        )


if __name__ == "__main__":
    run_benchmark(max_words=350, overlap_words=50)
    print()
    run_benchmark(max_words=750, overlap_words=100)
