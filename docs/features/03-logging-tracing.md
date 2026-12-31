# Feature 03 — Log & Trace (`feature/03-logging-tracing`)

## 1. Problem
Khi AI Agent trả lời sai hoặc chậm, không thể biết lỗi nằm ở bước truy xuất tài liệu, bước gọi tool hay bước gọi LLM nếu thiếu `trace_id` xuyên suốt và thống kê latency/token từng bước.

## 2. Decision
- Lưu trữ **Local-first** qua `TraceExporter` (`JsonlTraceExporter` + `SqliteTraceExporter`) để không cần dựng Docker nặng lúc dev, nhưng dễ gắn Langfuse/OTel ở Chặng 4 (**ADR-07**).
- Dùng `contextvars.ContextVar` để tự động kế thừa `trace_id` qua `async/await` mà không làm rối signature hàm.
- Cắt gọn nội dung `preview_text()` và hỗ trợ tắt log nội dung qua `TRACE_LOG_CONTENT`.

## 3. Implementation
- `src/core/tracing.py`: `Tracer`, `SpanRecord`, `JsonlTraceExporter`, `SqliteTraceExporter`, `MultiTraceExporter`.
- `src/core/llm.py` & `src/config.py`: Hook span `"llm.generate"` tự động ghi nhận `prompt_tokens`, `completion_tokens`, `cached_tokens`, `finish_reason`.
- `Tests/unit/test_tracing.py`.

## 4. Evidence
- `pytest -m unit`: `test_tracing.py` (5 passed — cô lập `ContextVar` khi chạy `asyncio.gather`, ghi nhận exception `status="error"`, lưu & đọc lại từ JSONL/SQLite, `ModelClient` tự phát span).

## 5. Reflection (Learning & Limitations)
- **Đạt được:** Nắm vững cách dựng distributed tracing gọn nhẹ trong Python async và gắn observability vào LLM client.
- **Hạn chế:** Chưa có giao diện web UI xem trace trực quan như Langfuse (hiện xem qua file `.jsonl` hoặc truy vấn SQLite).

## 6. Bug Fixes & Upgrade Roadmap
- **Đã hoàn thiện:** Toàn bộ các lớp `01`, `04`, `05`, `06`, `07`, `08`, `09`, `10` đều phát span thống nhất qua `contextvars.ContextVar` và hiển thị trực tiếp trên **Demo UI** (`scripts/demo_ui.py`).
- **Hướng nâng cấp:**
  - Viết `LangfuseExporter` hoặc `OpenTelemetryExporter` cắm vào `TraceExporter` (không cần sửa code nghiệp vụ).
  - Bổ sung dashboard thống kê p50/p95 latency và tổng chi phí token từ `traces.db`.
