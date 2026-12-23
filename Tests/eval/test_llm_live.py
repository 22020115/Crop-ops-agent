"""
Smoke Test kết nối API thật cho Lớp 01 (ModelClient).

Công dụng:
- Xác nhận API key trong `.env`, `base_url` và tên model hoạt động thực tế.
- Đánh dấu `@pytest.mark.integration` để tách riêng, chỉ chạy khi bạn muốn kiểm tra kết nối thật.
"""

from __future__ import annotations

import pytest

from src.config import Settings
from src.core.llm import Message, ModelClient


@pytest.mark.integration
async def test_live_model_api_smoke() -> None:
    """Gửi 1 prompt siêu ngắn tới API thật để kiểm tra kết nối và thống kê token."""
    try:
        settings = Settings.from_env()
    except ValueError as exc:
        # Tự động bỏ qua (skip) nếu máy chưa cấu hình file .env
        pytest.skip(str(exc))

    client = ModelClient(
        api_key=settings.llm_api_key,
        model=settings.llm_model,
        base_url=settings.llm_base_url,
        timeout_sec=settings.llm_timeout_sec,
        max_retries=settings.llm_max_retries,
    )

    res = await client.generate(
        messages=[Message(role="user", content="Chỉ trả lời đúng 1 từ: OK")],
        temperature=0.0,
        max_tokens=10,
    )

    assert "OK" in res.content.upper()
    assert res.usage.total_tokens > 0
    assert res.latency_ms > 0
