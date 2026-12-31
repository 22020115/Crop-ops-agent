# Feature 09 — Prompt Caching (`feature/09-prompt-caching`)

## 1. Problem
Mỗi lượt gọi Agent đều phải gửi kèm System Prompt, JSON Schema của các MCP Tools và Core Policy (chiếm phần lớn input tokens). Nếu đặt thông tin biến động (`timestamp`, `user_role`, `query`) lên đầu prompt, cơ chế Prefix Cache sẽ miss 100%, làm tăng độ trễ (TTFT) và chi phí token.

## 2. Decision
- Áp dụng **ADR-05 (Static-First Prefix)**: `PromptCacheManager.build_static_prefix()` ghép `static_instructions + tools_schema + core_policy` cố định lên đầu; đẩy toàn bộ phần động (`user_role`, `RAG context`, `history`, `query`) xuống `dynamic_suffix`.
- Theo dõi `Exact Prefix Match` qua `prefix_hash` (SHA-256), tách rõ `cache_creation_tokens` (lượt đầu miss) vs `cached_tokens` (các lượt sau hit), và phát span `"cache.lookup"` sang Lớp 03 (`Tracer`).

## 3. Implementation
- `src/core/caching.py`: `PromptCacheManager`, `CacheLookupResult`, `estimate_tokens()`.
- `scripts/eval_caching.py`: Đối chứng `Dynamic-First` vs `Static-First` trên 10 câu hỏi `eval/rag_qa.jsonl`.
- `Tests/unit/test_caching.py`.

## 4. Evidence
- `pytest -m "unit or security"`: **43/43 passed** (`test_caching.py`: 3/3 passed).
- Kết quả đối chứng `scripts/eval_caching.py` *(mô phỏng exact-prefix local trên chuỗi 10 truy vấn, không nhân bản `core_policy`, chưa đo API thật)*:
  - **Dynamic-First (Anti-pattern):** `Hits = 0/10` | `Cached Ratio = 0.0%` | `Savings = 0.0%`
  - **Static-First (ADR-05):** **`Hits = 9/10`** | **`Cached Ratio = 86.8%`** | **`Est. Input Cost Savings = 65.1%`** (với mức giảm giá 75% cho cached input tokens).

## 5. Reflection (Learning & Limitations)
- **Đạt được:** Chứng minh bằng số liệu lý do tại sao thứ tự ghép prompt quyết định tỷ lệ cache hit (`0%` vs `87.9%`).
- **Hạn chế:** `PromptCacheManager` hiện mô phỏng chính xác cơ chế exact-prefix match ở local; khi gọi API thật (Gemini Context Caching / OpenAI), cần đối chiếu thêm với trường `LLMResponse.usage.cached_tokens` thực tế từ provider.

## 6. Bug Fixes & Upgrade Roadmap
- **Lỗi đã sửa:** Bỏ đoạn nhân bản `core_policy * 12` trong `scripts/eval_caching.py` và ghi rõ số liệu hiện tại (`86.8%` cached ratio, `9/10` hits, ước tính giảm `65.1%` input) là **mô phỏng exact-prefix local**.
- **Hướng nâng cấp:**
  - Chạy đo trực tiếp `LLMResponse.usage.cached_tokens` trên Gemini Context Caching / OpenAI để đối chiếu với số mô phỏng.
  - Theo dõi thêm tỷ lệ tiết kiệm TTFT (ms) thực tế trước và sau khi bật caching.
