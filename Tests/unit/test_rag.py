"""Unit test cho Lớp 04 (Markdown Chunker, Vector Search, Hybrid Search & RBAC Pre-filtering)."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.rag.chunker import DocumentChunk, chunk_markdown
from src.rag.retriever import HybridRetriever


@pytest.mark.unit
def test_chunk_markdown_strips_frontmatter_and_preserves_sections() -> None:
    md = (
        "---\n"
        "title: Leave Policy\n"
        "---\n\n"
        "# Leave Policy\n"
        "General leave rules.\n\n"
        "## Annual Leave\n"
        "Employees receive 12 days per year.\n"
    )
    chunks = chunk_markdown(md, doc_id="leave.md", acl_roles=["employee", "hr"])

    assert len(chunks) == 2
    assert "title: Leave Policy" not in chunks[0].text
    assert chunks[1].section == "Annual Leave"
    assert "12 days" in chunks[1].text
    assert chunks[1].acl_roles == ["employee", "hr"]


@pytest.mark.unit
def test_hybrid_and_vector_search_both_retrieve_relevant_chunk() -> None:
    chunks = [
        DocumentChunk(
            chunk_id="c1",
            doc_id="vpn.md",
            section="VPN Error 403",
            text="[VPN Error 403] Restart client and check ERR_VPN_403 token.",
            acl_roles=["employee", "it_admin"],
        ),
        DocumentChunk(
            chunk_id="c2",
            doc_id="lunch.md",
            section="Lunch",
            text="[Lunch] Office lunch is served at 12:00 PM.",
            acl_roles=["employee"],
        ),
    ]
    retriever = HybridRetriever(chunks)

    vec_res = retriever.retrieve("How to fix ERR_VPN_403 token?", user_role="employee", mode="vector", top_k=1)
    hyb_res = retriever.retrieve("How to fix ERR_VPN_403 token?", user_role="employee", mode="hybrid", top_k=1)

    assert vec_res[0].chunk.doc_id == "vpn.md"
    assert hyb_res[0].chunk.doc_id == "vpn.md"


@pytest.mark.unit
def test_rbac_prefiltering_blocks_unauthorized_documents() -> None:
    """ADR-03: Employee không bao giờ được truy xuất tài liệu chỉ dành cho HR."""
    chunks = [
        DocumentChunk(
            chunk_id="c_hr",
            doc_id="finance__expenses.md",
            section="Corporate Credit Card Limits",
            text="[Corporate Credit Card Limits] Executive limit is 50,000 USD.",
            acl_roles=["hr"],
        ),
        DocumentChunk(
            chunk_id="c_emp",
            doc_id="company__amas.md",
            section="AMAs",
            text="[AMAs] Ask Me Anything sessions happen monthly.",
            acl_roles=["employee", "hr"],
        ),
    ]
    retriever = HybridRetriever(chunks)

    emp_results = retriever.retrieve("Corporate Credit Card Limits 50,000 USD", user_role="employee", mode="hybrid")
    assert all(r.chunk.doc_id != "finance__expenses.md" for r in emp_results)

    hr_results = retriever.retrieve("Corporate Credit Card Limits 50,000 USD", user_role="hr", mode="hybrid")
    assert hr_results[0].chunk.doc_id == "finance__expenses.md"


@pytest.mark.unit
def test_load_handbook_chunks_raises_when_file_missing(tmp_path: Path) -> None:
    import json
    from src.rag.chunker import load_handbook_chunks

    manifest = tmp_path / "manifest.json"
    manifest.write_text(
        json.dumps([{"local_path": "data/missing.md", "suggested_acl_roles": ["employee"]}]),
        encoding="utf-8",
    )
    with pytest.raises(FileNotFoundError):
        load_handbook_chunks(manifest, base_dir=tmp_path)


@pytest.mark.unit
def test_vietnamese_tokenization_preserves_diacritics() -> None:
    from src.rag.embeddings import tokenize

    tokens = tokenize("Chính sách nghỉ phép năm 2026")
    assert "chính" in tokens
    assert "sách" in tokens
    assert "phép" in tokens
