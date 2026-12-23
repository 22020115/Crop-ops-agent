D:\Crop_ops_agent\
├── .env                        # Chứa API key thật (KHÔNG đẩy lên GitHub)
├── .env.example                # File mẫu biến môi trường (đẩy lên GitHub)
├── .gitignore                  # Chặn .env, __pycache__, .venv, *.db
├── pyproject.toml              # (Đã có) Cấu hình thư viện & pytest
├── README.md                   # (Đã có)
├── DESIGN.md                   # (Đã có)
├── EXPERIMENTS.md              # (Đã có)
│
├── data/                       # (Đã có 50 file GitLab Handbook + manifest.json)
├── eval/                       # (Đã có rag_qa.jsonl, security_redteam.jsonl)
├── scripts/                    # (Đã có fetch_gitlab_handbook.ps1)
│
├── src/                        # Toàn bộ mã nguồn ứng dụng
│   ├── __init__.py
│   ├── config.py               # Đọc .env (LLM_API_KEY, LLM_BASE_URL, LLM_MODEL, DB_PATH)
│   │
│   ├── core/                   # Lớp 01, 02, 03, 09
│   │   ├── llm.py              # [01] ModelClient, TokenUsage, LLMResponse, retry/timeout
│   │   ├── prompt_builder.py   # [02 + 09] Load prompt YAML & ghép Static-First Prefix cho Caching
│   │   ├── prompts/
│   │   │   └── system_v1.yaml  # [02] System prompt có version
│   │   └── tracing.py          # [03] Sinh trace_id, log latency, token in/out, cached_tokens
│   │
│   ├── rag/                    # Lớp 04 + 06 (Document ACL)
│   │   ├── chunker.py          # [04] Cắt Markdown theo heading (~450 tokens, overlap 50)
│   │   ├── retriever.py        # [04 + 06] Hybrid Search (Vector + BM25) & lọc acl_roles
│   │   └── ingest.py           # Script nạp 50 file + manifest.json vào Vector DB
│   │
│   ├── mcp/                    # Lớp 05 + 06 (Tool RBAC)
│   │   ├── ticketing_server.py # [05] MCP Server thao tác bảng tickets & audit_logs (SQLite)
│   │   └── rbac.py             # [06] Kiểm tra role nào được phép gọi tool nào
│   │
│   ├── security/               # Lớp 07 + 08
│   │   ├── injection.py        # [07] Phát hiện Direct & Indirect Prompt Injection
│   │   └── guardrails.py       # [08] Mask PII (CCCD, email, API key), validate schema, HITL
│   │
│   ├── agent/                  # Lớp 10
│   │   └── orchestrator.py     # [10] Router & vòng lặp điều phối RAG / MCP Tools (max_steps)
│   │
│   └── api/                    # Giao diện HTTP để chạy & demo
│       └── main.py             # FastAPI endpoint (/chat, /health)
│
└── Tests/                      # (Đã có) Gắn test song song từng module
    ├── conftest.py
    ├── unit/                   # test_datasets.py (đã có), test_llm.py, test_rbac.py...
    ├── security/               # Runner chạy eval/security_redteam.jsonl
    └── eval/                   # Benchmark eval/rag_qa.jsonl & Prompt Caching