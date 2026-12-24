"""Unit test cho Lớp 02 (PromptRegistry & bố cục Static-First Prefix)."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.core.prompts import PromptNotFoundError, PromptRegistry


@pytest.mark.unit
def test_registry_loads_default_corp_ops_prompt() -> None:
    registry = PromptRegistry()
    tpl = registry.get("corp_ops", version="1.0.0")

    assert tpl.name == "corp_ops"
    assert tpl.version == "1.0.0"
    assert "CorpOps Agent" in tpl.static_instructions


@pytest.mark.unit
def test_build_messages_keeps_system_prompt_strictly_static() -> None:
    """Đảm bảo ADR-05: phần động (role/context/question) không lọt vào system message."""
    registry = PromptRegistry()
    tpl = registry.get("corp_ops")

    messages = registry.build_messages(
        tpl,
        user_role="employee",
        context="Chính sách nghỉ phép năm: 12 ngày.",
        question="Tôi có bao nhiêu ngày phép?",
    )

    assert len(messages) == 2
    assert messages[0].role == "system"
    assert "employee" not in messages[0].content
    assert "12 ngày" not in messages[0].content
    assert "bao nhiêu ngày phép" not in messages[0].content

    assert messages[1].role == "user"
    assert "employee" in messages[1].content
    assert "12 ngày" in messages[1].content
    assert "Tôi có bao nhiêu ngày phép?" in messages[1].content


@pytest.mark.unit
def test_registry_raises_when_prompt_missing(tmp_path: Path) -> None:
    registry = PromptRegistry(prompts_dir=tmp_path)
    with pytest.raises(PromptNotFoundError):
        registry.get("nonexistent")


@pytest.mark.unit
def test_build_messages_validates_empty_question() -> None:
    registry = PromptRegistry()
    tpl = registry.get("corp_ops")
    with pytest.raises(ValueError, match="question"):
        registry.build_messages(tpl, user_role="employee", question="   ")
