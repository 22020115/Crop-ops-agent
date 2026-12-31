"""
Lớp 09: Prompt Caching (Static-Prefix / Dynamic-Suffix & Cache Telemetry).

Công dụng:
- Tách bạch khối tĩnh (System Prompt + Tool Definitions + Core Policy) lên đầu prefix
  và đẩy khối động (User Role, RAG Chunks, History, Query) xuống cuối suffix (ADR-05).
- Theo dõi `Exact Prefix Match` (`cache_hit` vs `cache_miss`), `cached_tokens`,
  `cache_creation_tokens` và ước lượng % chi phí tiết kiệm.
- Phát span `"cache.lookup"` sang Lớp 03 (`Tracer`).
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

from pydantic import BaseModel

from src.core.tracing import get_current_tracer


def estimate_tokens(text: str) -> int:
    """Ước lượng số token (~4 ký tự/token) phục vụ đo lường cục bộ nhất quán."""
    cleaned = text.strip()
    if not cleaned:
        return 0
    return max(1, (len(cleaned) + 3) // 4)


class CacheLookupResult(BaseModel):
    """Kết quả tra cứu Prefix Cache cho một lượt gọi LLM."""

    cache_hit: bool
    prefix_hash: str
    prefix_tokens: int
    suffix_tokens: int
    total_prompt_tokens: int
    cached_tokens: int
    cache_creation_tokens: int
    estimated_cost_savings_pct: float


class PromptCacheManager:
    """Quản lý và theo dõi hiệu quả Exact-Prefix Prompt Caching."""

    def __init__(self, *, cached_token_discount: float = 0.75) -> None:
        self.cached_token_discount = cached_token_discount
        self._seen_prefixes: set[str] = set()

    @staticmethod
    def build_static_prefix(
        system_instructions: str,
        tools: list[dict[str, Any]] | None = None,
        core_policy: str = "",
    ) -> str:
        """Ghép phần tĩnh cố định lên đầu prompt để tối đa hóa tỷ lệ trùng khớp prefix."""
        parts = [system_instructions.strip()]
        if tools:
            parts.append("[TOOLS_SCHEMA]\n" + json.dumps(tools, ensure_ascii=False, sort_keys=True))
        if core_policy.strip():
            parts.append("[CORE_POLICY]\n" + core_policy.strip())
        return "\n\n".join(parts)

    def prepare(self, *, static_prefix: str, dynamic_suffix: str) -> tuple[str, CacheLookupResult]:
        """Kiểm tra prefix cache, ghép prompt hoàn chỉnh và phát span `"cache.lookup"`."""
        tracer = get_current_tracer()
        if tracer is None:
            return self._prepare_impl(static_prefix=static_prefix, dynamic_suffix=dynamic_suffix)

        with tracer.start_span("cache.lookup") as span:
            full_prompt, res = self._prepare_impl(static_prefix=static_prefix, dynamic_suffix=dynamic_suffix)
            span.attributes.update(
                {
                    "cache_hit": res.cache_hit,
                    "prefix_hash": res.prefix_hash,
                    "cached_tokens": res.cached_tokens,
                    "cache_creation_tokens": res.cache_creation_tokens,
                    "total_prompt_tokens": res.total_prompt_tokens,
                }
            )
            return full_prompt, res

    def _prepare_impl(self, *, static_prefix: str, dynamic_suffix: str) -> tuple[str, CacheLookupResult]:
        prefix_hash = hashlib.sha256(static_prefix.encode("utf-8")).hexdigest()[:16]
        prefix_tokens = estimate_tokens(static_prefix)
        suffix_tokens = estimate_tokens(dynamic_suffix)
        total_tokens = prefix_tokens + suffix_tokens

        is_hit = prefix_hash in self._seen_prefixes
        if is_hit:
            cached_tokens = prefix_tokens
            cache_creation_tokens = 0
        else:
            self._seen_prefixes.add(prefix_hash)
            cached_tokens = 0
            cache_creation_tokens = prefix_tokens

        savings_pct = (
            round((cached_tokens * self.cached_token_discount / total_tokens) * 100, 2)
            if total_tokens > 0
            else 0.0
        )

        result = CacheLookupResult(
            cache_hit=is_hit,
            prefix_hash=prefix_hash,
            prefix_tokens=prefix_tokens,
            suffix_tokens=suffix_tokens,
            total_prompt_tokens=total_tokens,
            cached_tokens=cached_tokens,
            cache_creation_tokens=cache_creation_tokens,
            estimated_cost_savings_pct=savings_pct,
        )
        full_prompt = f"{static_prefix}\n\n{dynamic_suffix}".strip()
        return full_prompt, result
