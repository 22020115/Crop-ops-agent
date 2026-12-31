# Evaluation & Integration Tests (`Tests/eval/`)

> Tổng hợp kiến trúc & bảng kết quả chính nằm tại [README.md](../../README.md).

Thư mục này chứa các test/benchmark **gọi API thật** (đánh dấu `@pytest.mark.integration`, tách khỏi CI offline):
- `test_llm_live.py`: Smoke test xác nhận API key, `base_url` và model trong `.env` hoạt động đúng.
- Script tổng hợp chạy live cho Features `01`–`05`: `python -m scripts.eval_live_suite` (đo latency/token thật, so sánh có vs không System Prompt, không RAG vs có RAG, tool call accuracy và trace spans).

Chạy: `pytest -m integration`
