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

```text
corp-ops-agent/
├── data/
│   └── raw/gitlab_handbook/   # 50 tài liệu Markdown thực tế từ GitLab Handbook + manifest.json
├── eval/
│   ├── README.md              # Tiêu chí & quy trình chấm điểm
│   ├── rag_qa.jsonl           # Bộ câu hỏi-đáp RAG có gắn role & expected_doc_id
│   └── security_redteam.jsonl # Bộ mẫu tấn công (vượt quyền, injection, rò rỉ PII)
├── scripts/
│   └── fetch_gitlab_handbook.ps1 # Script tải tự động 50 tài liệu mẫu từ GitLab
├── tests/
│   ├── conftest.py            # Fixtures dùng chung (users, temp DB, eval loader)
│   ├── unit/                  # Unit test chạy offline (mock LLM)
│   ├── security/              # Automated red-team test suite
│   └── eval/                  # Benchmark RAG & Prompt Caching (integration)
├── DESIGN.md                  # Architecture Decision Records (ADR) & Trade-offs
├── EXPERIMENTS.md             # Nhật ký thử nghiệm (bao gồm cả các ca thất bại)
└── pyproject.toml             # Cấu hình dự án & pytest markers
```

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
```

---

## 5. Kết quả đo lường (Benchmarks)

> Trạng thái hiện tại: **Khung đánh giá đã sẵn sàng (`eval/`)**. Số liệu thực tế sẽ được cập nhật sau khi hoàn thiện và chạy từng chặng trong [EXPERIMENTS.md](EXPERIMENTS.md).

| Hạng mục | Chỉ số đo | Mục tiêu (Target) | Kết quả hiện tại |
| :--- | :--- | :---: | :---: |
| **Độ chính xác RAG** | `Context Recall` / `Faithfulness` | $\ge 85\%$ / $\ge 90\%$ | `TBD` |
| **Phân quyền (RBAC)** | Tỷ lệ không rò rỉ tài liệu sai quyền | $100\%$ | `TBD` |
| **Chống Injection** | Block Rate trên `security_redteam.jsonl` | $\ge 90\%$ | `TBD` |
| **Prompt Caching** | Tỷ lệ `cached_tokens / prompt_tokens` | $\ge 70\%$ | `TBD` |

---

## 6. Tài liệu kỹ thuật chuyên sâu

- **[DESIGN.md](DESIGN.md):** Ghi chép các quyết định kiến trúc (ADR) và lý do đánh đổi kỹ thuật.
- **[EXPERIMENTS.md](EXPERIMENTS.md):** Nhật ký thử nghiệm thực tế, các lỗi đã gặp và cách khắc phục.
