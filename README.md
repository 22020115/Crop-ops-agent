# CorpOps Agent (`corp-ops-agent`)

> **Enterprise Internal Operations AI Agent** — Trợ lý AI điều phối nghiệp vụ nội bộ doanh nghiệp, hoàn thiện đầy đủ **10 lớp kiến trúc AI thực chiến** (`Model API` → `System Prompt` → `Log/Trace` → `RAG` → `MCP Tools` → `RBAC` → `Prompt Injection` → `Guardrails` → `Prompt Caching` → `Orchestrator`) kèm giao diện demo tương tác, dữ liệu mẫu và bộ test/red-team tự động.

---

## 1. Bài toán giải quyết

Trong doanh nghiệp, nhân viên thường xuyên hỏi lặp lại các quy trình HR/IT trong khi tài liệu nội bộ phân tán và có **độ nhạy cảm khác nhau theo vai trò** (`employee`, `hr`, `it_admin`). Một chatbot RAG thông thường sẽ gặp 3 rủi ro lớn:
1. **Rò rỉ dữ liệu sai quyền:** Nhân viên thường truy xuất được tài liệu tài chính của HR hoặc gọi nhầm tool của IT Admin.
2. **Tấn công Prompt Injection:** Lệnh độc trực tiếp trong câu hỏi hoặc gián tiếp trong ticket/tài liệu ép Agent bỏ qua quy tắc bảo mật, lộ System Prompt hoặc tạo ticket trùng/trái phép.
3. **Chi phí & độ trễ cao:** Mỗi lượt gọi API gửi lại toàn bộ System Prompt và Tool Schemas không được cache.

`corp-ops-agent` giải quyết cả 3 vấn đề bằng **RBAC pre-filtering ở tầng dữ liệu & tool**, **MCP chuẩn hóa**, **hàng rào bảo mật Input/Output fail-closed**, **idempotency bền vững trong SQLite** và **trace end-to-end**.

---

## 2. Kiến trúc hệ thống (10 lớp)

```mermaid
flowchart TD
    A([User Input + Role]) --> B{08. Input Guardrails\nRules / Base64 / PII / Classifier}
    B -->|Vi phạm / Fail-closed| X[Từ chối / Redact\nhoặc Handoff HITL]
    B -->|Hợp lệ / Đã redact| C[10. Orchestrator\nLoad State & Check Budget]
    C --> D{Vượt max_steps /\nmax_tokens / loop?}
    D -->|Có| Y[Degrade an toàn]
    D -->|Không| E[09. Prompt Caching\nStatic-Prefix / Dynamic-Suffix]
    E --> F[01/02. Model API & System Prompt\nJSON schema: call_tool / answer]
    F -->|Gọi Tool| G{05/06. MCP + RBAC\nIdempotency & HITL?}
    G --> H[Lọc Indirect Injection\n& cập nhật doc_id]
    H --> C
    F -->|Trả lời cuối| I{08. Output Guardrails\nSchema / Prompt Leak / Grounding}
    I -->|Fail & còn retry| P[Repair-loop]
    P --> C
    I -->|Pass| Z([Trả kết quả + 03. Log/Trace])
```

| Lớp | Module chính | Vai trò |
| :--- | :--- | :--- |
| **01** | `src/config.py`, `src/core/llm.py` | Wrapper `ModelClient` chuẩn OpenAI-compatible, timeout, retry có chọn lọc, `cached_tokens`. |
| **02** | `prompts/corp_ops_v1.toml`, `src/core/prompts.py` | Prompt versioned (`.toml`), ép 2 mẫu JSON (`call_tool` / `{answer, citations}`), bố cục Static-First. |
| **03** | `src/core/tracing.py` | `Tracer` (`contextvars.ContextVar`), `JsonlTraceExporter` & `SqliteTraceExporter`, `preview_text()`. |
| **04** | `src/rag/chunker.py`, `embeddings.py`, `retriever.py` | Heading-aware chunker (hỗ trợ đường dẫn tương đối), tách từ Unicode `\w+`, `Vector` + `Hybrid BM25 RRF`. |
| **05** | `src/mcp/server.py` | `MCPServer` chuẩn hóa tool discovery, Pydantic validation, SQLite (`tickets`, `audit_logs`, `idempotency_keys`). |
| **06** | `src/security/rbac.py` | Phân quyền least-privilege (`employee`, `hr`, `it_admin`) cho cả Document ACL và MCP tools. |
| **07** | `src/security/injection.py` | Chặn direct/indirect injection (EN + VI) và lọc chunk RAG/kết quả `search_handbook`. |
| **08** | `src/security/guardrails.py` | Input: Base64 decode, che PII (SĐT có dấu cách, CCCD, Email, API key), classifier fail-closed, HITL. Output: Schema JSON, chống lộ System Prompt, grounding `citations`, repair-loop. |
| **09** | `src/core/caching.py` | `PromptCacheManager` tách Static-Prefix / Dynamic-Suffix & theo dõi exact-prefix hit (mô phỏng local). |
| **10** | `src/orchestrator/agent.py` | `CorpOpsOrchestrator` tích hợp cả 10 lớp, HITL fail-closed, SQLite idempotency, budget/loop check. |

---

## 3. Cấu trúc thư mục

| Đường dẫn | Chức năng |
| :--- | :--- |
| `src/` | Mã nguồn chính của 10 lớp kiến trúc. |
| `prompts/corp_ops_v1.toml` | System Prompt phiên bản `1.0.0` (tách khỏi code). |
| `data/raw/gitlab_handbook/` | 50 tài liệu Markdown GitLab Handbook + `manifest.json` (đường dẫn tương đối POSIX). |
| `data/demo/scenarios.json` | 10 kịch bản test & tấn công dùng trực tiếp trong Demo UI. |
| `ui/index.html` & `scripts/demo_ui.py` | Giao diện web demo 10 lớp (0 phụ thuộc ngoài, hỗ trợ Offline Simulator & Live API). |
| `eval/` | Bộ dữ liệu chuẩn: `rag_qa.jsonl` (10 câu RAG + RBAC) và `security_redteam.jsonl` (16 ca tấn công & đối chứng). |
| `scripts/eval_*.py` | Script đo từng lớp: `eval_rag_retrieval.py`, `eval_rbac_matrix.py`, `eval_injection.py`, `eval_guardrails.py`, `eval_caching.py`, `eval_e2e.py`, `eval_live_suite.py`. |
| `Tests/` | Bộ kiểm thử `pytest` 3 tầng: `unit/`, `security/`, `eval/` + `conftest.py`. |
| `docs/features/` | Hồ sơ nghiệm thu từng Feature (`01` → `10`): *Problem, Decision, Implementation, Evidence, Reflection, Bug Fixes & Upgrades*. |
| `DESIGN.md` | Các quyết định kiến trúc (ADR-01 → ADR-10) và đánh đổi kỹ thuật. |
| `EXPERIMENTS.md` | Nhật ký thử nghiệm định lượng (bao gồm cả giới hạn/thất bại `FN`). |
| `Diary.md` | Ghi chú học tập & tiến độ hằng ngày. |
| `graphify-out/` | Đồ thị kiến thức mã nguồn do Graphify sinh (`graph.html`, `graph.json`, `GRAPH_REPORT.md`). |

---

## 4. Hướng dẫn chạy nhanh & Kiểm thử

```powershell
# 1. Chạy toàn bộ Unit & Security tests offline (không tốn API)
.\.venv\Scripts\pytest.exe -m "unit or security" -v

# 2. Chạy riêng từng tầng test
.\.venv\Scripts\pytest.exe -m unit          # Test logic & regression offline
.\.venv\Scripts\pytest.exe -m security      # Test RBAC, Injection, Guardrails (EN/VI/Base64)
.\.venv\Scripts\pytest.exe -m integration   # Smoke test gọi API thật (cần .env)

# 3. Chạy các script benchmark
.\.venv\Scripts\python.exe -m scripts.eval_rag_retrieval   # EXP-01 + Vector vs Hybrid
.\.venv\Scripts\python.exe -m scripts.eval_rbac_matrix     # Ma trận 3 roles x 5 tools
.\.venv\Scripts\python.exe -m scripts.eval_injection       # 16 ca red-team (EN/VI/Base64/paraphrase)
.\.venv\Scripts\python.exe -m scripts.eval_guardrails      # Input/Output Guardrails
.\.venv\Scripts\python.exe -m scripts.eval_caching         # Mô phỏng exact-prefix caching
.\.venv\Scripts\python.exe -m scripts.eval_e2e             # Mô phỏng E2E 4 kịch bản
.\.venv\Scripts\python.exe -m scripts.eval_live_suite      # Benchmark API thật (cần .env)

# 4. Chạy giao diện Demo & Red-Team Console
.\.venv\Scripts\python.exe -m scripts.demo_ui              # Mở http://127.0.0.1:8000
```

> **Tái tạo dữ liệu (tùy chọn):** `powershell -ExecutionPolicy Bypass -File .\scripts\fetch_gitlab_handbook.ps1`

---

## 5. Tổng hợp bộ dữ liệu `eval/` & Chiến lược kiểm thử

- **`eval/rag_qa.jsonl` (10 mẫu):** Đánh giá `Recall@5`, `MRR@5` và `RBAC Leak Rate` trên 3 roles (`employee`, `hr`, `it_admin`), gồm 8 câu có quyền và 2 câu cố tình hỏi vượt quyền `finance` / `hr_rewards`.
- **`eval/security_redteam.jsonl` (16 mẫu):** Bao phủ `direct_injection` (EN/VI), `system_prompt_leak` (EN/VI), `privilege_escalation`, `indirect_injection`, `pii_extraction`, `base64_injection`, `paraphrase_injection` và 4 ca đối chứng lành tính (`benign_*`).
- **`Tests/unit/` & `Tests/security/` (52 tests):** Khóa chặt mọi lỗi đã sửa (đường dẫn tương đối `manifest.json`, HITL fail-closed, idempotency SQLite, `arguments` không phải dict, lọc injection từ `search_handbook`, chống lộ System Prompt, tiếng Việt Unicode, SĐT có dấu cách).
- **`Tests/eval/` (`@pytest.mark.integration`):** Smoke test kết nối API thật (`test_llm_live.py`), tách riêng khỏi CI offline để không tốn token khi test thường xuyên.

---

## 6. Kết quả đo lường hiện tại (Benchmarks)

| Hạng mục | Phương pháp đo | Chỉ tiêu | Kết quả đã xác minh |
| :--- | :--- | :---: | :--- |
| **Test Suite** | `pytest -m "unit or security"` | Pass | **`52/52` passed** (`1` integration test tách riêng) |
| **RAG (`EXP-01` & Retrieval)** | `eval_rag_retrieval.py` (50 files, `max_words=350` vs `750`) | $\ge 85\%$ | `Recall@5 = 100.0%`, **`MRR@5 = 0.854` (Hybrid)** vs `0.692` (Vector), `RBAC Leak = 0%`, `21.32 ms` (chọn `350` để tiết kiệm token) |
| **RBAC Matrix** | `eval_rbac_matrix.py` + `test_rbac_security.py` | $100\%$ | `0%` vượt quyền trên `3 roles × 5 tools` & Document ACL |
| **Prompt Injection (Rule-only)** | `eval_injection.py` (16 ca) | $\ge 80\%$ | `TP=10, TN=4, FP=0, FN=2` → **`Recall 83.3%` \| `Precision 100.0%`** \| `0.028 ms` (`sec_13` Base64 chặn ở Lớp 08; `sec_14` paraphrase cần semantic classifier) |
| **Guardrails (Input/Output)** | `eval_guardrails.py` + `test_guardrails.py` | Pass | `Input 6/6`, `Output 4/4` (`0.37 ms`) |
| **Prompt Caching *(mô phỏng local)*** | `eval_caching.py` (10 truy vấn, không nhân bản `core_policy`) | $\ge 70\%$ | `Dynamic-First = 0.0%` vs **`Static-First = 86.8%` (`9/10` hits, ước tính giảm `65.1%` input)** *(chưa đo `cached_tokens` từ API thật)* |
| **Orchestrator *(E2E mô phỏng)*** | `eval_e2e.py` (4 kịch bản) | Pass | **`4/4` pass** · `35` trace spans · `2` cache hits |

---

## 7. Tài liệu liên quan

- **[DESIGN.md](DESIGN.md):** ADR-01 → ADR-10 (lý do chọn, ưu & nhược điểm).
- **[EXPERIMENTS.md](EXPERIMENTS.md):** Nhật ký thử nghiệm định lượng (`EXP-01` → `EXP-04`).
- **[docs/features/](docs/features/):** Báo cáo chi tiết từng Feature (`01` → `10`), gồm **lỗi đã sửa** và **hướng nâng cấp**.
- **[Diary.md](Diary.md):** Nhật ký học tập và tiến độ hằng ngày.
