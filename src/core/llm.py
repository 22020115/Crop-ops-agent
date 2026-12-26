"""
Lớp 01: Model API Wrapper (Unified LLM Client).

Công dụng:
- Đóng gói SDK gọi model theo chuẩn OpenAI-compatible (chạy được với OpenAI, Gemini, vLLM).
- Tách biệt code nghiệp vụ (RAG, Orchestrator) khỏi chi tiết SDK của từng nhà cung cấp.
- Chuẩn hóa đầu ra (`LLMResponse`, `TokenUsage` có sẵn `cached_tokens` cho Lớp 09).
- Phân loại lỗi rõ ràng để retry thông minh (chỉ retry lỗi mạng/429/5xx, fail-fast lỗi 400/401).
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Literal

from openai import APIConnectionError, APIStatusError, APITimeoutError, AsyncOpenAI
from pydantic import BaseModel, Field

from src.core.tracing import Tracer, get_current_tracer

logger = logging.getLogger(__name__)


# ==============================================================================
# PHẦN 1: CẤU TRÚC DỮ LIỆU VÀO / RA (DATA CONTRACTS CHO CÁC LỚP PHÍA TRÊN)
# ==============================================================================

class Message(BaseModel):
    """Một lượt hội thoại chuẩn hóa truyền vào LLM."""

    role: Literal["system", "user", "assistant", "tool"]
    content: str


class TokenUsage(BaseModel):
    """Thống kê token phục vụ Lớp 03 (Log/Trace) và Lớp 09 (Prompt Caching)."""

    prompt_tokens: int = 0
    completion_tokens: int = 0
    cached_tokens: int = 0  # Số token đầu vào trúng cache (giúp đo hiệu quả Caching)
    total_tokens: int = 0


class LLMResponse(BaseModel):
    """Kết quả trả về thống nhất từ ModelClient thay cho object thô của SDK."""

    content: str
    model: str
    finish_reason: str
    usage: TokenUsage = Field(default_factory=TokenUsage)
    latency_ms: float = 0.0


# ==============================================================================
# PHẦN 2: HỆ THỐNG PHÂN LOẠI LỖI (ERROR TAXONOMY)
# ==============================================================================

class LLMError(Exception):
    """Lớp lỗi gốc của tầng Model API."""


class LLMAuthError(LLMError):
    """Lỗi xác thực (401/403): Sai API key hoặc hết quyền -> Dừng ngay, không retry."""


class LLMInvalidRequestError(LLMError):
    """Lỗi đầu vào (400/404/422): Sai tên model hoặc prompt quá dài -> Dừng ngay, không retry."""


class LLMTransientError(LLMError):
    """Lỗi tạm thời (429 Rate Limit, Timeout, 5xx) sau khi đã thử lại hết số lần cho phép."""


class LLMTruncatedError(LLMError):
    """Output bị cắt cụt giữa chừng do chạm trần `max_tokens`."""


# ==============================================================================
# PHẦN 3: CLIENT WRAPPER CHÍNH
# ==============================================================================

class ModelClient:
    """Client bất đồng bộ thống nhất để gọi các LLM hỗ trợ chuẩn OpenAI-compatible."""

    def __init__(
        self,
        api_key: str,
        model: str,
        base_url: str | None = None,
        timeout_sec: float = 30.0,
        max_retries: int = 3,
        tracer: Tracer | None = None,
    ) -> None:
        if not api_key or not api_key.strip():
            raise ValueError("api_key không được để trống")
        if max_retries < 1:
            raise ValueError("max_retries phải >= 1")

        self.model = model
        self.max_retries = max_retries
        self._tracer = tracer
        # Tắt cơ chế retry mặc định của SDK (max_retries=0) để tự kiểm soát backoff & logging
        self._client = AsyncOpenAI(
            api_key=api_key,
            base_url=base_url,
            timeout=timeout_sec,
            max_retries=0,
        )

    async def generate(
        self,
        messages: list[Message],
        temperature: float = 0.2,
        max_tokens: int = 1024,
        response_format: dict[str, Any] | None = None,
    ) -> LLMResponse:
        """Gửi danh sách Message tới LLM, tự động đo latency, ghi trace và retry có chọn lọc."""
        active_tracer = self._tracer or get_current_tracer()
        if active_tracer is None:
            return await self._generate_with_retry(
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                response_format=response_format,
            )

        with active_tracer.start_span("llm.generate", model=self.model) as span:
            res = await self._generate_with_retry(
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                response_format=response_format,
            )
            span.attributes.update(
                {
                    "finish_reason": res.finish_reason,
                    "prompt_tokens": res.usage.prompt_tokens,
                    "completion_tokens": res.usage.completion_tokens,
                    "cached_tokens": res.usage.cached_tokens,
                    "total_tokens": res.usage.total_tokens,
                }
            )
            return res

    async def _generate_with_retry(
        self,
        messages: list[Message],
        temperature: float,
        max_tokens: int,
        response_format: dict[str, Any] | None,
    ) -> LLMResponse:
        loop = asyncio.get_running_loop()
        payload_messages = [{"role": m.role, "content": m.content} for m in messages]
        last_error: Exception | None = None

        for attempt in range(1, self.max_retries + 1):
            start = loop.time()
            try:
                kwargs: dict[str, Any] = {
                    "model": self.model,
                    "messages": payload_messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                }
                if response_format is not None:
                    kwargs["response_format"] = response_format

                raw = await self._client.chat.completions.create(**kwargs)
                latency_ms = round((loop.time() - start) * 1000, 2)
                return self._parse_response(raw, latency_ms)

            except (APITimeoutError, APIConnectionError) as exc:
                # Lỗi mạng / quá thời gian chờ -> lưu lại để retry
                last_error = exc
                logger.warning(
                    "Lỗi mạng tạm thời khi gọi LLM (lần %d/%d): %s",
                    attempt,
                    self.max_retries,
                    type(exc).__name__,
                )
            except APIStatusError as exc:
                # Phân loại theo HTTP status code để quyết định dừng hay thử lại
                if exc.status_code in (401, 403):
                    raise LLMAuthError(f"Xác thực thất bại ({exc.status_code})") from exc
                if exc.status_code in (400, 404, 422):
                    raise LLMInvalidRequestError(
                        f"Yêu cầu không hợp lệ ({exc.status_code}): {exc.message}"
                    ) from exc
                if exc.status_code == 429 or exc.status_code >= 500:
                    last_error = exc
                    logger.warning(
                        "LLM trả về mã lỗi tạm thời %d (lần %d/%d)",
                        exc.status_code,
                        attempt,
                        self.max_retries,
                    )
                else:
                    raise LLMError(f"Mã lỗi API không xác định: {exc.status_code}") from exc

            # Chờ tăng dần theo cấp số nhân (1s, 2s, 4s...) trước khi thử lại
            if attempt < self.max_retries:
                await asyncio.sleep(2 ** (attempt - 1))

        raise LLMTransientError(f"Gọi LLM thất bại sau {self.max_retries} lần thử") from last_error

    def _parse_response(self, raw: Any, latency_ms: float) -> LLMResponse:
        """Trích xuất nội dung, kiểm tra cắt cụt output và chuẩn hóa TokenUsage."""
        choice = raw.choices[0]
        finish_reason = choice.finish_reason or "unknown"
        content = choice.message.content or ""

        if finish_reason == "length":
            raise LLMTruncatedError("Output bị cắt ngang do chạm giới hạn max_tokens.")

        raw_usage = getattr(raw, "usage", None)
        cached = 0
        if raw_usage and getattr(raw_usage, "prompt_tokens_details", None):
            cached = getattr(raw_usage.prompt_tokens_details, "cached_tokens", 0) or 0

        usage = TokenUsage(
            prompt_tokens=getattr(raw_usage, "prompt_tokens", 0) if raw_usage else 0,
            completion_tokens=getattr(raw_usage, "completion_tokens", 0) if raw_usage else 0,
            cached_tokens=cached,
            total_tokens=getattr(raw_usage, "total_tokens", 0) if raw_usage else 0,
        )

        return LLMResponse(
            content=content,
            model=raw.model,
            finish_reason=finish_reason,
            usage=usage,
            latency_ms=latency_ms,
        )
