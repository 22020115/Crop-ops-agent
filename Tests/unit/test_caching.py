"""Unit test cho Lớp 09 (Prompt Caching: Static-First Hit vs Dynamic-First Miss)."""

from __future__ import annotations

import pytest

from src.core.caching import PromptCacheManager
from src.core.tracing import SpanRecord, Tracer


class _MemExporter:
    def __init__(self) -> None:
        self.spans: list[SpanRecord] = []

    def export(self, span: SpanRecord) -> None:
        self.spans.append(span)


@pytest.mark.unit
def test_static_prefix_misses_first_then_hits_subsequent_calls() -> None:
    cm = PromptCacheManager()
    prefix = cm.build_static_prefix("System instructions " * 50, [{"name": "search_handbook"}])

    _, r1 = cm.prepare(static_prefix=prefix, dynamic_suffix="Question 1")
    _, r2 = cm.prepare(static_prefix=prefix, dynamic_suffix="Question 2")

    assert r1.cache_hit is False
    assert r1.cache_creation_tokens == r1.prefix_tokens
    assert r1.cached_tokens == 0

    assert r2.cache_hit is True
    assert r2.cached_tokens == r2.prefix_tokens
    assert r2.cache_creation_tokens == 0
    assert r2.estimated_cost_savings_pct > 50.0


@pytest.mark.unit
def test_dynamic_first_antipattern_causes_zero_cache_hits() -> None:
    cm = PromptCacheManager()
    static_body = "System instructions " * 50

    hits = 0
    for i in range(5):
        broken_prefix = f"timestamp=2026-12-31T00:00:0{i}Z\n{static_body}"
        _, res = cm.prepare(static_prefix=broken_prefix, dynamic_suffix=f"Q{i}")
        if res.cache_hit:
            hits += 1

    assert hits == 0


@pytest.mark.unit
def test_prompt_cache_manager_emits_tracing_span() -> None:
    exporter = _MemExporter()
    tracer = Tracer(exporter)
    cm = PromptCacheManager()

    with tracer.start_trace("cache_test"):
        cm.prepare(static_prefix="Static", dynamic_suffix="Dynamic")

    spans = [s for s in exporter.spans if s.name == "cache.lookup"]
    assert len(spans) == 1
    assert spans[0].attributes["cache_hit"] is False
