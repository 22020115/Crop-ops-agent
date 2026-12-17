# Evaluation & Benchmark Tests (`tests/eval/`)

Thư mục này chứa các bài benchmark chạy với model API thật (đánh dấu `@pytest.mark.integration`):
- Đo `Context Recall` và `Faithfulness` trên `eval/rag_qa.jsonl`.
- Đo `cached_tokens / prompt_tokens` và `latency_ms` cho lớp `09 Prompt Caching`.

Chạy bằng lệnh: `pytest -m integration`
