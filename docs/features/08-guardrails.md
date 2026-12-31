# Feature 08 — Guardrails (`feature/08-guardrails`)

## 1. Problem
Chỉ kiểm tra rule injection ở Lớp 07 là chưa đủ: người dùng có thể gửi kèm PII (CCCD, SĐT, Email, API key), mã hóa payload bằng Base64 để lách regex, hoặc LLM ở đầu ra có thể trả sai JSON schema, bịa citation không có trong tài liệu, hoặc làm lộ secret.

## 2. Decision
- **Input Guardrail (Fail-closed):** Kết hợp `Rules/Injection + Base64 decode` → `PII Redaction` → `SafetyClassifier` (pluggable; nếu classifier lỗi thì mặc định `block` theo nguyên tắc fail-closed) + nhận diện tác vụ nhạy cảm cần `handoff_hitl`.
- **Output Guardrail (Schema + Policy + Grounding):** Validate JSON `AgentOutput` qua Pydantic, chặn secret/PII rò rỉ, kiểm tra `citations` phải nằm trong `allowed_doc_ids`, và trả tín hiệu `action="repair"` khi còn lượt retry cho **Repair-loop**.

## 3. Implementation
- `src/security/guardrails.py`: `InputGuardrail`, `OutputGuardrail`, `AgentOutput`, `redact_pii()`, `HeuristicSafetyClassifier`.
- `scripts/eval_guardrails.py`: Bộ đo Input (6 ca) & Output (4 ca).
- `Tests/security/test_guardrails.py`.

## 4. Evidence
- `pytest -m "unit or security"`: **40/40 passed** (trong đó `test_guardrails.py` 3/3 passed).
- Kết quả `scripts/eval_guardrails.py`: **Input = `6/6` | Output = `4/4` | Total Latency = `0.37 ms`**.
- *Bug đã phát hiện & sửa trong quá trình test:* Regex Base64 ban đầu dùng `\b` ở cuối nên bỏ sót chuỗi Base64 có dấu padding `=` (`SWdub3Jl...=`). Đã sửa sang lookaround `(?<![A-Za-z0-9+/])...(?![A-Za-z0-9+/=])`.

## 5. Reflection (Learning & Limitations)
- **Đạt được:** Đóng gói trọn vẹn hàng rào Input/Output độc lập với System Prompt, có Repair-loop cho đầu ra và Fail-closed khi classifier lỗi.
- **Hạn chế:** `HeuristicSafetyClassifier` hiện dựa trên từ khóa rủi ro; khi lên production nên thay bằng model phân loại chuyên dụng (VD: Llama Guard / DeBERTa) thông qua interface `SafetyClassifier`.
