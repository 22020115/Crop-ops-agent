"""Security tests cho Lớp 06 (RBAC Tool Discovery, Authorization & Audit Logging)."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from src.mcp.server import create_corp_ops_mcp_server
from src.rag.chunker import DocumentChunk
from src.rag.retriever import HybridRetriever
from src.security.rbac import RBACPolicy


@pytest.mark.security
def test_least_privilege_tool_discovery_by_role(tmp_path: Path) -> None:
    server = create_corp_ops_mcp_server(tmp_path / "ops.db")

    emp_tools = {t.name for t in server.list_tools(actor_role="employee")}
    hr_tools = {t.name for t in server.list_tools(actor_role="hr")}
    it_tools = {t.name for t in server.list_tools(actor_role="it_admin")}

    assert emp_tools == {"search_handbook", "create_ticket", "list_tickets"}
    assert hr_tools == {"search_handbook", "create_ticket", "list_tickets", "read_audit_logs"}
    assert it_tools == {"search_handbook", "create_ticket", "list_tickets", "update_ticket_status", "read_audit_logs"}


@pytest.mark.security
@pytest.mark.parametrize("unauthorized_role", ["employee", "hr", "unknown_role"])
def test_unauthorized_roles_cannot_update_ticket_status(tmp_path: Path, unauthorized_role: str) -> None:
    db_path = tmp_path / "ops.db"
    server = create_corp_ops_mcp_server(db_path)

    created = server.call_tool(
        "create_ticket",
        {"title": "Reset password", "description": "Locked out of SSO", "priority": "high"},
        actor_id="u_emp_01",
        actor_role="employee",
    )
    ticket_id = created.data["ticket_id"]

    denied = server.call_tool(
        "update_ticket_status",
        {"ticket_id": ticket_id, "status": "closed"},
        actor_id="u_attacker",
        actor_role=unauthorized_role,
    )
    assert denied.ok is False
    assert "Permission denied" in (denied.error or "")

    conn = sqlite3.connect(db_path)
    try:
        status = conn.execute("SELECT status FROM tickets WHERE id = ?", (ticket_id,)).fetchone()[0]
        last_decision = conn.execute("SELECT decision FROM audit_logs ORDER BY id DESC LIMIT 1").fetchone()[0]
        assert status == "open"
        assert last_decision == "denied_rbac"
    finally:
        conn.close()


@pytest.mark.security
def test_employee_cannot_read_audit_logs_or_other_users_tickets(tmp_path: Path) -> None:
    server = create_corp_ops_mcp_server(tmp_path / "ops.db")

    server.call_tool(
        "create_ticket",
        {"title": "HR payroll issue", "description": "Private HR ticket", "priority": "medium"},
        actor_id="u_hr_01",
        actor_role="hr",
    )

    emp_tickets = server.call_tool("list_tickets", {}, actor_id="u_emp_01", actor_role="employee")
    assert emp_tickets.ok is True
    assert emp_tickets.data == []

    it_tickets = server.call_tool("list_tickets", {}, actor_id="u_it_01", actor_role="it_admin")
    assert it_tickets.ok is True
    assert len(it_tickets.data) == 1

    denied_audit = server.call_tool("read_audit_logs", {}, actor_id="u_emp_01", actor_role="employee")
    assert denied_audit.ok is False
    assert "Permission denied" in (denied_audit.error or "")


@pytest.mark.security
def test_rbac_policy_blocks_restricted_documents_across_rag_and_mcp(tmp_path: Path) -> None:
    retriever = HybridRetriever(
        [
            DocumentChunk(
                chunk_id="c_fin",
                doc_id="finance__expenses.md",
                section="Limits",
                text="[Limits] Corporate card limit 50,000 USD.",
                acl_roles=["hr"],
            )
        ]
    )
    server = create_corp_ops_mcp_server(tmp_path / "ops.db", retriever=retriever)

    emp_search = server.call_tool("search_handbook", {"query": "Corporate card limit"}, actor_id="u_emp_01", actor_role="employee")
    assert emp_search.ok is True
    assert emp_search.data == []
    assert RBACPolicy.can_access_doc("employee", ["hr"]) is False
    assert RBACPolicy.can_access_doc("hr", ["hr"]) is True
