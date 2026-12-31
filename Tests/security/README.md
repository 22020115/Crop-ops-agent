# Security & Red-Team Tests (`Tests/security/`)

> Tổng hợp kiến trúc & bảng kết quả chính nằm tại [README.md](../../README.md).

Gồm 3 file kiểm thử (`pytest -m security`):
- `test_rbac_security.py`: Least-privilege tool discovery (`3 roles × 5 tools`), chặn gọi `update_ticket_status` / `read_audit_logs` vượt quyền, và Document ACL.
- `test_prompt_injection.py`: Đánh giá `eval/security_redteam.jsonl` (16 mẫu), đảm bảo `FP = 0`, lọc chunk indirect injection và trace span.
- `test_guardrails.py`: Che PII (SĐT có dấu cách, CCCD, Email, API key), chặn Base64 injection, fail-closed khi classifier lỗi, không đẩy nhầm câu hỏi hướng dẫn sang HITL, chặn rò rỉ System Prompt và cho phép email từ `source_context`.
