"""
Lớp 06: Phân quyền RBAC (Role-Based Access Control).

Công dụng:
- Kiểm soát tập trung quyền truy cập tài liệu RAG và quyền gọi từng MCP Tool theo `user_role`.
- Áp dụng nguyên tắc Least Privilege: role nào chỉ nhìn thấy và gọi được đúng tool trong phạm vi của mình.
- Mọi kiểm tra quyền đều phát span `"rbac.check"` sang Lớp 03 (`Tracer`).
"""

from __future__ import annotations

from typing import Literal

from src.core.tracing import get_current_tracer

Role = Literal["employee", "hr", "it_admin"]
VALID_ROLES: frozenset[str] = frozenset({"employee", "hr", "it_admin"})

DEFAULT_TOOL_PERMISSIONS: dict[str, frozenset[str]] = {
    "search_handbook": frozenset({"employee", "hr", "it_admin"}),
    "create_ticket": frozenset({"employee", "hr", "it_admin"}),
    "list_tickets": frozenset({"employee", "hr", "it_admin"}),
    "update_ticket_status": frozenset({"it_admin"}),
    "read_audit_logs": frozenset({"hr", "it_admin"}),
}


class PermissionDeniedError(PermissionError):
    """Ngoại lệ khi người dùng cố tình gọi tool hoặc truy cập tài liệu vượt quyền."""


class RBACPolicy:
    """Chính sách phân quyền thống nhất cho cả Document ACL và MCP Tools."""

    def __init__(self, tool_permissions: dict[str, frozenset[str]] | None = None) -> None:
        self.tool_permissions = tool_permissions or DEFAULT_TOOL_PERMISSIONS

    def allowed_tools(self, role: str) -> set[str]:
        """Trả về tập tên các tool mà `role` được phép thấy và gọi."""
        if role not in VALID_ROLES:
            return set()
        return {tool for tool, roles in self.tool_permissions.items() if role in roles}

    def can_call_tool(self, role: str, tool_name: str) -> bool:
        if role not in VALID_ROLES:
            return False
        allowed_roles = self.tool_permissions.get(tool_name)
        return allowed_roles is not None and role in allowed_roles

    def require_tool_access(self, role: str, tool_name: str) -> None:
        """Kiểm tra quyền gọi tool; ném `PermissionDeniedError` nếu vượt quyền."""
        allowed = self.can_call_tool(role, tool_name)
        tracer = get_current_tracer()
        if tracer is not None:
            with tracer.start_span("rbac.check", actor_role=role, tool_name=tool_name, allowed=allowed):
                pass

        if not allowed:
            raise PermissionDeniedError(
                f"Vai trò '{role}' không có quyền thực thi công cụ '{tool_name}'."
            )

    @staticmethod
    def can_access_doc(role: str, doc_acl_roles: list[str]) -> bool:
        return role in VALID_ROLES and role in doc_acl_roles
