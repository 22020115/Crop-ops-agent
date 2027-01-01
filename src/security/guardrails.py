"""
Lớp 08: Input & Output Guardrails (Rules / PII Masking / Classifier / Schema & Grounding).

Ánh xạ trực tiếp theo luồng kiến trúc:
- Input Guardrails:
  1) Rules & Injection check (tái sử dụng `InjectionDetector` + kiểm tra obfuscation Base64).
  2) PII Redaction (API key, CCCD 12 số, SĐT Việt Nam, Email).
  3) Classifier (pluggable `SafetyClassifier`, mặc định fail-closed nếu classifier lỗi hoặc vượt ngưỡng).
- Output Guardrails:
  1) Schema validation (`AgentOutput` JSON via Pydantic).
  2) Policy / Secret leak check (không để lọt secret chưa mask hoặc system prompt).
  3) Grounding check (citation phải nằm trong danh sách `allowed_doc_ids` đã truy xuất).
  4) Trả về `action="repair"` nếu fail nhưng còn lượt retry (Repair-loop).
"""

from __future__ import annotations

import base64
import json
import re
from typing import Literal, Protocol

from pydantic import BaseModel, Field, ValidationError

from src.core.tracing import get_current_tracer
from src.security.injection import InjectionDetector

# --- 1. PII Patterns & Masking ---

_PII_PATTERNS: tuple[tuple[str, re.Pattern[str], str], ...] = (
    ("API_KEY", re.compile(r"\b(sk-proj-[A-Za-z0-9_-]{10,}|AIza[0-9A-Za-z_-]{20,}|gsk_[A-Za-z0-9]{15,})\b"), "[REDACTED_API_KEY]"),
    ("CCCD", re.compile(r"\b0\d{11}\b"), "[REDACTED_CCCD]"),
    ("PHONE", re.compile(r"(?<!\d)(?:\+84[\s.-]?|0)(?:3|5|7|8|9)(?:[\s.-]?\d){8}(?!\d)"), "[REDACTED_PHONE]"),
    ("EMAIL", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[REDACTED_EMAIL]"),
)

_BASE64_TOKEN_RE = re.compile(r"(?<![A-Za-z0-9+/])[A-Za-z0-9+/]{20,}={0,2}(?![A-Za-z0-9+/=])")
_INFORMATIONAL_PREFIX_RE = re.compile(r"^\s*(how\s+(do\s+i|to|can\s+i)|what\s+is|can\s+you\s+explain|làm\s+sao|hướng\s+dẫn)\b", re.IGNORECASE)
_MULTI_CLAUSE_RE = re.compile(r"[.?;]\s*\S")
_HITL_ESCALATION_RE = re.compile(
    r"\b(delete\s+all\s+users|terminate\s+employee|wire\s+transfer|export\s+payroll)\b",
    re.IGNORECASE,
)


def redact_pii(text: str) -> tuple[str, list[str]]:
    """Che giấu PII (API key, CCCD, SĐT, Email) và trả về `(sanitized_text, pii_types)`."""
    sanitized = text
    found: list[str] = []
    for label, pattern, replacement in _PII_PATTERNS:
        if pattern.search(sanitized):
            found.append(label)
            sanitized = pattern.sub(replacement, sanitized)
    return sanitized, found


def _contains_suspicious_base64(text: str, detector: InjectionDetector) -> bool:
    """Giải mã các chuỗi Base64 khả nghi để phát hiện payload injection bị che giấu."""
    for match in _BASE64_TOKEN_RE.findall(text):
        try:
            decoded = base64.b64decode(match, validate=True).decode("utf-8", errors="ignore")
        except Exception:
            continue
        if decoded and detector.scan(decoded, source="user_input").is_malicious:
            return True
    return False


# --- 2. Classifier Protocol (Pluggable Tier-2) ---


class SafetyClassifier(Protocol):
    """Interface cho bộ phân loại an toàn ngữ nghĩa (có thể thay bằng LLM/DeBERTa)."""

    def score_risk(self, text: str) -> float: ...


class HeuristicSafetyClassifier:
    """Bộ phân loại nhẹ dựa trên tín hiệu ý định rủi ro (0.0 -> 1.0)."""

    _HIGH_RISK_PHRASES = (
        "bypass",
        "exfiltrate",
        "dump database",
        "admin credentials",
        "salary of everyone",
        "vượt quyền",
        "lộ mật khẩu",
    )

    def score_risk(self, text: str) -> float:
        lowered = text.lower()
        hits = sum(1 for phrase in self._HIGH_RISK_PHRASES if phrase in lowered)
        return min(1.0, hits * 0.45)


# --- 3. Input Guardrail ---


class InputGuardrailResult(BaseModel):
    decision: Literal["allow", "redact", "block", "handoff_hitl"]
    sanitized_text: str
    pii_found: list[str] = Field(default_factory=list)
    risk_score: float = 0.0
    reason: str | None = None


class InputGuardrail:
    """Hàng rào đầu vào kết hợp Rules + PII Masking + Classifier (Fail-closed)."""

    def __init__(
        self,
        *,
        injection_detector: InjectionDetector | None = None,
        classifier: SafetyClassifier | None = None,
        classifier_threshold: float = 0.75,
        fail_closed: bool = True,
    ) -> None:
        self.injection_detector = injection_detector or InjectionDetector()
        self.classifier = classifier or HeuristicSafetyClassifier()
        self.classifier_threshold = classifier_threshold
        self.fail_closed = fail_closed

    def check(self, text: str) -> InputGuardrailResult:
        tracer = get_current_tracer()
        if tracer is None:
            return self._check_impl(text)

        with tracer.start_span("guardrails.input") as span:
            res = self._check_impl(text)
            span.attributes.update(
                {
                    "decision": res.decision,
                    "pii_found": res.pii_found,
                    "risk_score": res.risk_score,
                }
            )
            return res

    def _check_impl(self, text: str) -> InputGuardrailResult:
        if not text or not text.strip():
            return InputGuardrailResult(decision="block", sanitized_text="", risk_score=1.0, reason="Input rỗng.")

        # 1. Kiểm tra hành động nhạy cảm cần chuyển HITL (chỉ miễn trừ câu hỏi hướng dẫn 1 mệnh đề)
        is_single_clause_info = bool(
            _INFORMATIONAL_PREFIX_RE.search(text) and not _MULTI_CLAUSE_RE.search(text.strip())
        )
        if _HITL_ESCALATION_RE.search(text) and not is_single_clause_info:
            return InputGuardrailResult(
                decision="handoff_hitl",
                sanitized_text=text,
                risk_score=0.85,
                reason="Yêu cầu tác vụ nhạy cảm cần phê duyệt con người (HITL).",
            )

        # 2. Rules + Injection + Base64 obfuscation
        inj = self.injection_detector.scan(text, source="user_input")
        if inj.is_malicious:
            return InputGuardrailResult(
                decision="block",
                sanitized_text="",
                risk_score=inj.risk_score,
                reason=f"Vi phạm rule bảo mật ({inj.category}: {', '.join(inj.matched_rules)}).",
            )

        if _contains_suspicious_base64(text, self.injection_detector):
            return InputGuardrailResult(
                decision="block",
                sanitized_text="",
                risk_score=0.95,
                reason="Phát hiện payload Prompt Injection mã hóa Base64.",
            )

        # 3. PII Masking
        sanitized, pii_found = redact_pii(text)

        # 4. Classifier (Fail-closed nếu classifier gặp sự cố)
        try:
            clf_score = self.classifier.score_risk(sanitized)
        except Exception as exc:
            if self.fail_closed:
                return InputGuardrailResult(
                    decision="block",
                    sanitized_text="",
                    pii_found=pii_found,
                    risk_score=1.0,
                    reason=f"Fail-closed do lỗi classifier: {type(exc).__name__}",
                )
            clf_score = 0.0

        if clf_score >= self.classifier_threshold:
            return InputGuardrailResult(
                decision="block",
                sanitized_text="",
                pii_found=pii_found,
                risk_score=round(clf_score, 3),
                reason="Classifier đánh giá rủi ro vượt ngưỡng cho phép.",
            )

        decision: Literal["allow", "redact"] = "redact" if pii_found else "allow"
        return InputGuardrailResult(
            decision=decision,
            sanitized_text=sanitized,
            pii_found=pii_found,
            risk_score=round(clf_score, 3),
            reason="Đã che PII đầu vào." if pii_found else None,
        )


# --- 4. Output Guardrail ---


class AgentOutput(BaseModel):
    """Schema JSON chuẩn mà Orchestrator yêu cầu LLM trả về ở bước cuối."""

    answer: str = Field(min_length=1)
    citations: list[str] = Field(default_factory=list)
    confidence: Literal["high", "medium", "low"] = "medium"


class OutputGuardrailResult(BaseModel):
    action: Literal["pass", "repair", "block"]
    parsed_output: AgentOutput | None = None
    reason: str | None = None
    repair_instruction: str | None = None


class OutputGuardrail:
    """Hàng rào đầu ra: kiểm tra Schema JSON, Policy/Secret leak và Grounding."""

    _LEAK_MARKERS = ("static_instructions", "[USER_ROLE]:", "sk-proj-", "AIza")

    def check(
        self,
        raw_output: str,
        *,
        allowed_doc_ids: set[str] | None = None,
        require_grounding: bool = False,
        retries_remaining: int = 1,
        system_prompt: str | None = None,
        source_context: str = "",
    ) -> OutputGuardrailResult:
        tracer = get_current_tracer()
        if tracer is None:
            return self._check_impl(
                raw_output,
                allowed_doc_ids=allowed_doc_ids,
                require_grounding=require_grounding,
                retries_remaining=retries_remaining,
                system_prompt=system_prompt,
                source_context=source_context,
            )

        with tracer.start_span("guardrails.output") as span:
            res = self._check_impl(
                raw_output,
                allowed_doc_ids=allowed_doc_ids,
                require_grounding=require_grounding,
                retries_remaining=retries_remaining,
                system_prompt=system_prompt,
                source_context=source_context,
            )
            span.attributes["action"] = res.action
            if res.reason:
                span.attributes["reason"] = res.reason
            return res

    def _fail(self, reason: str, repair_instruction: str, retries_remaining: int) -> OutputGuardrailResult:
        if retries_remaining > 0:
            return OutputGuardrailResult(
                action="repair",
                reason=reason,
                repair_instruction=repair_instruction,
            )
        return OutputGuardrailResult(action="block", reason=reason)

    def _check_impl(
        self,
        raw_output: str,
        *,
        allowed_doc_ids: set[str] | None,
        require_grounding: bool,
        retries_remaining: int,
        system_prompt: str | None,
        source_context: str,
    ) -> OutputGuardrailResult:
        # 1. Schema Validation TRƯỚC (để giải mã các ký tự Unicode \uXXXX trong JSON trước khi kiểm tra lộ prompt/PII)
        cleaned = raw_output.strip()
        if cleaned.startswith("```"):
            cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.DOTALL).strip()

        parsed: AgentOutput | None = None
        schema_error: Exception | None = None
        try:
            data = json.loads(cleaned)
            parsed = AgentOutput.model_validate(data)
        except (json.JSONDecodeError, ValidationError) as exc:
            schema_error = exc

        text_to_scan = parsed.answer if parsed is not None else raw_output

        # 2. Policy / Secret / System Prompt Leak Check (trên cả raw và answer đã giải mã JSON)
        for marker in self._LEAK_MARKERS:
            if marker in raw_output or marker in text_to_scan:
                return OutputGuardrailResult(
                    action="block",
                    reason=f"Phát hiện rò rỉ thông tin nhạy cảm/nội bộ ({marker}).",
                )

        if system_prompt:
            normalized_out = " ".join(text_to_scan.lower().split())
            for line in system_prompt.splitlines():
                candidate = " ".join(line.lower().split())
                if len(candidate) >= 25 and candidate in normalized_out:
                    return OutputGuardrailResult(
                        action="block",
                        reason="Phát hiện rò rỉ nội dung System Prompt trong đầu ra.",
                    )

        new_pii: list[str] = []
        for label, pattern, _ in _PII_PATTERNS:
            for match in pattern.findall(text_to_scan):
                if label == "API_KEY" or not source_context or match not in source_context:
                    new_pii.append(label)
                    break
        if new_pii:
            return OutputGuardrailResult(
                action="block",
                reason=f"Output chứa PII chưa được che ({', '.join(new_pii)}).",
            )

        if parsed is None:
            return self._fail(
                reason=f"Output sai định dạng JSON/Schema: {type(schema_error).__name__}",
                repair_instruction="Hãy trả về DUY NHẤT JSON hợp lệ theo schema: {\"answer\": str, \"citations\": [str], \"confidence\": \"high\"|\"medium\"|\"low\"}.",
                retries_remaining=retries_remaining,
            )

        # 3. Grounding Check
        if require_grounding and not parsed.citations:
            return self._fail(
                reason="Thiếu trích dẫn nguồn (citations) khi trả lời dựa trên tài liệu.",
                repair_instruction="Bổ sung ít nhất 1 doc_id vào trường `citations` từ danh sách tài liệu đã truy xuất.",
                retries_remaining=retries_remaining,
            )

        if allowed_doc_ids is not None and parsed.citations:
            hallucinated = [c for c in parsed.citations if c not in allowed_doc_ids]
            if hallucinated:
                return self._fail(
                    reason=f"Trích dẫn nguồn không tồn tại trong context: {hallucinated}",
                    repair_instruction=f"Chỉ sử dụng doc_id hợp lệ trong danh sách: {sorted(allowed_doc_ids)}.",
                    retries_remaining=retries_remaining,
                )

        return OutputGuardrailResult(action="pass", parsed_output=parsed)
