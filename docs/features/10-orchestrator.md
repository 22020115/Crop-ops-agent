# Feature 10 — Orchestrator (`feature/10-orchestrator`)

## 1. Problem
9 lớp công nghệ phía dưới (`Model API`, `System Prompt`, `Log/Trace`, `RAG`, `MCP Tools`, `RBAC`, `Injection`, `Guardrails`, `Prompt Caching`) cần được điều phối thành một luồng khép kín có quản lý trạng thái, giới hạn ngân sách (`max_steps` / `max_tokens` / loop detection), xử lý side-effect an toàn (Idempotency + HITL) và tự sửa định dạng đầu ra (Repair-loop).

## 2. Decision
- Xây dựng `CorpOpsOrchestrator` theo đúng state-machine trong luồng kiến trúc:
  1. `InputGuardrail` (Rules / PII / Classifier fail-closed).
  2. `HybridRetriever` (RBAC pre-filter) + `filter_safe_rag_chunks` (chống indirect injection).
  3. Vòng lặp kiểm tra Budget (`max_steps`, `max_tokens_budget`, `seen_tool_calls` loop detection).
  4. `PromptCacheManager` (Static-Prefix / Dynamic-Suffix) → gọi `ModelClient`.
  5. Nhánh gọi Tool: kiểm tra `SIDE_EFFECT_TOOLS` (`Idempotency` + `approval_handler` HITL) → `MCPServer.call_tool()` → lưu checkpoint & compact history.
  6. Nhánh trả lời cuối: `OutputGuardrail` → nếu sai schema/grounding và còn lượt thì chạy **Repair-loop**, đạt thì trả kết quả + hoàn tất `Tracer`.

## 3. Implementation
- `src/orchestrator/__init__.py`, `src/orchestrator/agent.py`: `CorpOpsOrchestrator`, `AgentState`, `OrchestratorConfig`, `AgentRunResult`.
- `scripts/eval_e2e.py`: Kịch bản End-to-End 4 luồng trên 50 file GitLab Handbook.
- `Tests/unit/test_orchestrator.py`.

## 4. Evidence
- `pytest -m "unit or security"`: **46/46 passed** (`test_orchestrator.py`: 3/3 passed — tool call + cache hit + repair-loop, block injection + HITL pause, loop detection degrade).
- Kết quả chạy `scripts/eval_e2e.py` (4 kịch bản trên dữ liệu 50 file GitLab Handbook):
  - **`4/4` scenarios passed** | **Total Trace Spans Emitted: `35`** | **Total Cache Hits: `2`**
  - `1_rag_qa`: `completed` (`steps=1`)
  - `2_pii_redact_tool`: `completed` (`steps=2`, `pii=['PHONE']`, `cache_hits=1`)
  - `3_injection_block`: `blocked` (`steps=0`)
  - `4_repair_loop`: `completed` (`steps=2`, `cache_hits=1`)

## 5. Reflection (Learning & Limitations)
- **Đạt được:** Kết nối hoàn chỉnh cả 10 lớp từ `01` đến `10` thành một hệ thống có trace, phân quyền, bảo mật, tối ưu caching và cơ chế tự phục hồi.
- **Hạn chế:** Chưa bọc thành FastAPI HTTP endpoint (`uvicorn`) và chưa chạy bộ `eval_e2e.py` với LLM thật ngoài mạng (hiện dùng `_ScenarioLLM` để kiểm chứng deterministic workflow).
