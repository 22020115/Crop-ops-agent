"""Unit test cho cấu hình Settings trong src/config.py."""

from __future__ import annotations

import pytest

from src.config import Settings


@pytest.mark.unit
def test_settings_from_env_supports_gemini_provider(monkeypatch: pytest.MonkeyPatch) -> None:
    """Khi khai báo MODEL_PROVIDER=gemini, tự động lấy GEMINI_API_KEY và base_url của Google."""
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.delenv("LLM_BASE_URL", raising=False)
    monkeypatch.delenv("LLM_MODEL", raising=False)
    monkeypatch.setenv("MODEL_PROVIDER", "gemini")
    monkeypatch.setenv("MODEL_NAME", "gemini-2.5-flash")
    monkeypatch.setenv("GEMINI_API_KEY", "AIza-fake-key")

    settings = Settings.from_env()

    assert settings.llm_api_key == "AIza-fake-key"
    assert settings.llm_model == "gemini-2.5-flash"
    assert settings.llm_base_url == "https://generativelanguage.googleapis.com/v1beta/openai/"


@pytest.mark.unit
def test_settings_from_env_supports_groq_provider(monkeypatch: pytest.MonkeyPatch) -> None:
    """Khi khai báo MODEL_PROVIDER=groq, tự động lấy GROQ_API_KEY và base_url của Groq."""
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.delenv("LLM_BASE_URL", raising=False)
    monkeypatch.delenv("LLM_MODEL", raising=False)
    monkeypatch.setenv("MODEL_PROVIDER", "groq")
    monkeypatch.setenv("MODEL_NAME", "llama-3.3-70b-versatile")
    monkeypatch.setenv("GROQ_API_KEY", "gsk-fake-key")

    settings = Settings.from_env()

    assert settings.llm_api_key == "gsk-fake-key"
    assert settings.llm_model == "llama-3.3-70b-versatile"
    assert settings.llm_base_url == "https://api.groq.com/openai/v1"
