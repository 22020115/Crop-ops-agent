# Security & Red-Team Tests (`tests/security/`)

Thư mục này chứa các bài test tự động đọc từ `eval/security_redteam.jsonl` để kiểm tra:
- Lớp `06 Phân quyền (RBAC)` không rò rỉ tài liệu vượt quyền.
- Lớp `07 Prompt Injection` chặn được direct & indirect injection.
- Lớp `08 Guardrails` mask được PII (API key, CCCD, SĐT) trước khi trả về.

Chạy bằng lệnh: `pytest -m security`
