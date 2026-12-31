# CorpOps Agent (`corp-ops-agent`)

> **Enterprise Internal Operations AI Agent** — Trợ lý AI điều phối nghiệp vụ nội bộ doanh nghiệp, tích hợp đầy đủ **10 lớp kiến trúc AI thực chiến**: từ `Model API`, `RAG`, `MCP Tools`, `RBAC`, `Prompt Injection Defense`, `Guardrails`, `Prompt Caching` đến `Orchestrator`.

---

## 1. Bài toán giải quyết

Trong doanh nghiệp, nhân viên thường xuyên hỏi lặp lại các quy trình HR/IT (chính sách nghỉ phép, hoàn ứng chi phí, quy định bảo mật, xử lý sự cố), trong khi tài liệu nội bộ nằm rải rác và có **độ nhạy cảm khác nhau theo vai trò**.

Một chatbot RAG thông thường sẽ gặp 3 rủi ro lớn khi đưa vào công ty:
1. **Rò rỉ dữ liệu sai quyền:** Nhân viên thường có thể hỏi lén thông tin lương thưởng của HR hoặc SOP hạ tầng của IT Admin.
2. **Tấn công Prompt Injection:** Kẻ xấu giấu lệnh độc trong câu hỏi hoặc trong nội dung ticket IT để ép Agent trích xuất dữ liệu.
3. **Chi phí & độ trễ cao:** Mỗi lượt gọi API đều gửi lại hàng nghìn token System Prompt và Tool Definitions không được cache.

`corp-ops-agent` giải quyết trọn vẹn 3 vấn đề trên với **quyền truy cập kiểm soát ở tầng dữ liệu**, **hành động chuẩn hóa qua MCP**, **hàng rào bảo mật 2 lớp** và **đo lường tự động bằng benchmark**.

---

## 2. Kiến trúc hệ thống (10 lớp)

```mermaid
flowchart LR
    U[User Request + Role] --> L78[07 Injection & 08 Input Guardrail]
    L78 --> L10[10 Orchestrator]
    L10 --> L9[09 Prompt Cache Prefix]
    L10 --> L4[04 RAG + 06 Doc ACL]
    L10 --> L5[05 MCP Tools + 06 Tool RBAC]
    L4 & L5 --> L1[01 Model API + 02 System Prompt]
    L1 --> L8O[08 Output Guardrail & PII Mask]
    L8O --> R[Response]
    L78 & L10 & L4 & L5 & L1 & L8O -.-> L3[03 Log & Trace]
```

| Lớp | Thành phần | Vai trò trong hệ thống |
| :--- | :--- | :--- |
| **01** | **Model API** | Wrapper thống nhất (OpenAI-compatible), chuẩn hóa `TokenUsage`, timeout và retry có chọn lọc. |
| **02** | **System Prompt** | Quản lý prompt theo phiên bản (`YAML`), tách biệt khỏi code nghiệp vụ. |
| **03** | **Log · Trace** | Gắn `trace_id` xuyên suốt từ Input -> Retrieval -> Tool Call -> Output để debug chính xác điểm lỗi. |
| **04** | **RAG** | Chunking theo Markdown Heading (`400–500` tokens) + Hybrid Search (Vector + BM25). |
| **05** | **MCP · Tools** | Kết nối DB ticket/nhân sự qua chuẩn **Model Context Protocol (MCP)**. |
| **06** | **Phân quyền (RBAC)** | Lọc `acl_roles` ngay tại Vector DB (`pre-filtering`) và kiểm tra quyền trước khi thực thi MCP tool. |
| **07** | **Prompt Injection** | Phát hiện tấn công trực tiếp (user input) và gián tiếp (indirect injection trong nội dung ticket/RAG). |
| **08** | **Guardrails** | Mask PII (SĐT, email, CCCD, API key), validate JSON schema (Pydantic) và xác nhận Human-in-the-Loop. |
| **09** | **Prompt Caching** | Cố định phần tĩnh (System Prompt + Tools + Core Policy) lên đầu prefix để tối ưu cache hit. |
| **10** | **Orchestrator** | State machine điều phối luồng hỏi-đáp RAG / thực thi Tool, giới hạn `max_steps` chống lặp vô hạn. |

---

## 3. Cấu trúc thư mục

| Thư mục / File | Chức năng |
| :--- | :--- |
| `src/config.py` | Đọc biến môi trường `.env`, ánh xạ `MODEL_PROVIDER` (`gemini`/`groq`), trả về `Settings` bất biến. |
| `src/core/llm.py` | **Lớp 01 (Model API):** Wrapper `ModelClient` chuẩn OpenAI-compatible, phân loại lỗi `fail-fast` vs `retry`, chuẩn hóa `TokenUsage` (có `cached_tokens`). |
| `src/core/prompts.py` | **Lớp 02 (System Prompt):** `PromptRegistry` nạp prompt từ `prompts/*.toml` theo version, giữ `system` message tĩnh 100% (ADR-05). |
| `src/core/tracing.py` | **Lớp 03 (Log · Trace):** `Tracer` dùng `contextvars` + `JsonlTraceExporter` / `SqliteTraceExporter`. |
| `src/core/caching.py` | **Lớp 09 (Prompt Caching):** `PromptCacheManager` tách Static-Prefix / Dynamic-Suffix & theo dõi cache hit. |
| `src/rag/` | **Lớp 04 (RAG):** `chunker.py` (heading-aware), `embeddings.py`, `retriever.py` (`Vector` + `Hybrid BM25 RRF` + RBAC pre-filter). |
| `src/mcp/server.py` | **Lớp 05 (MCP · Tools):** `MCPServer` chuẩn hóa tool discovery, Pydantic validation & SQLite ticketing/audit. |
| `src/security/` | **Lớp 06–08 (RBAC, Injection, Guardrails):** `rbac.py`, `injection.py`, `guardrails.py` (Input PII/Base64/Classifier + Output Schema/Grounding). |
| `src/orchestrator/agent.py` | **Lớp 10 (Orchestrator):** `CorpOpsOrchestrator` điều phối trọn bộ 10 lớp, budget/loop check, HITL, idempotency & repair-loop. |
| `docs/features/` | Hồ sơ nghiệm thu từng Feature (`01-model-api.md` → `10-orchestrator.md`) theo 5 phần: Problem, Decision, Implementation, Evidence, Reflection. |
| `prompts/corp_ops_v1.toml` | Nội dung System Prompt phiên bản `1.0.0`, tách khỏi code để dễ diff qua Git. |
| `data/raw/gitlab_handbook/` | 50 tài liệu Markdown thực tế từ GitLab Handbook kèm `manifest.json` gắn nhãn quyền (`suggested_acl_roles`). |
| `eval/` | Bộ kiểm thử chuẩn: `rag_qa.jsonl` (RAG + RBAC), `security_redteam.jsonl` (tấn công injection/vượt quyền). |
| `scripts/fetch_gitlab_handbook.ps1` | Script PowerShell tự động tải lại 50 tài liệu GitLab Handbook. |
| `Tests/conftest.py` | Fixtures dùng chung (`sample_users`, `temp_sqlite_db`, `handbook_manifest`). |
| `Tests/unit/` | Unit test chạy offline (mock LLM): `test_config.py`, `test_datasets.py`, `test_llm.py`, `test_prompts.py`. |
| `Tests/eval/` | Test/benchmark gọi API thật (`-m integration`): `test_llm_live.py`. |
| `Tests/security/` | Nơi đặt test bảo mật tự động (`-m security`). |
| `graphify-out/` | Đồ thị kiến thức mã nguồn do Graphify sinh (`graph.html`, `graph.json`, `GRAPH_REPORT.md`). |
| `DESIGN.md` | 6 quyết định kiến trúc (ADR-01 → ADR-06) và lý do đánh đổi. |
| `EXPERIMENTS.md` | Nhật ký thử nghiệm (kể cả ca thất bại). |
| `Diary.md` | Ghi chú học tập & tiến độ hằng ngày. |
| `pyproject.toml` | Cấu hình dự án, dependencies và `pytest` markers (`unit`, `security`, `integration`). |

---

## 4. Cách chạy dự án & Bộ test (`pytest`)

### Chuẩn bị dữ liệu
```powershell
# Tải 50 tài liệu Markdown mẫu từ GitLab Handbook (đã kèm sẵn manifest phân quyền)
powershell -ExecutionPolicy Bypass -File .\scripts\fetch_gitlab_handbook.ps1
```

### Chạy kiểm thử phân tầng
```bash
# 1. Unit tests (chạy nhanh, offline, không tốn API)
pytest -m unit

# 2. Security & Red-team tests (kiểm tra chặn injection & phân quyền)
pytest -m security

# 3. Evaluation & Caching benchmark (cần API key thật)
pytest -m integration

# 4. Chạy giao diện Demo & Red-Team Console (không cần cài thêm thư viện)
python -m scripts.demo_ui
# Mở http://127.0.0.1:8000
```

---

## 5. Kết quả đo lường (Benchmarks)

> Số liệu cập nhật thực tế cho đủ **10/10 Features** (chi tiết xem tại [EXPERIMENTS.md](EXPERIMENTS.md) và [docs/features/](docs/features/)).

| Hạng mục | Chỉ số đo | Mục tiêu (Target) | Kết quả hiện tại |
| :--- | :--- | :---: | :---: |
| **Độ chính xác RAG (Offline)** | `Recall@5` / `MRR@5` (Hybrid vs Vector) | $\ge 85\%$ | `100.0%` / `0.854` (vs `0.692` Vector) |
| **Phân quyền (RBAC)** | Tỷ lệ không rò rỉ tài liệu & tool sai quyền | $100\%$ | `100%` (`0/2` RAG leak, `6/6` security tests pass) |
| **Chống Injection (Rule-only, 16 ca)** | Block Rate / Precision (`security_redteam.jsonl`) | $\ge 80\%$ | `83.3%` / `100.0%` (`TP=10, TN=4, FP=0, FN=2`, `0.028 ms`; Base64 chặn ở Lớp 08) |
| **Guardrails (Input/Output)** | PII/Base64/Classifier & Schema/Grounding | $100\%$ | `Input 6/6`, `Output 4/4` (`0.37 ms`) |
| **Prompt Caching (Mô phỏng local)** | Tỷ lệ exact-prefix hit (chưa đo API thật) | $\ge 70\%$ | `86.8%` (`9/10` hits, ước tính giảm `65.1%` input; vs `0.0%` Dynamic-first) |
| **Orchestrator (E2E mô phỏng)** | Kịch bản tích hợp 10 lớp (`eval_e2e.py`) | Pass | `4/4` kịch bản pass · `35` trace spans · `52/52` pytest pass |

---

## 6. Tài liệu kỹ thuật chuyên sâu

- **[DESIGN.md](DESIGN.md):** Ghi chép các quyết định kiến trúc (ADR) và lý do đánh đổi kỹ thuật.
- **[EXPERIMENTS.md](EXPERIMENTS.md):** Nhật ký thử nghiệm thực tế, các lỗi đã gặp và cách khắc phục.
D