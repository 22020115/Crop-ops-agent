# Feature 01 — Model API (`feature/01-model-api`)

## 1. Problem
Cần một tầng giao tiếp LLM thống nhất để phần code nghiệp vụ (RAG, Orchestrator) không phụ thuộc trực tiếp vào SDK của một nhà cung cấp duy nhất, đồng thời xử lý an toàn timeout, rate limit (429) và lỗi xác thực.

## 2. Decision
- Dùng `AsyncOpenAI` theo chuẩn OpenAI-compatible (**ADR-01**) để dễ đổi qua lại giữa Gemini, Groq, OpenAI hoặc vLLM.
- Tắt retry mặc định của SDK (`max_retries=0`) để tự phân loại lỗi: **fail-fast** với `400/401/403/404/422` và **exponential backoff** với `429/5xx/Timeout`.
- Chuẩn hóa `TokenUsage` có sẵn `cached_tokens` để dùng ở Lớp 09.

## 3. Implementation
- `src/config.py`: `Settings.from_env()` đọc `.env` và ánh xạ `MODEL_PROVIDER`.
- `src/core/llm.py`: `ModelClient`, `Message`, `TokenUsage`, `LLMResponse`, hệ thống ngoại lệ (`LLMAuthError`, `LLMInvalidRequestError`, `LLMTransientError`, `LLMTruncatedError`).
- `Tests/unit/test_config.py`, `Tests/unit/test_llm.py`, `Tests/eval/test_llm_live.py`.

## 4. Evidence
- `pytest -m unit`: `test_config.py` (2 passed) và `test_llm.py` (5 passed — kiểm tra happy path, retry 429, exhaustion timeout, fail-fast 401/403/400, truncated `length`).
- Hỗ trợ smoke test thật qua `Tests/eval/test_llm_live.py` (`@pytest.mark.integration`).

## 5. Reflection (Learning & Limitations)
- **Đạt được:** Hiểu rõ cơ chế retry có chọn lọc, đo `latency_ms` và tách biệt data contract khỏi raw SDK.
- **Hạn chế:** Hiện tại mới hỗ trợ `generate()` dạng non-streaming; chưa hỗ trợ streaming SSE token-by-token.

## 6. Bug Fixes & Upgrade Roadmap
- **Đã hoàn thiện:** Gắn hook span `"llm.generate"` từ Lớp 03 và sẵn script đo thật `scripts/eval_live_suite.py`.
- **Hướng nâng cấp:**
  - Hỗ trợ streaming SSE token-by-token để giảm TTFT cho UI.
  - Thêm fallback model tự động (ví dụ: Gemini timeout → chuyển Groq).
  - Chạy `scripts/eval_live_suite.py` để lưu bảng so sánh latency & token thật giữa các provider.
