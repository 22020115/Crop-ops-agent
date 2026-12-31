"""
Bộ tách tài liệu Markdown theo Heading (Heading-Aware Chunker).

Công dụng:
- Loại bỏ YAML frontmatter nhiễu ở đầu file GitLab Handbook.
- Tách theo tiêu đề (`#`, `##`, `###`) trước rồi mới chia nhỏ theo `max_words` (~450-500 tokens),
  giữ nguyên ngữ cảnh từng mục nghiệp vụ (ADR-02).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from pydantic import BaseModel, Field

_FRONTMATTER_RE = re.compile(r"\A---\s*\n.*?\n---\s*\n", re.DOTALL)
_HEADING_RE = re.compile(r"^(#{1,4})\s+(.+?)\s*$")


class DocumentChunk(BaseModel):
    """Một đoạn tri thức sau khi tách, gắn kèm metadata phân quyền `acl_roles`."""

    chunk_id: str
    doc_id: str
    section: str
    text: str
    acl_roles: list[str] = Field(default_factory=list)
    source_path: str = ""


def strip_frontmatter(markdown: str) -> str:
    """Xóa block YAML frontmatter ở đầu file Markdown nếu có."""
    return _FRONTMATTER_RE.sub("", markdown, count=1).strip()


def chunk_markdown(
    markdown: str,
    *,
    doc_id: str,
    acl_roles: list[str],
    source_path: str = "",
    max_words: int = 350,
    overlap_words: int = 50,
) -> list[DocumentChunk]:
    """Tách văn bản Markdown theo heading trước, sau đó trượt cửa sổ từ nếu section quá dài."""
    if max_words <= overlap_words:
        raise ValueError("max_words phải lớn hơn overlap_words")

    cleaned = strip_frontmatter(markdown)
    if not cleaned:
        return []

    sections: list[tuple[str, list[str]]] = []
    current_section = "Overview"
    current_lines: list[str] = []

    for line in cleaned.splitlines():
        match = _HEADING_RE.match(line)
        if match:
            if current_lines:
                sections.append((current_section, current_lines))
                current_lines = []
            current_section = match.group(2).strip()
        else:
            current_lines.append(line)

    if current_lines:
        sections.append((current_section, current_lines))

    chunks: list[DocumentChunk] = []
    step = max_words - overlap_words

    for sec_idx, (section_title, lines) in enumerate(sections):
        body = "\n".join(lines).strip()
        if not body:
            continue

        words = body.split()
        if len(words) <= max_words:
            chunks.append(
                DocumentChunk(
                    chunk_id=f"{doc_id}__s{sec_idx}_0",
                    doc_id=doc_id,
                    section=section_title,
                    text=f"[{section_title}]\n{body}",
                    acl_roles=list(acl_roles),
                    source_path=source_path,
                )
            )
            continue

        for sub_idx, start in enumerate(range(0, len(words), step)):
            window = words[start : start + max_words]
            if not window:
                break
            chunk_body = " ".join(window)
            chunks.append(
                DocumentChunk(
                    chunk_id=f"{doc_id}__s{sec_idx}_{sub_idx}",
                    doc_id=doc_id,
                    section=section_title,
                    text=f"[{section_title}]\n{chunk_body}",
                    acl_roles=list(acl_roles),
                    source_path=source_path,
                )
            )
            if start + max_words >= len(words):
                break

    return chunks


def load_handbook_chunks(
    manifest_path: Path,
    *,
    max_words: int = 350,
    overlap_words: int = 50,
    base_dir: Path | None = None,
) -> list[DocumentChunk]:
    """Đọc toàn bộ tài liệu từ `manifest.json` và tách thành danh sách `DocumentChunk`."""
    records = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    root = base_dir or manifest_path.resolve().parents[3]
    all_chunks: list[DocumentChunk] = []

    for item in records:
        raw_path = Path(item["local_path"])
        local_path = raw_path if raw_path.is_absolute() else (root / raw_path)
        if not local_path.exists():
            raise FileNotFoundError(f"Không tìm thấy tài liệu trong manifest: {item['local_path']}")
        raw_md = local_path.read_text(encoding="utf-8", errors="replace")
        doc_id = local_path.name
        all_chunks.extend(
            chunk_markdown(
                raw_md,
                doc_id=doc_id,
                acl_roles=item["suggested_acl_roles"],
                source_path=item["local_path"],
                max_words=max_words,
                overlap_words=overlap_words,
            )
        )

    return all_chunks
