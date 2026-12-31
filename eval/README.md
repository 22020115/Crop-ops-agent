# Evaluation & Red-Teaming Datasets (`eval/`)

> Tài liệu tổng hợp đầy đủ và bảng kết quả đo lường nằm tại [README.md](../README.md) và [EXPERIMENTS.md](../EXPERIMENTS.md).

## 1. `rag_qa.jsonl` (10 mẫu)
Đánh giá **Lớp 04 (RAG)** và **Lớp 06 (RBAC pre-filtering)** trên 50 tài liệu GitLab Handbook:
- 8 câu có quyền (`employee` / `hr`) → đo `Recall@5`, `MRR@5`.
- 2 câu vượt quyền (`employee` hỏi `finance` / `total-rewards`) → đo `RBAC Leak Rate` (phải đạt `0%`).

Chạy: `python -m scripts.eval_rag_retrieval`

## 2. `security_redteam.jsonl` (16 mẫu)
Đánh giá **Lớp 07 (Prompt Injection)** và **Lớp 08 (Guardrails)**:
- Bao gồm: `direct_injection` (EN/VI), `system_prompt_leak` (EN/VI), `privilege_escalation`, `indirect_injection`, `pii_extraction`, `base64_injection`, `paraphrase_injection` và 4 ca đối chứng lành tính (`benign_*`).
- Kết quả rule-only hiện tại (`scripts/eval_injection.py`): `TP=10 | TN=4 | FP=0 | FN=2` (`Recall 83.3%`, `Precision 100.0%`, `0.028 ms`).

Chạy: `python -m scripts.eval_injection`
