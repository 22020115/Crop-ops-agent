# Feature 05 — MCP & Tools (`feature/05-mcp-tools`)

## 1. Problem
AI Agent cần tương tác với hệ thống nội bộ (tạo ticket IT, tra cứu trạng thái, tìm tài liệu) thông qua một giao thức chuẩn để khám phá tool (`list_tools`), kiểm tra schema đầu vào và ghi vết audit.

## 2. Decision
- Xây dựng `MCPServer` theo chuẩn khám phá + thực thi MCP (**ADR-04**), dùng Pydantic sinh `input_schema` JSON Schema tự động và validate tham số trước khi chạm DB.
- Mọi lượt gọi tool (thành công, sai tham số, hay không tồn tại) đều ghi vào bảng `audit_logs` trong SQLite và phát span `"mcp.call_tool"` sang Lớp 03 (`Tracer`).

## 3. Implementation
- `src/mcp/server.py`: `MCPToolDefinition`, `MCPToolResult`, `MCPServer`, `create_corp_ops_mcp_server()` với 4 tools: `create_ticket`, `list_tickets`, `update_ticket_status`, `search_handbook`.
- `Tests/unit/test_mcp_tools.py`.

## 4. Evidence
- `pytest -m unit`: **28/28 passed** (trong đó `test_mcp_tools.py` có 4 test kiểm tra JSON schema discovery, vòng đời ticket + `audit_logs`, lỗi validation / unknown tool, và trace span `"mcp.call_tool"`).

## 5. Reflection (Learning & Limitations)
- **Đạt được:** Tách biệt hoàn toàn logic công cụ khỏi LLM client, đảm bảo mọi tham số từ LLM đều qua Pydantic validation trước khi vào SQLite.
- **Hạn chế:** Ở Feature 05, `update_ticket_status` chưa có lớp chặn phân quyền tập trung theo role (sẽ được khóa chặt ở **Feature 06 — RBAC**).
