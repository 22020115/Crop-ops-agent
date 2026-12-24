"""
Lớp 02: Versioned System Prompt Registry.

Công dụng:
- Tách System Prompt ra khỏi code nghiệp vụ (lưu trong `prompts/*.toml` có version).
- Hỗ trợ Git diff dễ dàng khi chỉnh sửa prompt và kiểm soát phiên bản (A/B test).
- Đảm bảo bố cục Static-First Prefix (ADR-05):
  * Message `system` CHỈ chứa phần tĩnh (`static_instructions`) để tối ưu Prompt Caching (Lớp 09).
  * Message `user` chứa toàn bộ phần động (`user_role`, `context`, `question`).
"""

from __future__ import annotations

import tomllib
from pathlib import Path

from pydantic import BaseModel, Field

from src.config import REPO_ROOT
from src.core.llm import Message

DEFAULT_PROMPTS_DIR = REPO_ROOT / "prompts"


class PromptNotFoundError(KeyError):
    """Không tìm thấy prompt template theo tên/phiên bản yêu cầu."""


class PromptTemplate(BaseModel):
    """Cấu trúc một phiên bản System Prompt đã được validate."""

    name: str
    version: str
    description: str = ""
    static_instructions: str = Field(min_length=1)
    dynamic_template: str = Field(min_length=1)


class PromptRegistry:
    """Nạp và quản lý các file prompt `.toml` theo `(name, version)`."""

    def __init__(self, prompts_dir: Path = DEFAULT_PROMPTS_DIR) -> None:
        self.prompts_dir = prompts_dir
        self._templates: dict[tuple[str, str], PromptTemplate] = {}
        self._load_all()

    def _load_all(self) -> None:
        if not self.prompts_dir.exists():
            return

        for path in sorted(self.prompts_dir.glob("*.toml")):
            with path.open("rb") as f:
                data = tomllib.load(f)
            template = PromptTemplate.model_validate(data)
            self._templates[(template.name, template.version)] = template

    def get(self, name: str, version: str | None = None) -> PromptTemplate:
        """Lấy prompt theo `name` và `version` (nếu bỏ trống version thì lấy bản mới nhất)."""
        if version is not None:
            key = (name, version)
            if key not in self._templates:
                raise PromptNotFoundError(f"Không tìm thấy prompt '{name}' phiên bản '{version}'.")
            return self._templates[key]

        matches = [tpl for (n, _), tpl in self._templates.items() if n == name]
        if not matches:
            raise PromptNotFoundError(f"Không tìm thấy prompt '{name}'.")
        return max(matches, key=lambda t: t.version)

    def build_messages(
        self,
        template: PromptTemplate,
        *,
        user_role: str,
        question: str,
        context: str = "",
    ) -> list[Message]:
        """Ghép danh sách `Message` theo chuẩn ADR-05 (phần tĩnh lên đầu, phần động ở cuối)."""
        cleaned_question = question.strip()
        if not cleaned_question:
            raise ValueError("question không được để trống")

        cleaned_role = user_role.strip()
        if not cleaned_role:
            raise ValueError("user_role không được để trống")

        user_content = template.dynamic_template.format(
            user_role=cleaned_role,
            context=context.strip() or "(Không có tài liệu liên quan)",
            question=cleaned_question,
        ).strip()

        return [
            Message(role="system", content=template.static_instructions.strip()),
            Message(role="user", content=user_content),
        ]
