"""
Lớp 03: Log · Trace (Local-First Observability).

Công dụng:
- Theo dõi trọn vẹn vòng đời request qua `trace_id` và các `span` con (`rag`, `llm`, `guardrail`, `mcp`).
- Truyền `trace_id` & `parent_span_id` tự động qua `contextvars.ContextVar` (an toàn cho async/await).
- Lưu trữ local-first qua `JsonlTraceExporter` và `SqliteTraceExporter` (dễ nâng cấp lên Langfuse/OTel).
- Bảo vệ dữ liệu nhạy cảm: hỗ trợ tắt hoặc cắt gọn nội dung preview qua `preview_text()`.
"""

from __future__ import annotations

import json
import sqlite3
import time
import uuid
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator, Literal, Protocol

from pydantic import BaseModel, Field

_current_trace_id: ContextVar[str | None] = ContextVar("corp_ops_trace_id", default=None)
_current_span_id: ContextVar[str | None] = ContextVar("corp_ops_span_id", default=None)
_current_tracer: ContextVar[Tracer | None] = ContextVar("corp_ops_tracer", default=None)


def get_current_trace_id() -> str | None:
    """Lấy `trace_id` đang hoạt động trong coroutine/context hiện tại."""
    return _current_trace_id.get()


def get_current_span_id() -> str | None:
    """Lấy `span_id` đang hoạt động trong coroutine/context hiện tại."""
    return _current_span_id.get()


def get_current_tracer() -> Tracer | None:
    """Lấy `Tracer` đang gắn với context hiện tại (nếu có)."""
    return _current_tracer.get()


def preview_text(text: str, *, enabled: bool = True, max_chars: int = 500) -> str | None:
    """Cắt gọn nội dung prompt/response trước khi ghi trace để tránh phình log và lộ dữ liệu."""
    if not enabled:
        return None
    cleaned = text.strip()
    if len(cleaned) <= max_chars:
        return cleaned
    return f"{cleaned[:max_chars]}... [truncated {len(cleaned) - max_chars} chars]"


class SpanRecord(BaseModel):
    """Bản ghi một bước xử lý (span) thuộc về một `trace_id`."""

    trace_id: str
    span_id: str
    parent_span_id: str | None = None
    name: str
    start_time_utc: str
    latency_ms: float = 0.0
    status: Literal["ok", "error"] = "ok"
    error_type: str | None = None
    attributes: dict[str, Any] = Field(default_factory=dict)


class TraceExporter(Protocol):
    """Interface xuất bản ghi span; dễ thay bằng Langfuse/OpenTelemetry ở Chặng 4."""

    def export(self, span: SpanRecord) -> None: ...


class JsonlTraceExporter:
    """Ghi nối tiếp mỗi `SpanRecord` thành 1 dòng JSON trong file `.jsonl`."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def export(self, span: SpanRecord) -> None:
        with self.path.open("a", encoding="utf-8") as f:
            f.write(span.model_dump_json() + "\n")


class SqliteTraceExporter:
    """Lưu `SpanRecord` vào SQLite để truy vấn thống kê latency, token và cache hit."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _init_schema(self) -> None:
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS traces (
                    span_id TEXT PRIMARY KEY,
                    trace_id TEXT NOT NULL,
                    parent_span_id TEXT,
                    name TEXT NOT NULL,
                    start_time_utc TEXT NOT NULL,
                    latency_ms REAL NOT NULL,
                    status TEXT NOT NULL,
                    error_type TEXT,
                    attributes_json TEXT NOT NULL
                )
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_traces_trace_id ON traces(trace_id)")
            conn.commit()
        finally:
            conn.close()

    def export(self, span: SpanRecord) -> None:
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute(
                """
                INSERT INTO traces (
                    span_id, trace_id, parent_span_id, name,
                    start_time_utc, latency_ms, status, error_type, attributes_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    span.span_id,
                    span.trace_id,
                    span.parent_span_id,
                    span.name,
                    span.start_time_utc,
                    span.latency_ms,
                    span.status,
                    span.error_type,
                    json.dumps(span.attributes, ensure_ascii=False),
                ),
            )
            conn.commit()
        finally:
            conn.close()


class MultiTraceExporter:
    """Phát cùng lúc một span tới nhiều exporter (ví dụ: JSONL + SQLite)."""

    def __init__(self, exporters: list[TraceExporter]) -> None:
        self.exporters = exporters

    def export(self, span: SpanRecord) -> None:
        for exporter in self.exporters:
            exporter.export(span)


class Tracer:
    """Quản lý trace & span dùng `contextvars`, hoạt động an toàn cả trong sync lẫn async."""

    def __init__(self, exporter: TraceExporter, *, enabled: bool = True) -> None:
        self.exporter = exporter
        self.enabled = enabled

    @contextmanager
    def start_trace(self, name: str, **attributes: Any) -> Iterator[SpanRecord]:
        """Mở một root trace mới (sinh `trace_id` mới) và gắn `Tracer` vào context."""
        trace_id = uuid.uuid4().hex
        tok_trace = _current_trace_id.set(trace_id)
        tok_span = _current_span_id.set(None)
        tok_tracer = _current_tracer.set(self)
        try:
            with self.start_span(name, **attributes) as root_span:
                yield root_span
        finally:
            _current_tracer.reset(tok_tracer)
            _current_span_id.reset(tok_span)
            _current_trace_id.reset(tok_trace)

    @contextmanager
    def start_span(self, name: str, **attributes: Any) -> Iterator[SpanRecord]:
        """Mở một span con kế thừa `trace_id` và `parent_span_id` từ context hiện tại."""
        trace_id = _current_trace_id.get() or uuid.uuid4().hex
        parent_span_id = _current_span_id.get()
        span_id = uuid.uuid4().hex[:16]

        record = SpanRecord(
            trace_id=trace_id,
            span_id=span_id,
            parent_span_id=parent_span_id,
            name=name,
            start_time_utc=datetime.now(timezone.utc).isoformat(),
            attributes=dict(attributes),
        )

        tok_trace = _current_trace_id.set(trace_id)
        tok_span = _current_span_id.set(span_id)
        start = time.perf_counter()
        try:
            yield record
        except Exception as exc:
            record.status = "error"
            record.error_type = type(exc).__name__
            raise
        finally:
            record.latency_ms = round((time.perf_counter() - start) * 1000, 2)
            _current_span_id.reset(tok_span)
            _current_trace_id.reset(tok_trace)
            if self.enabled:
                self.exporter.export(record)
