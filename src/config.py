"""
Cấu hình trung tâm (Centralized Configuration).

Công dụng:
- Đọc toàn bộ biến môi trường từ file `.env` tại thư mục gốc dự án.
- Hỗ trợ cả 2 kiểu khai báo:
  1) Trực tiếp: `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL`
  2) Theo nhà cung cấp (`MODEL_PROVIDER=gemini` hoặc `groq`): tự động ánh xạ `base_url`
     và đọc `GEMINI_API_KEY` / `GROQ_API_KEY` tương ứng.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# Xác định thư mục gốc dự án (D:\Crop_ops_agent) rồi nạp file .env nếu có
REPO_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(REPO_ROOT / ".env")

# Bảng ánh xạ endpoint OpenAI-compatible mặc định theo từng nhà cung cấp
PROVIDER_BASE_URLS: dict[str, str] = {
    "gemini": "https://generativelanguage.googleapis.com/v1beta/openai/",
    "groq": "https://api.groq.com/openai/v1",
}

PROVIDER_DEFAULT_MODELS: dict[str, str] = {
    "gemini": "gemini-3.5-flash-lite",
    "groq": "llama-3.3-70b-versatile",
}


@dataclass(frozen=True)
class Settings:
    """
    Cấu trúc lưu trữ cấu hình bất biến (frozen=True) cho toàn hệ thống.
    Không cho phép ghi đè thuộc tính trong lúc chạy để tránh lỗi ngầm.
    """

    llm_api_key: str
    llm_base_url: str | None
    llm_model: str
    llm_timeout_sec: float
    llm_max_retries: int
    trace_enabled: bool = True
    trace_log_content: bool = True
    trace_log_dir: Path = REPO_ROOT / "logs"

    @classmethod
    def from_env(cls) -> Settings:
        """Khởi tạo Settings từ biến môi trường; tự động suy ra base_url nếu dùng MODEL_PROVIDER."""
        provider = os.getenv("MODEL_PROVIDER", "").strip().lower()

        # Ưu tiên lấy LLM_API_KEY; nếu không có thì lấy theo MODEL_PROVIDER (GEMINI_API_KEY / GROQ_API_KEY)
        api_key = os.getenv("LLM_API_KEY", "").strip()
        if not api_key and provider == "gemini":
            api_key = os.getenv("GEMINI_API_KEY", "").strip()
        elif not api_key and provider == "groq":
            api_key = os.getenv("GROQ_API_KEY", "").strip()

        if not api_key:
            raise ValueError(
                "Thiếu API key. Hãy điền LLM_API_KEY hoặc GEMINI_API_KEY / GROQ_API_KEY trong file .env."
            )

        base_url = os.getenv("LLM_BASE_URL", "").strip() or PROVIDER_BASE_URLS.get(provider)
        model = (
            os.getenv("LLM_MODEL", "").strip()
            or os.getenv("MODEL_NAME", "").strip()
            or PROVIDER_DEFAULT_MODELS.get(provider, "gemini-2.5-flash")
        )
        timeout_sec = float(os.getenv("LLM_TIMEOUT_SEC", "30.0"))
        max_retries = int(os.getenv("LLM_MAX_RETRIES", "3"))
        trace_enabled = os.getenv("TRACE_ENABLED", "true").strip().lower() in ("1", "true", "yes")
        trace_log_content = os.getenv("TRACE_LOG_CONTENT", "true").strip().lower() in ("1", "true", "yes")
        trace_log_dir = Path(os.getenv("TRACE_LOG_DIR", str(REPO_ROOT / "logs")))

        return cls(
            llm_api_key=api_key,
            llm_base_url=base_url,
            llm_model=model,
            llm_timeout_sec=timeout_sec,
            llm_max_retries=max_retries,
            trace_enabled=trace_enabled,
            trace_log_content=trace_log_content,
            trace_log_dir=trace_log_dir,
        )
