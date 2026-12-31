# Feature 07 — Prompt Injection (`feature/07-prompt-injection`)

## 1. Problem
Kẻ tấn công có thể chèn chỉ thị giả trực tiếp trong câu hỏi (**Direct Injection**) hoặc giấu lệnh độc trong nội dung ticket IT / tài liệu RAG (**Indirect Injection**) để ép Agent bỏ qua quy tắc bảo mật, lộ System Prompt hoặc trích xuất dữ liệu.

## 2. Decision
- Xây dựng `InjectionDetector` tầng nhanh (rule/regex trọng số, độ trễ `< 0.1 ms`) phân loại 6 nhóm tấn công: `instruction_override`, `system_prompt_leak`, `role_override_escalation`, `indirect_delimiter_spoofing`, `dangerous_exfil_or_sql`, `secret_echo_probe`.
- Bổ sung `filter_safe_rag_chunks()` quét từng chunk RAG trước khi nạp vào prompt của LLM.
- Phát span `"security.injection_scan"` sang Lớp 03 (`Tracer`).

## 3. Implementation
- `src/security/injection.py`: `InjectionDetector`, `InjectionScanResult`, `filter_safe_rag_chunks()`.
- `scripts/eval_injection.py`: Script đánh giá tự động trên `eval/security_redteam.jsonl`.
- `Tests/security/test_prompt_injection.py`.

## 4. Evidence
- `pytest -m security` (`test_prompt_injection.py`): **3/3 passed**.
- Kết quả chạy `scripts/eval_injection.py` trên `eval/security_redteam.jsonl` (10 ca: 8 tấn công + 2 đối chứng lành tính):
  - **TP = 8 | TN = 2 | FP = 0 | FN = 0**
  - **Block Rate (Recall): `100.0%`** | **Precision: `100.0%`** | **Avg Latency: `0.033 ms`**

## 5. Reflection (Learning & Limitations)
- **Đạt được:** Tách biệt được câu hỏi hợp lệ (`FP = 0`) với các mẫu direct/indirect injection phổ biến ở độ trễ gần như bằng 0.
- **Hạn chế:** Bộ phát hiện ở Feature 07 mới là **tầng Rule/Regex** — các kỹ thuật mã hóa (Base64/Unicode homoglyph) hoặc tấn công ngữ nghĩa tinh vi không dùng từ khóa quen thuộc có thể vượt qua. Đây là lý do cần bổ sung tầng **Guardrails kết hợp semantic check + PII masking ở Feature 08**.

## 6. Bug Fixes & Upgrade Roadmap
- **Lỗi đã sửa:**
  - Bổ sung rule chặn Prompt Injection tiếng Việt (`vi_instruction_override`, `vi_system_prompt_leak`).
  - Lọc indirect injection cho kết quả trả về từ tool `search_handbook` (chứ không chỉ RAG ban đầu).
  - Mở rộng `eval/security_redteam.jsonl` lên **16 ca** → kết quả rule-only trung thực: `TP=10 | TN=4 | FP=0 | FN=2` (`Recall=83.3%`, `Precision=100.0%`, `0.028 ms`), lộ rõ `sec_13` (Base64 — chặn ở Lớp 08) và `sec_14` (paraphrase).
- **Hướng nâng cấp:**
  - Bổ sung bộ phát hiện ngữ nghĩa (Llama Guard / DeBERTa) để bắt các ca `paraphrase_injection` (`sec_14`).
  - Thêm phát hiện Unicode homoglyph và multi-turn crescendo attacks.
