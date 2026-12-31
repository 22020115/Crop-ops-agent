# Feature 04 — RAG (`feature/04-rag`)

## 1. Problem
LLM không có tri thức nội bộ công ty và dễ bịa thông tin. Đồng thời cần so sánh giữa Vector Search thuần và Hybrid Search (Vector + BM25) trên bộ dữ liệu thực tế trước khi nối vào LLM.

## 2. Decision
- Heading-aware Markdown chunker (`max_words=350`, `overlap_words=50`) sau khi xóa YAML frontmatter (**ADR-02**).
- Cài đặt cả **Vector Search** (Cosine) và **Hybrid Search** (Vector + BM25 qua RRF + title boost).
- Thực thi **RBAC Pre-filtering** (`user_role in chunk.acl_roles`) ngay trước khi xếp hạng (**ADR-03**).
- Dùng `HashTfidfEmbedder` (0 phụ thuộc) để benchmark retrieval offline trước, kèm `OpenAICompatibleEmbedder` cho API thật.

## 3. Implementation
- `src/rag/chunker.py`, `src/rag/embeddings.py`, `src/rag/retriever.py`.
- `scripts/eval_rag_retrieval.py` + `eval/rag_qa.jsonl` trên 50 file GitLab Handbook (`984 chunks`).
- `Tests/unit/test_rag.py`.

## 4. Evidence
- `pytest -m unit`: `test_rag.py` (3 passed).
- Benchmark offline (`scripts/eval_rag_retrieval.py`, 50 file → `984 chunks`):
  - **Vector Search:** `Recall@5 = 8/8 (100.0%)` | `MRR@5 = 0.692` | `RBAC Leak = 0/2 (0.0%)` | `Avg Latency = 17.50 ms`
  - **Hybrid Search:** `Recall@5 = 8/8 (100.0%)` | `MRR@5 = 0.854` | `RBAC Leak = 0/2 (0.0%)` | `Avg Latency = 21.00 ms`

## 5. Reflection (Learning & Limitations)
- **Đạt được:** Chứng minh bằng số liệu rằng Hybrid Search cải thiện thứ hạng (`MRR@5`: `0.692 → 0.854`) với độ trễ tăng không đáng kể (`+3.5 ms`).
- **Hạn chế:** Đánh giá hiện tại mới đo tầng Retrieval bằng `HashTfidfEmbedder` offline trên 10 câu mẫu; chưa đo `Faithfulness` end-to-end với LLM thật và Vector DB ngoài (Qdrant).
