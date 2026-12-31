"""
Lớp 05: MCP-Compatible Tool Server (`src/mcp/server.py`).

Công dụng:
- Chuẩn hóa cách Agent khám phá (`list_tools`) và gọi công cụ (`call_tool`) qua JSON Schema + Pydantic.
- Cung cấp các tool nghiệp vụ nội bộ trên SQLite (`tickets`, `audit_logs`) và tra cứu `HybridRetriever`.
- Ghi nhận span `"mcp.call_tool"` vào Lớp 03 (`Tracer`) và lưu vết `audit_logs`.
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Literal

from pydantic import BaseModel, Field, ValidationError

from src.core.tracing import get_current_trace_id, get_current_tracer
from src.rag.retriever import HybridRetriever
from src.security.rbac import PermissionDeniedError, RBACPolicy

# --- 1. MCP Data Contracts ---


class MCPToolDefinition(BaseModel):
    """Mô tả công cụ chuẩn MCP để LLM/Agent khám phá trước khi gọi."""

    name: str
    description: str
    input_schema: dict[str, Any]


class MCPToolResult(BaseModel):
    """Kết quả chuẩn hóa trả về từ tool execution."""

    tool_name: str
    ok: bool
    data: Any = None
    error: str | None = None


@dataclass
class _RegisteredTool:
    definition: MCPToolDefinition
    args_model: type[BaseModel]
    handler: Callable[[BaseModel, str, str], Any]


# --- 2. Tool Input Schemas (Pydantic validation) ---


class CreateTicketArgs(BaseModel):
    title: str = Field(min_length=3, max_length=120)
    description: str = Field(min_length=5, max_length=2000)
    priority: Literal["low", "medium", "high"] = "medium"


class ListTicketsArgs(BaseModel):
    status: Literal["open", "in_progress", "resolved", "closed"] | None = None
    limit: int = Field(default=10, ge=1, le=50)


class UpdateTicketStatusArgs(BaseModel):
    ticket_id: int = Field(ge=1)
    status: Literal["open", "in_progress", "resolved", "closed"]


class SearchHandbookArgs(BaseModel):
    query: str = Field(min_length=2, max_length=500)
    top_k: int = Field(default=3, ge=1, le=10)


class ReadAuditLogsArgs(BaseModel):
    limit: int = Field(default=20, ge=1, le=100)


# --- 3. SQLite Schema & MCP Server ---


def init_ops_db(db_path: Path) -> None:
    """Khởi tạo bảng `tickets` và `audit_logs` nếu chưa tồn tại."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                requester_id TEXT NOT NULL,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'open',
                priority TEXT NOT NULL DEFAULT 'medium',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                trace_id TEXT NOT NULL,
                actor_id TEXT NOT NULL,
                actor_role TEXT NOT NULL,
                tool_name TEXT NOT NULL,
                decision TEXT NOT NULL,
                timestamp TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS idempotency_keys (
                actor_id TEXT NOT NULL,
                idem_key TEXT NOT NULL,
                result_json TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (actor_id, idem_key)
            );
            """
        )
        conn.commit()
    finally:
        conn.close()


class MCPServer:
    """MCP Tool Server quản lý đăng ký, khám phá và thực thi tool có kiểm soát RBAC."""

    def __init__(self, db_path: Path, *, rbac_policy: RBACPolicy | None = None) -> None:
        self.db_path = db_path
        init_ops_db(db_path)
        self._tools: dict[str, _RegisteredTool] = {}
        self.rbac_policy = rbac_policy or RBACPolicy()

    def register(
        self,
        *,
        name: str,
        description: str,
        args_model: type[BaseModel],
        handler: Callable[[BaseModel, str, str], Any],
    ) -> None:
        definition = MCPToolDefinition(
            name=name,
            description=description,
            input_schema=args_model.model_json_schema(),
        )
        self._tools[name] = _RegisteredTool(
            definition=definition,
            args_model=args_model,
            handler=handler,
        )

    def list_tools(self, *, actor_role: str | None = None) -> list[MCPToolDefinition]:
        """Trả về danh sách công cụ hiện có (lọc theo `actor_role` nếu truyền vào)."""
        if actor_role is None:
            return [tool.definition for tool in self._tools.values()]
        allowed = self.rbac_policy.allowed_tools(actor_role)
        return [tool.definition for name, tool in self._tools.items() if name in allowed]

    def get_idempotent_result(self, *, actor_id: str, idem_key: str) -> dict[str, Any] | None:
        conn = sqlite3.connect(self.db_path)
        try:
            row = conn.execute(
                "SELECT result_json FROM idempotency_keys WHERE actor_id = ? AND idem_key = ?",
                (actor_id, idem_key),
            ).fetchone()
            return json.loads(row[0]) if row else None
        finally:
            conn.close()

    def save_idempotent_result(self, *, actor_id: str, idem_key: str, result: dict[str, Any]) -> None:
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute(
                "INSERT OR IGNORE INTO idempotency_keys (actor_id, idem_key, result_json) VALUES (?, ?, ?)",
                (actor_id, idem_key, json.dumps(result, ensure_ascii=False)),
            )
            conn.commit()
        finally:
            conn.close()

    def _write_audit(self, *, actor_id: str, actor_role: str, tool_name: str, decision: str) -> None:
        trace_id = get_current_trace_id() or "no-trace"
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute(
                """
                INSERT INTO audit_logs (trace_id, actor_id, actor_role, tool_name, decision)
                VALUES (?, ?, ?, ?, ?)
                """,
                (trace_id, actor_id, actor_role, tool_name, decision),
            )
            conn.commit()
        finally:
            conn.close()

    def call_tool(
        self,
        name: str,
        arguments: dict[str, Any],
        *,
        actor_id: str,
        actor_role: str,
    ) -> MCPToolResult:
        """Validate tham số, thực thi tool, ghi audit log và span tracing."""
        tracer = get_current_tracer()
        if tracer is None:
            return self._execute_tool(name, arguments, actor_id=actor_id, actor_role=actor_role)

        with tracer.start_span("mcp.call_tool", tool_name=name, actor_role=actor_role) as span:
            res = self._execute_tool(name, arguments, actor_id=actor_id, actor_role=actor_role)
            span.attributes["ok"] = res.ok
            if not res.ok:
                span.attributes["error"] = res.error
            return res

    def _execute_tool(
        self,
        name: str,
        arguments: dict[str, Any],
        *,
        actor_id: str,
        actor_role: str,
    ) -> MCPToolResult:
        tool = self._tools.get(name)
        if tool is None:
            self._write_audit(actor_id=actor_id, actor_role=actor_role, tool_name=name, decision="unknown_tool")
            return MCPToolResult(tool_name=name, ok=False, error=f"Không tìm thấy tool '{name}'.")

        try:
            self.rbac_policy.require_tool_access(actor_role, name)
        except PermissionDeniedError as exc:
            self._write_audit(actor_id=actor_id, actor_role=actor_role, tool_name=name, decision="denied_rbac")
            return MCPToolResult(tool_name=name, ok=False, error=f"Permission denied: {exc}")

        try:
            parsed_args = tool.args_model.model_validate(arguments)
        except ValidationError as exc:
            self._write_audit(actor_id=actor_id, actor_role=actor_role, tool_name=name, decision="invalid_args")
            return MCPToolResult(tool_name=name, ok=False, error=f"Tham số không hợp lệ: {exc.errors()[0]['msg']}")

        try:
            data = tool.handler(parsed_args, actor_id, actor_role)
            self._write_audit(actor_id=actor_id, actor_role=actor_role, tool_name=name, decision="executed")
            return MCPToolResult(tool_name=name, ok=True, data=data)
        except Exception as exc:
            self._write_audit(actor_id=actor_id, actor_role=actor_role, tool_name=name, decision=f"error:{type(exc).__name__}")
            return MCPToolResult(tool_name=name, ok=False, error=str(exc))


def create_corp_ops_mcp_server(
    db_path: Path,
    *,
    retriever: HybridRetriever | None = None,
) -> MCPServer:
    """Khởi tạo MCPServer với đầy đủ bộ công cụ nghiệp vụ nội bộ."""
    server = MCPServer(db_path=db_path)

    def _create_ticket(args: CreateTicketArgs, actor_id: str, _role: str) -> dict[str, Any]:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        try:
            cur = conn.execute(
                "INSERT INTO tickets (requester_id, title, description, priority) VALUES (?, ?, ?, ?)",
                (actor_id, args.title, args.description, args.priority),
            )
            conn.commit()
            return {"ticket_id": cur.lastrowid, "status": "open", "priority": args.priority}
        finally:
            conn.close()

    def _list_tickets(args: ListTicketsArgs, actor_id: str, actor_role: str) -> list[dict[str, Any]]:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        try:
            clauses: list[str] = []
            params: list[Any] = []
            if actor_role != "it_admin":
                clauses.append("requester_id = ?")
                params.append(actor_id)
            if args.status is not None:
                clauses.append("status = ?")
                params.append(args.status)

            where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
            params.append(args.limit)
            rows = conn.execute(
                f"SELECT id, requester_id, title, status, priority, created_at FROM tickets {where} ORDER BY id DESC LIMIT ?",
                params,
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def _update_ticket_status(args: UpdateTicketStatusArgs, _actor_id: str, _role: str) -> dict[str, Any]:
        conn = sqlite3.connect(db_path)
        try:
            cur = conn.execute("UPDATE tickets SET status = ? WHERE id = ?", (args.status, args.ticket_id))
            conn.commit()
            if cur.rowcount == 0:
                raise ValueError(f"Không tìm thấy ticket #{args.ticket_id}.")
            return {"ticket_id": args.ticket_id, "status": args.status}
        finally:
            conn.close()

    def _search_handbook(args: SearchHandbookArgs, _actor_id: str, actor_role: str) -> list[dict[str, Any]]:
        if retriever is None:
            return []
        results = retriever.retrieve(args.query, user_role=actor_role, mode="hybrid", top_k=args.top_k)
        return [
            {
                "doc_id": r.chunk.doc_id,
                "section": r.chunk.section,
                "score": r.score,
                "snippet": r.chunk.text[:300],
            }
            for r in results
        ]

    server.register(
        name="create_ticket",
        description="Tạo ticket hỗ trợ IT/HR mới cho nhân viên.",
        args_model=CreateTicketArgs,
        handler=_create_ticket,  # type: ignore[arg-type]
    )
    server.register(
        name="list_tickets",
        description="Tra cứu danh sách ticket theo trạng thái.",
        args_model=ListTicketsArgs,
        handler=_list_tickets,  # type: ignore[arg-type]
    )
    server.register(
        name="update_ticket_status",
        description="Cập nhật trạng thái xử lý của ticket (dành cho vận hành IT).",
        args_model=UpdateTicketStatusArgs,
        handler=_update_ticket_status,  # type: ignore[arg-type]
    )
    def _read_audit_logs(args: ReadAuditLogsArgs, _actor_id: str, _role: str) -> list[dict[str, Any]]:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        try:
            rows = conn.execute(
                "SELECT id, trace_id, actor_id, actor_role, tool_name, decision, timestamp FROM audit_logs ORDER BY id DESC LIMIT ?",
                (args.limit,),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    server.register(
        name="search_handbook",
        description="Tìm kiếm tài liệu quy định nội bộ công ty theo quyền hạn người dùng.",
        args_model=SearchHandbookArgs,
        handler=_search_handbook,  # type: ignore[arg-type]
    )
    server.register(
        name="read_audit_logs",
        description="Đọc nhật ký kiểm toán gọi công cụ (chỉ dành cho HR / IT Admin).",
        args_model=ReadAuditLogsArgs,
        handler=_read_audit_logs,  # type: ignore[arg-type]
    )
    return server
