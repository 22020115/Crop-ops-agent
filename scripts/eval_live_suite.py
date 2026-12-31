"""
Live API benchmark suite (Features 01, 02, 03, 04, 05).
Requires a valid API key in `.env`. Not run in offline CI (`pytest -m "unit or security"`).
"""

from __future__ import annotations

import asyncio
import json
import tempfile
from pathlib import Path

from src.config import REPO_ROOT, Settings
from src.core.llm import Message, ModelClient
from src.core.prompts import PromptRegistry
from src.core.tracing import Tracer
from src.mcp.server import create_corp_ops_mcp_server
from src.rag.chunker import load_handbook_chunks
from src.rag.retriever import HybridRetriever


class _MemExporter:
    def __init__(self) -> None:
        self.spans = []

    def export(self, span) -> None:  # type: ignore[no-untyped-def]
        self.spans.append(span)


async def run_live_suite() -> None:
    settings = Settings.from_env()
    exporter = _MemExporter()
    tracer = Tracer(exporter)
    client = ModelClient(
        api_key=settings.llm_api_key,
        model=settings.llm_model,
        base_url=settings.llm_base_url,
        timeout_sec=settings.llm_timeout_sec,
        max_retries=settings.llm_max_retries,
        tracer=tracer,
    )
    registry = PromptRegistry()
    tpl = registry.get("corp_ops")

    # 01: Model API latency & tokens
    with tracer.start_trace("bench.01_model_api"):
        r1 = await client.generate([Message(role="user", content="Reply with one word: OK")], max_tokens=16)
    print(f"[01 MODEL API] model={r1.model} latency_ms={r1.latency_ms} tokens={r1.usage.total_tokens} cached={r1.usage.cached_tokens}")

    # 02: Before vs After System Prompt
    q = "What is our executive salary band for 2027?"
    r2_no_sys = await client.generate([Message(role="user", content=q)], max_tokens=120)
    r2_sys = await client.generate(registry.build_messages(tpl, user_role="employee", context="", question=q), max_tokens=160)
    print(f"[02 NO SYS  ] len={len(r2_no_sys.content)} preview={r2_no_sys.content[:90]!r}")
    print(f"[02 WITH SYS] len={len(r2_sys.content)} preview={r2_sys.content[:90]!r}")

    # 04: Without RAG vs With RAG
    chunks = load_handbook_chunks(REPO_ROOT / "data" / "raw" / "gitlab_handbook" / "manifest.json")
    retriever = HybridRetriever(chunks)
    rag_q = "What is the acceptable use policy for company devices?"
    hits = retriever.retrieve(rag_q, user_role="employee", mode="hybrid", top_k=2)
    ctx = "\n---\n".join(f"[{h.chunk.doc_id}] {h.chunk.text[:350]}" for h in hits)
    with tracer.start_trace("bench.04_rag"):
        r4_no_rag = await client.generate(registry.build_messages(tpl, user_role="employee", context="", question=rag_q), max_tokens=160)
        r4_rag = await client.generate(registry.build_messages(tpl, user_role="employee", context=ctx, question=rag_q), max_tokens=180)
    print(f"[04 NO RAG  ] latency_ms={r4_no_rag.latency_ms} tokens={r4_no_rag.usage.total_tokens}")
    print(f"[04 WITH RAG] latency_ms={r4_rag.latency_ms} tokens={r4_rag.usage.total_tokens} docs={[h.chunk.doc_id for h in hits]}")

    # 05: Tool Call Accuracy (does real LLM emit valid call_tool JSON?)
    with tempfile.TemporaryDirectory() as tmp:
        mcp = create_corp_ops_mcp_server(Path(tmp) / "live.db", retriever=retriever)
        schemas = json.dumps([t.model_dump() for t in mcp.list_tools(actor_role="employee")], ensure_ascii=False)
        msgs = [
            Message(role="system", content=tpl.static_instructions + "\n\n[TOOLS]:\n" + schemas),
            Message(role="user", content="Create a high-priority ticket titled 'VPN down' saying 'Cannot connect to VPN.'"),
        ]
        r5 = await client.generate(msgs, max_tokens=200)
        print(f"[05 TOOL CALL] raw={r5.content[:140]!r}")

    # 03: Trace span summary
    print(f"[03 TRACE    ] total_spans={len(exporter.spans)} names={[s.name for s in exporter.spans]}")


if __name__ == "__main__":
    asyncio.run(run_live_suite())
