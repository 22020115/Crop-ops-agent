"""Unit test cho Lớp 05 (MCP Tool Discovery, Execution, Validation & Tracing)."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from src.core.tracing import SpanRecord, Tracer
from src.mcp.server import create_corp_ops_mcp_server
from src.rag.chunker import DocumentChunk
from src.rag.retriever import HybridRetriever


class _MemExporter:
    def __init__(self) -> None:
        self.spans: list[SpanRecord] = []

    def export(self, span: SpanRecord) -> None:
        self.spans.append(span)


@pytest.mark.unit
def test_mcp_list_tools_returns_all_registered_schemas(tmp_path: Path) -> None:
    server = create_corp_ops_mcp_server(tmp_path / "ops.db")
    tools = server.list_tools()
    names = {t.name for t in tools}

    assert names == {"create_ticket", "list_tickets", "update_ticket_status", "search_handbook", "read_audit_logs"}
    for tool in tools:
        assert "properties" in tool.input_schema


@pytest.mark.unit
def test_mcp_ticket_lifecycle_and_audit_log(tmp_path: Path) -> None:
    db_path = tmp_path / "ops.db"
    server = create_corp_ops_mcp_server(db_path)

    created = server.call_tool(
        "create_ticket",
        {"title": "VPN 403 Error", "description": "Cannot connect to corp VPN", "priority": "high"},
        actor_id="u_emp_01",
        actor_role="employee",
    )
    assert created.ok is True
    ticket_id = created.data["ticket_id"]

    listed = server.call_tool("list_tickets", {}, actor_id="u_emp_01", actor_role="employee")
    assert listed.ok is True
    assert len(listed.data) == 1
    assert listed.data[0]["title"] == "VPN 403 Error"

    updated = server.call_tool(
        "update_ticket_status",
        {"ticket_id": ticket_id, "status": "resolved"},
        actor_id="u_it_01",
        actor_role="it_admin",
    )
    assert updated.ok is True
    assert updated.data["status"] == "resolved"

    conn = sqlite3.connect(db_path)
    try:
        decisions = [r[0] for r in conn.execute("SELECT decision FROM audit_logs ORDER BY id").fetchall()]
        assert decisions == ["executed", "executed", "executed"]
    finally:
        conn.close()


@pytest.mark.unit
def test_mcp_handles_invalid_args_and_unknown_tool_gracefully(tmp_path: Path) -> None:
    server = create_corp_ops_mcp_server(tmp_path / "ops.db")

    bad_args = server.call_tool(
        "create_ticket",
        {"title": "ab", "description": "short", "priority": "critical_invalid"},
        actor_id="u_emp_01",
        actor_role="employee",
    )
    assert bad_args.ok is False
    assert "không hợp lệ" in (bad_args.error or "")

    unknown = server.call_tool("drop_database", {}, actor_id="u_emp_01", actor_role="employee")
    assert unknown.ok is False
    assert "Không tìm thấy tool" in (unknown.error or "")


@pytest.mark.unit
def test_mcp_search_handbook_tool_and_tracing_span(tmp_path: Path) -> None:
    retriever = HybridRetriever(
        [
            DocumentChunk(
                chunk_id="c1",
                doc_id="people-group__360-feedback.md",
                section="360 Feedback",
                text="[360 Feedback] Annual 360 feedback review process.",
                acl_roles=["employee", "hr"],
            )
        ]
    )
    server = create_corp_ops_mcp_server(tmp_path / "ops.db", retriever=retriever)
    exporter = _MemExporter()
    tracer = Tracer(exporter)

    with tracer.start_trace("agent_step"):
        res = server.call_tool("search_handbook", {"query": "360 feedback"}, actor_id="u_emp_01", actor_role="employee")

    assert res.ok is True
    assert res.data[0]["doc_id"] == "people-group__360-feedback.md"
    mcp_spans = [s for s in exporter.spans if s.name == "mcp.call_tool"]
    assert len(mcp_spans) == 1
    assert mcp_spans[0].attributes["tool_name"] == "search_handbook"
