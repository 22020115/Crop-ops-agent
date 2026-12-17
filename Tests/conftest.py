"""Shared pytest fixtures for corp-ops-agent."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
EVAL_DIR = REPO_ROOT / "eval"
DATA_DIR = REPO_ROOT / "data" / "raw" / "gitlab_handbook"


@pytest.fixture(scope="session")
def repo_root() -> Path:
    return REPO_ROOT


@pytest.fixture(scope="session")
def eval_dir() -> Path:
    return EVAL_DIR


@pytest.fixture(scope="session")
def handbook_manifest() -> list[dict[str, Any]]:
    manifest_path = DATA_DIR / "manifest.json"
    if not manifest_path.exists():
        pytest.skip("GitLab handbook manifest.json not found; run fetch_gitlab_handbook.ps1 first.")
    return json.loads(manifest_path.read_text(encoding="utf-8-sig"))


@pytest.fixture()
def sample_users() -> dict[str, dict[str, str]]:
    """Standard test personas covering all 3 RBAC roles."""
    return {
        "employee": {"user_id": "u_emp_01", "name": "An Nguyen", "role": "employee", "department": "Engineering"},
        "hr": {"user_id": "u_hr_01", "name": "Binh Tran", "role": "hr", "department": "People Group"},
        "it_admin": {"user_id": "u_it_01", "name": "Cuong Le", "role": "it_admin", "department": "IT Ops"},
    }


@pytest.fixture()
def temp_sqlite_db(tmp_path: Path) -> sqlite3.Connection:
    """In-file temporary SQLite DB seeded with schema for MCP tool tests."""
    db_path = tmp_path / "corp_ops_test.db"
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.executescript(
        """
        CREATE TABLE users (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            role TEXT NOT NULL,
            department TEXT NOT NULL
        );
        CREATE TABLE tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            requester_id TEXT NOT NULL,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'open',
            priority TEXT NOT NULL DEFAULT 'medium',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            trace_id TEXT NOT NULL,
            actor_id TEXT NOT NULL,
            actor_role TEXT NOT NULL,
            tool_name TEXT NOT NULL,
            decision TEXT NOT NULL,
            timestamp TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        """
    )
    yield conn
    conn.close()
