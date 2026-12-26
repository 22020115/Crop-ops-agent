"""Unit test cho Lớp 03 (Tracing, ContextVar isolation, Exporters & ModelClient hook)."""

from __future__ import annotations

import asyncio
import json
import sqlite3
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from src.core.llm import Message, ModelClient
from src.core.tracing import (
    JsonlTraceExporter,
    MultiTraceExporter,
    SpanRecord,
    SqliteTraceExporter,
    Tracer,
    get_current_trace_id,
    preview_text,
)


class _MemoryExporter:
    def __init__(self) -> None:
        self.spans: list[SpanRecord] = []

    def export(self, span: SpanRecord) -> None:
        self.spans.append(span)


@pytest.mark.unit
async def test_contextvar_isolates_trace_ids_across_concurrent_tasks() -> None:
    exporter = _MemoryExporter()
    tracer = Tracer(exporter)

    async def _worker(user_label: str) -> str:
        with tracer.start_trace("request", user=user_label) as root:
            await asyncio.sleep(0.01)
            with tracer.start_span("child") as child:
                assert child.trace_id == root.trace_id
                assert child.parent_span_id == root.span_id
                assert get_current_trace_id() == root.trace_id
            return root.trace_id

    tid_a, tid_b = await asyncio.gather(_worker("emp_1"), _worker("hr_1"))
    assert tid_a != tid_b
    assert get_current_trace_id() is None
    assert len(exporter.spans) == 4


@pytest.mark.unit
def test_start_span_records_error_status_and_reraises() -> None:
    exporter = _MemoryExporter()
    tracer = Tracer(exporter)

    with pytest.raises(RuntimeError, match="boom"):
        with tracer.start_trace("failing_op"):
            raise RuntimeError("boom")

    assert len(exporter.spans) == 1
    span = exporter.spans[0]
    assert span.status == "error"
    assert span.error_type == "RuntimeError"
    assert span.latency_ms >= 0.0


@pytest.mark.unit
def test_jsonl_and_sqlite_exporters_persist_spans(tmp_path: Path) -> None:
    jsonl_path = tmp_path / "traces.jsonl"
    db_path = tmp_path / "traces.db"
    tracer = Tracer(MultiTraceExporter([JsonlTraceExporter(jsonl_path), SqliteTraceExporter(db_path)]))

    with tracer.start_trace("rag.query", role="employee") as root:
        with tracer.start_span("rag.retrieve", top_k=5):
            pass

    lines = [json.loads(line) for line in jsonl_path.read_text(encoding="utf-8").splitlines()]
    assert len(lines) == 2
    assert {row["trace_id"] for row in lines} == {root.trace_id}

    conn = sqlite3.connect(db_path)
    try:
        rows = conn.execute("SELECT name, status FROM traces WHERE trace_id = ?", (root.trace_id,)).fetchall()
        assert len(rows) == 2
        assert all(status == "ok" for _, status in rows)
    finally:
        conn.close()


@pytest.mark.unit
def test_preview_text_respects_enabled_flag_and_max_chars() -> None:
    assert preview_text("secret prompt", enabled=False) is None
    short = preview_text("hello", enabled=True, max_chars=10)
    assert short == "hello"
    long_text = preview_text("a" * 20, enabled=True, max_chars=5)
    assert long_text is not None and long_text.startswith("aaaaa...")


@pytest.mark.unit
async def test_model_client_emits_llm_generate_span_inside_trace() -> None:
    exporter = _MemoryExporter()
    tracer = Tracer(exporter)
    client = ModelClient(api_key="test-key", model="gemini-2.5-flash")
    client._client.chat.completions.create = AsyncMock(
        return_value=SimpleNamespace(
            model="gemini-2.5-flash",
            choices=[SimpleNamespace(finish_reason="stop", message=SimpleNamespace(content="OK"))],
            usage=SimpleNamespace(
                prompt_tokens=120,
                completion_tokens=15,
                total_tokens=135,
                prompt_tokens_details=SimpleNamespace(cached_tokens=90),
            ),
        )
    )

    with tracer.start_trace("chat"):
        res = await client.generate([Message(role="user", content="Hi")])

    assert res.content == "OK"
    llm_spans = [s for s in exporter.spans if s.name == "llm.generate"]
    assert len(llm_spans) == 1
    assert llm_spans[0].attributes["cached_tokens"] == 90
    assert llm_spans[0].attributes["prompt_tokens"] == 120
