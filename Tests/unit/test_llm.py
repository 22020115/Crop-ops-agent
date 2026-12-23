"""
Unit Test Offline cho Lớp 01 (ModelClient).

Công dụng:
- Kiểm tra toàn bộ logic xử lý lỗi, retry, parse token của `ModelClient` mà KHÔNG cần gọi API thật
  (chạy nhanh, không tốn tiền token, chạy được trong CI/CD offline).
"""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx2 as httpx
import pytest
from openai import APIStatusError, APITimeoutError

from src.core.llm import (
    LLMAuthError,
    LLMInvalidRequestError,
    LLMTransientError,
    LLMTruncatedError,
    Message,
    ModelClient,
)


# ==============================================================================
# HÀM HỖ TRỢ TẠO DỮ LIỆU GIẢ LẬP (MOCK HELPERS)
# ==============================================================================

def _make_completion(
    content: str = "OK",
    finish_reason: str = "stop",
    prompt_tokens: int = 100,
    completion_tokens: int = 10,
    cached_tokens: int = 80,
) -> SimpleNamespace:
    """Tạo object phản hồi giả lập có cấu trúc giống hệt OpenAI ChatCompletion."""
    return SimpleNamespace(
        model="gemini-2.5-flash",
        choices=[
            SimpleNamespace(
                finish_reason=finish_reason,
                message=SimpleNamespace(content=content),
            )
        ],
        usage=SimpleNamespace(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
            prompt_tokens_details=SimpleNamespace(cached_tokens=cached_tokens),
        ),
    )


def _make_status_error(status_code: int, message: str = "error") -> APIStatusError:
    """Tạo ngoại lệ APIStatusError thật kèm mã HTTP status để test nhánh xử lý lỗi."""
    req = httpx.Request("POST", "https://api.example.com/v1/chat/completions")
    resp = httpx.Response(status_code=status_code, request=req)
    return APIStatusError(message=message, response=resp, body=None)


# ==============================================================================
# CÁC KỊCH BẢN KIỂM THỬ (TEST CASES)
# ==============================================================================

@pytest.mark.unit
async def test_generate_happy_path_parses_usage_and_cached_tokens() -> None:
    """Kiểm tra luồng thành công: parse đúng nội dung, cached_tokens và tổng token."""
    client = ModelClient(api_key="test-key", model="gemini-2.5-flash")
    client._client.chat.completions.create = AsyncMock(
        return_value=_make_completion(content="Hello", cached_tokens=80)
    )

    res = await client.generate([Message(role="user", content="Hi")])

    assert res.content == "Hello"
    assert res.finish_reason == "stop"
    assert res.usage.cached_tokens == 80
    assert res.usage.total_tokens == 110
    assert res.latency_ms >= 0.0


@pytest.mark.unit
async def test_generate_retries_on_429_then_succeeds(monkeypatch: pytest.MonkeyPatch) -> None:
    """Kiểm tra cơ chế retry: lần 1 bị 429 (Rate Limit), lần 2 tự phục hồi thành công."""
    # Thay asyncio.sleep bằng mock để test chạy tức thì không phải đợi thật
    monkeypatch.setattr(asyncio, "sleep", AsyncMock())
    client = ModelClient(api_key="test-key", model="gemini-2.5-flash", max_retries=3)
    mock_create = AsyncMock(
        side_effect=[
            _make_status_error(429, "rate limited"),
            _make_completion(content="Recovered"),
        ]
    )
    client._client.chat.completions.create = mock_create

    res = await client.generate([Message(role="user", content="Hi")])

    assert res.content == "Recovered"
    assert mock_create.call_count == 2


@pytest.mark.unit
async def test_generate_raises_transient_error_when_retries_exhausted(monkeypatch: pytest.MonkeyPatch) -> None:
    """Kiểm tra khi quá thời gian chờ (Timeout) cả 3 lần thì phải ném LLMTransientError."""
    monkeypatch.setattr(asyncio, "sleep", AsyncMock())
    req = httpx.Request("POST", "https://api.example.com/v1/chat/completions")
    client = ModelClient(api_key="test-key", model="gemini-2.5-flash", max_retries=3)
    mock_create = AsyncMock(side_effect=APITimeoutError(request=req))
    client._client.chat.completions.create = mock_create

    with pytest.raises(LLMTransientError):
        await client.generate([Message(role="user", content="Hi")])

    assert mock_create.call_count == 3


@pytest.mark.unit
@pytest.mark.parametrize(
    ("status_code", "expected_exc"),
    [
        (401, LLMAuthError),
        (403, LLMAuthError),
        (400, LLMInvalidRequestError),
    ],
)
async def test_generate_fails_fast_without_retry_on_client_errors(
    status_code: int,
    expected_exc: type[Exception],
) -> None:
    """Kiểm tra fail-fast: lỗi 401/403/400 chỉ gọi đúng 1 lần, tuyệt đối không retry."""
    client = ModelClient(api_key="test-key", model="gemini-2.5-flash", max_retries=3)
    mock_create = AsyncMock(side_effect=_make_status_error(status_code))
    client._client.chat.completions.create = mock_create

    with pytest.raises(expected_exc):
        await client.generate([Message(role="user", content="Hi")])

    assert mock_create.call_count == 1


@pytest.mark.unit
async def test_generate_raises_truncated_error_on_length_finish_reason() -> None:
    """Kiểm tra phát hiện output bị cắt ngang do chạm giới hạn max_tokens."""
    client = ModelClient(api_key="test-key", model="gemini-2.5-flash")
    client._client.chat.completions.create = AsyncMock(
        return_value=_make_completion(content="Cut off...", finish_reason="length")
    )

    with pytest.raises(LLMTruncatedError):
        await client.generate([Message(role="user", content="Long output")])
