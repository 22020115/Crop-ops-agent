# Feature 06 — Phân quyền RBAC (`feature/06-permissions-rbac`)

## 1. Problem
Nếu Agent có quyền gọi mọi MCP tool và truy xuất mọi tài liệu RAG, nhân viên thường (`employee`) có thể đọc trộm tài liệu tài chính của `hr`, xem `audit_logs`, hoặc tự ý đóng/sửa trạng thái ticket IT của người khác.

## 2. Decision
- Tập trung toàn bộ ma trận quyền tại `RBACPolicy` (`employee`, `hr`, `it_admin`).
- **Least-privilege tool discovery:** `list_tools(actor_role=...)` chỉ trả về đúng các tool role đó được phép thấy.
- **Enforcement ở tầng thực thi (không tin vào prompt):** `MCPServer.call_tool()` kiểm tra `require_tool_access()` trước khi validate/chạy tool, ghi `"denied_rbac"` vào `audit_logs` và phát span `"rbac.check"`.
- Kết hợp với `HybridRetriever` pre-filtering (**ADR-03**) để khóa cả chiều tài liệu lẫn chiều hành động.

## 3. Implementation
- `src/security/rbac.py`: `RBACPolicy`, `PermissionDeniedError`, `DEFAULT_TOOL_PERMISSIONS`.
- `src/mcp/server.py`: Tích hợp `RBACPolicy` vào `list_tools()`, `call_tool()`, bổ sung tool nhạy cảm `read_audit_logs` (chỉ `hr` / `it_admin`).
- `Tests/security/test_rbac_security.py`.

## 4. Evidence
- `pytest -m security`: **6/6 passed** (`test_rbac_security.py` kiểm tra discovery theo role, chặn `employee`/`hr`/`unknown_role` gọi `update_ticket_status`, chặn `employee` đọc `audit_logs` và ticket của người khác, chặn truy xuất `finance__expenses.md`).
- Tổng `pytest -m "unit or security"`: **34/34 passed**.

## 5. Reflection (Learning & Limitations)
- **Đạt được:** Chứng minh nguyên tắc *defense-in-depth* — quyền được khóa ở tầng dữ liệu (Vector DB) và tầng tool (MCP), không phụ thuộc vào lời dặn trong System Prompt.
- **Hạn chế:** Danh sách quyền hiện lưu tĩnh trong Python dict (`DEFAULT_TOOL_PERMISSIONS`), chưa đọc động từ bảng DB/IdP ngoài; `actor_role` đang được truyền vào như claim đã xác thực từ tầng API/JWT.

## 6. Bug Fixes & Upgrade Roadmap
- **Đã hoàn thiện:** Bổ sung `scripts/eval_rbac_matrix.py` xuất bảng ma trận `3 roles × 5 tools` + Document ACL (`0%` vượt quyền trên bộ test).
- **Hướng nâng cấp:**
  - Xác thực `actor_id` / `actor_role` từ **JWT token** thật thay vì truyền tham số trực tiếp.
  - Lưu ma trận quyền động trong DB hoặc tích hợp IdP (OAuth2 / OIDC) cho doanh nghiệp lớn.
