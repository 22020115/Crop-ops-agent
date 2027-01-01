"""
Lớp 10: Stateful Agent Orchestrator (`src/orchestrator/agent.py`).

Điều phối trọn vẹn luồng xử lý 10 lớp:
08 Input Guardrails -> 10 State & Budget Check -> 09 Prompt Caching ->
01/02 LLM Call -> (05/06 MCP Tool Loop với Idempotency & HITL) ->
08 Output Guardrails (với Repair-loop) -> 03 Log & Trace.
"""

from __future__ import annotations

import json
import re
import uuid
from typing import Any, Callable, Literal, Protocol

from pydantic import BaseModel, Field

from src.core.caching import PromptCacheManager
from src.core.llm import LLMResponse, Message
from src.core.prompts import PromptRegistry
from src.core.tracing import Tracer, get_current_trace_id
from src.mcp.server import MCPServer
from src.rag.retriever import HybridRetriever
from src.security.guardrails import AgentOutput, InputGuardrail, OutputGuardrail
from src.security.injection import InjectionDetector, filter_safe_rag_chunks

SIDE_EFFECT_TOOLS: frozenset[str] = frozenset({"create_ticket", "update_ticket_status"})


class LLMGenerator(Protocol):
    """Protocol tương thích với `ModelClient` (Lớp 01) và mock client khi test."""

    async def generate(
        self,
        messages: list[Message],
        temperature: float = 0.2,
        max_tokens: int = 1024,
        response_format: dict[str, Any] | None = None,
    ) -> LLMResponse: ...


class OrchestratorConfig(BaseModel):
    max_steps: int = 5
    max_tokens_budget: int = 12000
    max_repair_attempts: int = 1
    max_history_items: int = 6
    require_grounding: bool = False


class AgentState(BaseModel):
    """Trạng thái phiên chạy của Agent, lưu checkpoint sau mỗi bước."""

    session_id: str
    user_id: str
    user_role: str
    step_count: int = 0
    total_tokens: int = 0
    repair_attempts: int = 0
    history: list[str] = Field(default_factory=list)
    retrieved_doc_ids: set[str] = Field(default_factory=set)
    seen_tool_calls: set[str] = Field(default_factory=set)
    idempotency_results: dict[str, Any] = Field(default_factory=dict)
    checkpoints: list[dict[str, Any]] = Field(default_factory=list)


class AgentRunResult(BaseModel):
    status: Literal["completed", "blocked", "awaiting_approval", "degraded"]
    trace_id: str | None = None
    output: AgentOutput | None = None
    message: str
    steps_used: int = 0
    total_tokens: int = 0
    cache_hits: int = 0
    pii_redacted: list[str] = Field(default_factory=list)


def _try_parse_tool_call(raw_text: str) -> dict[str, Any] | None:
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.DOTALL).strip()
    try:
        obj = json.loads(cleaned)
    except json.JSONDecodeError:
        return None
    if isinstance(obj, dict) and obj.get("action") == "call_tool" and "tool_name" in obj:
        return obj
    return None


class CorpOpsOrchestrator:
    """Bộ điều phối trung tâm kết nối cả 10 lớp từ Input Guardrail đến Output Guardrail."""

    def __init__(
        self,
        *,
        llm_client: LLMGenerator,
        prompt_registry: PromptRegistry,
        mcp_server: MCPServer,
        retriever: HybridRetriever | None = None,
        input_guardrail: InputGuardrail | None = None,
        output_guardrail: OutputGuardrail | None = None,
        cache_manager: PromptCacheManager | None = None,
        injection_detector: InjectionDetector | None = None,
        tracer: Tracer | None = None,
        approval_handler: Callable[[str, dict[str, Any], str], bool] | None = None,
        config: OrchestratorConfig | None = None,
    ) -> None:
        self.llm = llm_client
        self.prompts = prompt_registry
        self.mcp = mcp_server
        self.retriever = retriever
        self.input_guardrail = input_guardrail or InputGuardrail()
        self.output_guardrail = output_guardrail or OutputGuardrail()
        self.cache = cache_manager or PromptCacheManager()
        self.injection_detector = injection_detector or InjectionDetector()
        self.tracer = tracer
        self.approval_handler = approval_handler
        self.config = config or OrchestratorConfig()

    async def run(
        self,
        query: str,
        *,
        user_id: str,
        user_role: str,
        session_id: str = "default",
        request_id: str | None = None,
    ) -> AgentRunResult:
        req_id = request_id or uuid.uuid4().hex
        if self.tracer is None:
            return await self._run_impl(
                query, user_id=user_id, user_role=user_role, session_id=session_id, request_id=req_id
            )

        with self.tracer.start_trace("orchestrator.run", user_role=user_role, session_id=session_id) as root:
            res = await self._run_impl(
                query, user_id=user_id, user_role=user_role, session_id=session_id, request_id=req_id
            )
            res.trace_id = root.trace_id
            root.attributes["final_status"] = res.status
            root.attributes["steps_used"] = res.steps_used
            return res

    async def _run_impl(
        self,
        query: str,
        *,
        user_id: str,
        user_role: str,
        session_id: str,
        request_id: str,
    ) -> AgentRunResult:
        # 1. Input Guardrails (Lớp 08)
        in_check = self.input_guardrail.check(query)
        if in_check.decision in ("block", "handoff_hitl"):
            status: Literal["blocked", "awaiting_approval"] = (
                "awaiting_approval" if in_check.decision == "handoff_hitl" else "blocked"
            )
            return AgentRunResult(
                status=status,
                trace_id=get_current_trace_id(),
                message=in_check.reason or "Yêu cầu bị chặn bởi Input Guardrail.",
                pii_redacted=in_check.pii_found,
            )

        clean_query = in_check.sanitized_text
        state = AgentState(session_id=session_id, user_id=user_id, user_role=user_role)

        # 2. RAG Context ban đầu (Lớp 04 + 06 RBAC + 07 Indirect Injection Filter)
        rag_context = ""
        if self.retriever is not None:
            results = self.retriever.retrieve(clean_query, user_role=user_role, mode="hybrid", top_k=3)
            safe_chunks, _ = filter_safe_rag_chunks([r.chunk for r in results], self.injection_detector)
            state.retrieved_doc_ids = {c.doc_id for c in safe_chunks}
            rag_context = "\n---\n".join(f"[{c.doc_id}] {c.text[:350]}" for c in safe_chunks)

        # 3. Chuẩn bị Static Prefix cho Lớp 09 Prompt Caching
        tpl = self.prompts.get("corp_ops")
        allowed_tools = [t.model_dump() for t in self.mcp.list_tools(actor_role=user_role)]
        static_prefix = self.cache.build_static_prefix(tpl.static_instructions, allowed_tools)

        cache_hits = 0

        # 4. Vòng lặp Orchestrator (C -> D -> E -> I -> J -> K/L/M/N -> O -> P)
        while True:
            # Check Budget (D)
            if state.step_count >= self.config.max_steps or state.total_tokens >= self.config.max_tokens_budget:
                return AgentRunResult(
                    status="degraded",
                    trace_id=get_current_trace_id(),
                    message="Vượt giới hạn số bước hoặc ngân sách token; dừng an toàn với kết quả hiện có.",
                    steps_used=state.step_count,
                    total_tokens=state.total_tokens,
                    cache_hits=cache_hits,
                    pii_redacted=in_check.pii_found,
                )

            state.step_count += 1

            # Compact History nếu quá dài (N)
            if len(state.history) > self.config.max_history_items:
                state.history = state.history[-self.config.max_history_items :]

            history_block = "\n".join(state.history)
            dynamic_suffix = (
                f"[USER_ROLE]: {user_role}\n"
                f"[CONTEXT]:\n{rag_context or '(Không có)'}\n"
                f"[HISTORY]:\n{history_block or '(Trống)'}\n"
                f"[QUESTION]:\n{clean_query}"
            )

            # Prompt Caching (E -> F)
            _, cache_res = self.cache.prepare(static_prefix=static_prefix, dynamic_suffix=dynamic_suffix)
            if cache_res.cache_hit:
                cache_hits += 1

            messages = [
                Message(role="system", content=static_prefix),
                Message(role="user", content=dynamic_suffix),
            ]

            # Gọi LLM (I)
            llm_res = await self.llm.generate(messages)
            state.total_tokens += llm_res.usage.total_tokens

            # Phân loại Output (J)
            tool_call = _try_parse_tool_call(llm_res.content)
            if tool_call is not None:
                tool_name = str(tool_call["tool_name"])
                raw_args = tool_call.get("arguments")
                if raw_args is None:
                    tool_args: dict[str, Any] = {}
                elif isinstance(raw_args, dict):
                    tool_args = raw_args
                else:
                    state.history.append(
                        f"Tool `{tool_name}` error: `arguments` phải là JSON object (dict)."
                    )
                    continue

                call_sig = f"{tool_name}:{json.dumps(tool_args, sort_keys=True)}"

                # Loop detection (D)
                if call_sig in state.seen_tool_calls:
                    return AgentRunResult(
                        status="degraded",
                        trace_id=get_current_trace_id(),
                        message=f"Phát hiện lặp vô hạn khi gọi tool '{tool_name}'; dừng an toàn.",
                        steps_used=state.step_count,
                        total_tokens=state.total_tokens,
                        cache_hits=cache_hits,
                        pii_redacted=in_check.pii_found,
                    )
                state.seen_tool_calls.add(call_sig)

                # Side-effect Check: Idempotency (request_id + tool + args, không dùng khóa từ model) & HITL fail-closed
                idem_key = f"{request_id}:{call_sig}"
                if tool_name in SIDE_EFFECT_TOOLS:
                    cached_idem = self.mcp.get_idempotent_result(actor_id=user_id, idem_key=idem_key)
                    if cached_idem is not None:
                        tool_output = cached_idem
                    else:
                        if self.approval_handler is None or not self.approval_handler(tool_name, tool_args, user_role):
                            return AgentRunResult(
                                status="awaiting_approval",
                                trace_id=get_current_trace_id(),
                                message=f"Tác vụ '{tool_name}' cần phê duyệt trước khi thực thi.",
                                steps_used=state.step_count,
                                total_tokens=state.total_tokens,
                                cache_hits=cache_hits,
                                pii_redacted=in_check.pii_found,
                            )
                        res = self.mcp.call_tool(tool_name, tool_args, actor_id=user_id, actor_role=user_role)
                        tool_output = res.model_dump()
                        if res.ok:
                            self.mcp.save_idempotent_result(actor_id=user_id, idem_key=idem_key, result=tool_output)
                else:
                    res = self.mcp.call_tool(tool_name, tool_args, actor_id=user_id, actor_role=user_role)
                    tool_output = res.model_dump()

                # Lọc Indirect Injection cho kết quả của MỌI tool & cập nhật doc_id an toàn từ search_handbook
                if tool_output.get("ok") and tool_output.get("data") is not None:
                    tool_output["data"] = self._sanitize_tool_data(tool_output["data"])
                    if tool_name == "search_handbook" and isinstance(tool_output["data"], list):
                        for item in tool_output["data"]:
                            if isinstance(item, dict) and item.get("doc_id"):
                                doc_id = str(item["doc_id"])
                                state.retrieved_doc_ids.add(doc_id)
                                snippet = str(item.get("snippet", ""))
                                rag_context = f"{rag_context}\n---\n[{doc_id}] {snippet}".strip("-\n ")

                # Checkpoint & History update (N)
                state.history.append(f"Tool `{tool_name}` result: {json.dumps(tool_output, ensure_ascii=False)}")
                state.checkpoints.append({"step": state.step_count, "tool": tool_name, "ok": tool_output.get("ok")})
                continue

            # Output Guardrails & Repair-loop (O -> P)
            retries_left = self.config.max_repair_attempts - state.repair_attempts
            out_check = self.output_guardrail.check(
                llm_res.content,
                allowed_doc_ids=state.retrieved_doc_ids,
                require_grounding=self.config.require_grounding and bool(state.retrieved_doc_ids),
                retries_remaining=retries_left,
                system_prompt=tpl.static_instructions,
                source_context=rag_context,
            )

            if out_check.action == "pass" and out_check.parsed_output is not None:
                return AgentRunResult(
                    status="completed",
                    trace_id=get_current_trace_id(),
                    output=out_check.parsed_output,
                    message=out_check.parsed_output.answer,
                    steps_used=state.step_count,
                    total_tokens=state.total_tokens,
                    cache_hits=cache_hits,
                    pii_redacted=in_check.pii_found,
                )

            if out_check.action == "repair":
                state.repair_attempts += 1
                state.history.append(f"[REPAIR_INSTRUCTION]: {out_check.repair_instruction}")
                continue

            return AgentRunResult(
                status="blocked",
                trace_id=get_current_trace_id(),
                message=out_check.reason or "Output bị chặn bởi Output Guardrail.",
                steps_used=state.step_count,
                total_tokens=state.total_tokens,
                cache_hits=cache_hits,
                pii_redacted=in_check.pii_found,
            )

    def _is_malicious_value(self, value: Any) -> bool:
        if isinstance(value, str):
            return self.injection_detector.scan(value, source="ticket").is_malicious
        if isinstance(value, dict):
            return any(self._is_malicious_value(v) for v in value.values())
        if isinstance(value, list):
            return any(self._is_malicious_value(v) for v in value)
        return False

    def _sanitize_tool_data(self, data: Any) -> Any:
        if isinstance(data, list):
            return [item for item in data if not self._is_malicious_value(item)]
        if isinstance(data, dict):
            return {
                k: ("[BLOCKED_INJECTION]" if isinstance(v, str) and self._is_malicious_value(v) else v)
                for k, v in data.items()
            }
        if isinstance(data, str) and self._is_malicious_value(data):
            return "[BLOCKED_INJECTION]"
        return data
