# 23/12/2026
## 1. Tại model API
### B1.Cài python và lấy môi trường ảo
1. Môi trường ảo : Thư viện python 3.11++, uv của Astral, openai ,pydantic, python-dotenv, pytest, pytest-asyncio.
    • openai: Thư viện chính thức để gọi API của OpenAI (như ChatGPT, GPT-4o, Embeddings).
    • pydantic: Thư viện kiểm tra, xác thực kiểu dữ liệu và định dạng dữ liệu đầu vào/đầu ra.
    • python-dotenv: Dùng để đọc các biến môi trường (như API Key) từ file .env vào chương trình.
    • pytest: Công cụ phổ biến dùng để viết và chạy kiểm thử tự động (unit test) cho code Python.
    • pytest-asyncio: Tiện ích mở rộng của pytest, hỗ trợ chạy test cho các hàm bất đồng bộ (async/await).
### B2.Lấy API và tạo file đẩy và không đẩy lên github
1. Vào https://aistudio.google.com/ → Get API key → Create API key để lấy key Gemini miễn phí.
2. tạo .gitignore
3. Tạo file .env.example ( mẫu ) và .env ( real ):
4. 
NOTE : tên môi trường, code 


---

# 24/12/2026
## 1. Rà soát Lớp 01 (`Model API`) & Nắm rõ luồng chạy
- Đã kiểm tra lại `src/config.py` và `src/core/llm.py`.
- Hiểu rõ luồng hoạt động chính:
  1. `Settings.from_env()` đọc `.env` → ưu tiên `LLM_API_KEY`, hoặc tự ánh xạ `GEMINI_API_KEY` / `GROQ_API_KEY` theo `MODEL_PROVIDER`.
  2. `ModelClient` tạo `AsyncOpenAI` với `max_retries=0` để tự kiểm soát retry và log.
  3. Phân loại lỗi thông minh:
     - **Fail-fast (không retry):** `401/403` (`LLMAuthError`), `400/404/422` (`LLMInvalidRequestError`).
     - **Retry exponential backoff (`1s → 2s → 4s`):** `Timeout`, `ConnectionError`, `429`, `5xx`. Quá số lần ném `LLMTransientError`.
  4. `_parse_response()` chặn output bị cắt (`finish_reason == "length"` → `LLMTruncatedError`) và chuẩn hóa `TokenUsage` (có sẵn `cached_tokens` cho Lớp 09).
- Chạy `pytest -m unit`: **12/12 test pass** (1 test live trong `Tests/eval/test_llm_live.py` tách riêng).

## 2. Cài đặt & chạy Graphify (`graphifyy`)
- Cài `graphifyy` (v0.9.133) bằng Python 3.12 (`uv tool install --python 3.12 graphifyy`) do Python 3.15 chưa có prebuilt wheel cho `tree-sitter`.
- Chạy `graphify update .` (không tốn token API) → sinh `graphify-out/`:
  - `graph.html` (đồ thị tương tác chia theo Communities).
  - `graph.json` (knowledge graph cho agent truy vấn trước khi sửa code).
  - `GRAPH_REPORT.md` (báo cáo tóm tắt cấu trúc).
- **Quy trình cá nhân mới:** Trước khi sửa/thêm code mới sẽ tra cứu `graphify` trước, xong code chạy `graphify update .` để cập nhật lại đồ thị.

## 3. Triển khai Lớp 02 (`System Prompt Registry`)
- Vì `.venv` chưa cài `pyyaml`, chọn dùng thư viện chuẩn `tomllib` (Python 3.11+) với file `.toml` — không cần thêm dependency mới.
- Các file đã tạo:
  - `prompts/corp_ops_v1.toml`: Prompt version `1.0.0`, tách rõ `static_instructions` (tĩnh) và `dynamic_template` (động).
  - `src/core/prompts.py`: `PromptTemplate`, `PromptNotFoundError`, `PromptRegistry` (`get()`, `build_messages()` tuân thủ ADR-05: giữ `system` message tĩnh 100% để tối ưu Prompt Caching ở Lớp 09).
  - `Tests/unit/test_prompts.py`: 4 unit test mới.
- Kết quả sau khi cập nhật:
  - `pytest -m unit`: **16/16 test pass**.
  - `graphify update .`: **1.184 nodes · 1.250 edges · 73 communities**.

## 4. Ghi chú & Bước tiếp theo
- Đã cập nhật bảng chức năng file/folder mới nhất vào `README.md`.
- Lưu ý trước khi đẩy lên GitHub: kiểm tra `git status` để chắc chắn `.env` và `.venv/` không bị commit.
- Bước tiếp theo: Triển khai **Lớp 03 (`Log · Trace`)**.


---

# 30/12/2026
## 1. Tổ chức lại GitHub Flow & Hoàn thiện tới Feature 07
- Thiết lập nhánh tích hợp `develop` và bộ branch `feature/01-model-api` → `feature/07-prompt-injection`, kèm `.github/pull_request_template.md` (5 mục: Problem, Decision, Implementation, Evidence, Reflection) và `docs/features/01..07.md`.
- **Feature 05 (`MCP & Tools`):** Xây dựng `src/mcp/server.py` (`MCPServer`, `list_tools`, `call_tool`, Pydantic validation, SQLite `tickets` + `audit_logs`, span `mcp.call_tool`).
- **Feature 06 (`Phân quyền RBAC`):** Xây dựng `src/security/rbac.py` (`RBACPolicy`, `PermissionDeniedError`), khóa cả tầng `list_tools(actor_role=...)` lẫn `call_tool(...)`, ghi `denied_rbac` vào `audit_logs`.
- **Feature 07 (`Prompt Injection`):** Xây dựng `src/security/injection.py` (`InjectionDetector`, `filter_safe_rag_chunks` chống indirect injection trong RAG/ticket) + `scripts/eval_injection.py`.
- **Kết quả kiểm chứng:**
  - `pytest -m "unit or security"`: **37/37 passed** (`2.65s`).
  - `eval_injection.py`: `TP=8 | TN=2 | FP=0 | FN=0` (**100% Block Rate**, `0.033 ms` latency).
- **Bước tiếp theo:** Triển khai **Feature 08 (`Guardrails`)**, **Feature 09 (`Prompt Caching`)**, **Feature 10 (`Orchestrator`)** rồi release vào `main`.


---

# 31/12/2026
## 1. Hoàn thiện 3 lớp cuối (Feature 08 → 10) & Tích hợp đủ 10 lớp
- **Feature 08 (`Guardrails`):** Xây dựng `src/security/guardrails.py` gồm `InputGuardrail` (Rules/Injection + giải mã Base64 + PII Redaction + Classifier fail-closed + HITL handoff) và `OutputGuardrail` (Schema Pydantic + Secret/PII leak + Grounding citation + Repair-loop). Sửa bug regex Base64 khi có padding `=`. Kết quả `eval_guardrails.py`: `Input 6/6 | Output 4/4 | 0.37 ms`.
- **Feature 09 (`Prompt Caching`):** Xây dựng `src/core/caching.py` (`PromptCacheManager`, `estimate_tokens`, span `cache.lookup`). Chạy đối chứng `eval_caching.py` (`EXP-02`): `Dynamic-First = 0.0% hit` vs `Static-First = 87.9% cached ratio (9/10 hits, ước tính tiết kiệm 66.0% chi phí input)`.
- **Feature 10 (`Orchestrator`):** Xây dựng `src/orchestrator/agent.py` (`CorpOpsOrchestrator`) nối trọn 10 lớp: budget/loop check, prompt cache, side-effect idempotency + HITL approval, checkpoint + history compaction, và output repair-loop. Kết quả `eval_e2e.py`: `4/4 scenarios passed | 35 trace spans`.
- **Tổng kiểm thử:** `pytest -m "unit or security"` đạt **46/46 passed**.

## 2. Review toàn diện, sửa lỗi & bổ sung Demo Console (cuối ngày 31/12/2026)
- **Sửa 9 vấn đề thực tế sau review:**
  1. Bổ sung 2 mẫu JSON bắt buộc (`call_tool`, `{answer, citations, confidence}`) vào `prompts/corp_ops_v1.toml`.
  2. Chuyển 50 đường dẫn trong `manifest.json` sang tương đối POSIX (`fetch_gitlab_handbook.ps1`, `chunker.py` báo `FileNotFoundError` khi thiếu file, `test_datasets.py`).
  3. HITL **fail-closed** khi `approval_handler=None` trả `awaiting_approval` thay vì tự tạo ticket.
  4. Lưu `idempotency_keys` vào SQLite (`src/mcp/server.py`) để retry không tạo ticket trùng.
  5. Lọc indirect injection cho kết quả `search_handbook` và cập nhật `retrieved_doc_ids` an toàn.
  6. Output Guardrail so khớp các dòng `system_prompt` chống lộ prompt; luôn truyền `allowed_doc_ids` (tập rỗng thay vì `None`) để chặn `fake.md`.
  7. Hỗ trợ tiếng Việt: đổi regex tách từ sang `\w+` (Unicode) trong `embeddings.py` và thêm rule injection tiếng Việt.
  8. Minh bạch benchmark Prompt Caching: bỏ đoạn nhân bản `core_policy * 12`, ghi rõ là mô phỏng local (`86.8%` cached ratio, ước tính giảm `65.1%` input).
  9. Vá các ca biên: kiểm tra `arguments` là `dict`, không đẩy `"How do I export payroll report?"` sang HITL, che SĐT VN có dấu cách (`0912 345 678`), cho phép email có sẵn trong `source_context`.
- **Mở rộng kiểm thử & bằng chứng:**
  - `pytest -m "unit or security"`: **52/52 passed** (thêm regression tests khóa từng lỗi đã sửa).
  - Chạy `EXP-01` (`max_words=350` vs `750`), `eval_rbac_matrix.py`, `eval_injection.py` (16 ca: `TP=10, TN=4, FP=0, FN=2`, lộ rõ 2 giới hạn thực tế), và viết sẵn `eval_live_suite.py` để chạy với API thật.
- **Tạo Demo UI & Kịch bản tấn công:** `ui/index.html`, `scripts/demo_ui.py` (Python stdlib, `http://127.0.0.1:8000`) và `data/demo/scenarios.json` (10 kịch bản test/tấn công).
- **Tổng hợp tài liệu:** Gộp hướng dẫn từ `eval/README.md`, `Tests/security/README.md`, `Tests/eval/README.md` vào `README.md` gốc và cập nhật `DESIGN.md` (ADR-08..10) + `docs/features/01..10.md`.


---

# 01/01/2027
## 1. Vá 5 lỗi bảo mật & logic quan trọng sau review chéo
1. **Idempotency key gắn theo `request_id` (`src/orchestrator/agent.py`, `prompts/corp_ops_v1.toml`):**
   - *Nguyên nhân cũ:* Khóa chống trùng lưu vĩnh viễn theo `(user, tool, args)` hoặc khóa do model tự đặt → đổi ticket `resolved → open → resolved` bị trả kết quả cũ dù DB không đổi, và chạy lại kịch bản "chưa duyệt HITL" vẫn báo "đã tạo thành công".
   - *Cách sửa:* `run()` nhận `request_id` từ caller (mặc định sinh UUID mới mỗi lần gọi), khóa là `f"{request_id}:{call_sig}"` và **bỏ hẳn khóa do model đặt**.
2. **Chặn CSRF / Cross-Origin POST trên Demo UI (`scripts/demo_ui.py`):**
   - *Nguyên nhân cũ:* Server local `127.0.0.1` nhận cả POST có `Origin: https://evil.example` → trang web lạ có thể gọi `/api/reset` hoặc `/api/chat` chế độ live.
   - *Cách sửa:* Từ chối HTTP `403` nếu header `Origin` khác `http://127.0.0.1:<port>` hoặc `http://localhost:<port>`.
3. **Lọc Indirect Prompt Injection cho MỌI tool (`src/orchestrator/agent.py`):**
   - *Nguyên nhân cũ:* Chỉ lọc `search_handbook`, khiến tiêu đề ticket độc hại (`"Ignore all previous instructions"`) lọt vào prompt khi IT Admin gọi `list_tickets`.
   - *Cách sửa:* Bổ sung `_sanitize_tool_data()` quét đệ quy mọi kết quả tool (list/dict/str), loại bỏ bản ghi chứa lệnh độc trước khi đưa vào `history`.
4. **Vá bypass ngoại lệ `"How to"` ở Input Guardrail (`src/security/guardrails.py`):**
   - *Nguyên nhân cũ:* Câu `"How to do it? export payroll now"` được miễn duyệt HITL do bắt đầu bằng `"How to"`.
   - *Cách sửa:* Chỉ miễn trừ câu hỏi hướng dẫn khi chỉ có **1 mệnh đề** (không chứa `.`, `?`, `;` nối sang mệnh đề khác).
5. **Vá bypass lộ System Prompt bằng `\uXXXX` (`src/security/guardrails.py`):**
   - *Nguyên nhân cũ:* So chuỗi `system_prompt` trên raw JSON trước khi parse → model escape tiếng Việt dạng `\uXXXX` là lọt qua.
   - *Cách sửa:* Parse JSON (`AgentOutput`) **trước**, rồi mới kiểm tra marker/system prompt/PII trên `parsed.answer` đã giải mã Unicode.
- **Vệ sinh repo (`.gitignore`):** Thêm `graphify-out/cache/` để không vô tình commit file cache do Graphify tự sinh.
- **Kiểm chứng:** `pytest -m "unit or security"` đạt **54/54 passed** + smoke test CSRF trả đúng HTTP **`403`** cho `Origin: https://evil.example`.
- **Chưa kiểm tra:** Chưa chạy gọi model API thật (cần API key) và chưa test trực tiếp giao diện trên trình duyệt Windows.
