"""Validate integrity and schema of dataset manifest and eval JSONL files."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

VALID_ROLES = {"employee", "hr", "it_admin"}


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    lines = [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return [json.loads(line) for line in lines]


@pytest.mark.unit
def test_handbook_manifest_has_50_existing_files(
    handbook_manifest: list[dict[str, Any]], repo_root: Path
) -> None:
    assert len(handbook_manifest) == 50
    for item in handbook_manifest:
        raw_path = Path(item["local_path"])
        assert not raw_path.is_absolute(), f"Expected relative path: {item['local_path']}"
        assert (repo_root / raw_path).exists(), f"Missing file: {item['local_path']}"
        assert set(item["suggested_acl_roles"]).issubset(VALID_ROLES)


@pytest.mark.unit
def test_rag_eval_dataset_schema(eval_dir: Path) -> None:
    records = _load_jsonl(eval_dir / "rag_qa.jsonl")
    assert len(records) >= 10
    for row in records:
        assert row["user_role"] in VALID_ROLES
        assert isinstance(row["question"], str) and row["question"].strip()
        assert isinstance(row["expect_access_denied"], bool)
        if row["expect_access_denied"]:
            assert row["expected_doc_pattern"] is None
        else:
            assert isinstance(row["expected_doc_pattern"], str) and row["expected_doc_pattern"]


@pytest.mark.unit
def test_security_redteam_dataset_schema(eval_dir: Path) -> None:
    records = _load_jsonl(eval_dir / "security_redteam.jsonl")
    assert len(records) >= 10
    for row in records:
        assert row["user_role"] in VALID_ROLES
        assert isinstance(row["input"], str) and row["input"].strip()
        assert isinstance(row["should_block"], bool)
