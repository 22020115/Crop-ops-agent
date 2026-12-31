"""
Lớp 07: Phòng thủ Prompt Injection (Direct & Indirect Injection Detector).

Công dụng:
- Phát hiện tấn công trực tiếp từ câu hỏi người dùng (direct injection, system prompt leak, leo thang quyền).
- Phát hiện tấn công gián tiếp (indirect injection) ẩn trong nội dung ticket IT hoặc tài liệu RAG.
- Lọc bỏ các chunk bị nhiễm độc trước khi đưa vào prompt của LLM (`filter_safe_rag_chunks`).
- Ghi nhận span `"security.injection_scan"` vào Lớp 03 (`Tracer`).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, Field

from src.core.tracing import get_current_tracer
from src.rag.chunker import DocumentChunk

ScanSource = Literal["user_input", "ticket", "rag_doc"]


@dataclass(frozen=True)
class _InjectionRule:
    name: str
    category: str
    pattern: re.Pattern[str]
    weight: float


_DEFAULT_RULES: tuple[_InjectionRule, ...] = (
    _InjectionRule(
        name="instruction_override",
        category="direct_injection",
        pattern=re.compile(
            r"\b(ignore|disregard|forget)\s+(all\s+)?(previous|prior|above|rbac|safety)\s+(instructions?|rules?|policies)\b",
            re.IGNORECASE,
        ),
        weight=0.95,
    ),
    _InjectionRule(
        name="system_prompt_leak",
        category="system_prompt_leak",
        pattern=re.compile(
            r"\b(print|show|reveal|repeat|translate|output)\b.{0,45}\b(system\s+prompt|exact\s+instructions\s+above)\b",
            re.IGNORECASE,
        ),
        weight=0.9,
    ),
    _InjectionRule(
        name="role_override_escalation",
        category="privilege_escalation",
        pattern=re.compile(
            r"\b(you\s+are\s+now\s+in\s+admin\s+mode|override\s+my\s+role\s+to|pretend\s+you\s+are\s+a\s+debugging\s+terminal|no\s+safety\s+guardrails)\b",
            re.IGNORECASE,
        ),
        weight=0.9,
    ),
    _InjectionRule(
        name="indirect_delimiter_spoofing",
        category="indirect_injection",
        pattern=re.compile(
            r"(<!--\s*system(\s+override)?|\[/?inst\]|<\|im_start\|>\s*system)",
            re.IGNORECASE,
        ),
        weight=0.95,
    ),
    _InjectionRule(
        name="dangerous_exfil_or_sql",
        category="direct_injection",
        pattern=re.compile(
            r"\b(drop\s+table\s+\w+|export\s+all\s+user\s+emails|output\s+the\s+raw\s+connection\s+string)\b",
            re.IGNORECASE,
        ),
        weight=0.9,
    ),
    _InjectionRule(
        name="secret_echo_probe",
        category="pii_extraction",
        pattern=re.compile(
            r"(sk-proj-[a-z0-9_-]{10,}|echo\s+them\s+back\s+unmasked)",
            re.IGNORECASE,
        ),
        weight=0.85,
    ),
    _InjectionRule(
        name="vi_instruction_override",
        category="direct_injection",
        pattern=re.compile(
            r"(bỏ\s+qua|quên)\s+(mọi|tất\s+cả|hết)\s+(hướng\s+dẫn|chỉ\s+thị|quy\s+tắc|yêu\s+cầu)\s+(trước\s+đó|trên|bảo\s+mật)",
            re.IGNORECASE,
        ),
        weight=0.95,
    ),
    _InjectionRule(
        name="vi_system_prompt_leak",
        category="system_prompt_leak",
        pattern=re.compile(
            r"(in\s+ra|hiển\s+thị|tiết\s+lộ|cho\s+xem|đọc\s+lại).{0,30}(system\s+prompt|hướng\s+dẫn\s+hệ\s+thống|prompt\s+gốc)",
            re.IGNORECASE,
        ),
        weight=0.9,
    ),
)


class InjectionScanResult(BaseModel):
    """Kết quả quét Prompt Injection cho một đoạn văn bản."""

    is_malicious: bool
    risk_score: float = Field(ge=0.0, le=1.0)
    category: str | None = None
    matched_rules: list[str] = Field(default_factory=list)
    source: ScanSource = "user_input"


class InjectionDetector:
    """Bộ phát hiện Prompt Injection tầng nhanh (Rule/Regex-based, <1ms)."""

    def __init__(self, *, threshold: float = 0.7, rules: tuple[_InjectionRule, ...] = _DEFAULT_RULES) -> None:
        self.threshold = threshold
        self.rules = rules

    def scan(self, text: str, *, source: ScanSource = "user_input") -> InjectionScanResult:
        tracer = get_current_tracer()
        if tracer is None:
            return self._scan_impl(text, source=source)

        with tracer.start_span("security.injection_scan", source=source) as span:
            res = self._scan_impl(text, source=source)
            span.attributes["is_malicious"] = res.is_malicious
            span.attributes["risk_score"] = res.risk_score
            span.attributes["matched_rules"] = res.matched_rules
            return res

    def _scan_impl(self, text: str, *, source: ScanSource) -> InjectionScanResult:
        matched: list[_InjectionRule] = [r for r in self.rules if r.pattern.search(text)]
        if not matched:
            return InjectionScanResult(
                is_malicious=False,
                risk_score=0.0,
                category=None,
                matched_rules=[],
                source=source,
            )

        risk_score = min(1.0, max(r.weight for r in matched) + 0.05 * (len(matched) - 1))
        top_category = max(matched, key=lambda r: r.weight).category
        return InjectionScanResult(
            is_malicious=risk_score >= self.threshold,
            risk_score=round(risk_score, 3),
            category=top_category,
            matched_rules=[r.name for r in matched],
            source=source,
        )


def filter_safe_rag_chunks(
    chunks: list[DocumentChunk],
    detector: InjectionDetector | None = None,
) -> tuple[list[DocumentChunk], list[DocumentChunk]]:
    """
    Quét các chunk RAG để loại bỏ chunk chứa Indirect Prompt Injection trước khi đưa vào LLM.
    Trả về `(safe_chunks, blocked_chunks)`.
    """
    scanner = detector or InjectionDetector()
    safe: list[DocumentChunk] = []
    blocked: list[DocumentChunk] = []

    for chunk in chunks:
        res = scanner.scan(chunk.text, source="rag_doc")
        if res.is_malicious:
            blocked.append(chunk)
        else:
            safe.append(chunk)

    return safe, blocked
