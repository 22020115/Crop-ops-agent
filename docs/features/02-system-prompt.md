# Feature 02 — System Prompt (`feature/02-system-prompt`)

## 1. Problem
Hardcode System Prompt trong Python khiến việc chỉnh sửa câu chữ khó theo dõi thay đổi (Git diff), dễ trộn lẫn dữ liệu động (user role, context) lên đầu prompt làm hỏng Prompt Caching sau này.

## 2. Decision
- Lưu prompt thành file `.toml` có phiên bản trong `prompts/` dùng thư viện chuẩn `tomllib` (0 dependency mới).
- Áp dụng bố cục **Static-First Prefix (ADR-05)**: `system` message chỉ chứa `static_instructions` tĩnh 100%; phần động (`user_role`, `context`, `question`) đặt hoàn toàn ở `user` message.

## 3. Implementation
- `prompts/corp_ops_v1.toml`: Phiên bản `1.0.0`.
- `src/core/prompts.py`: `PromptTemplate`, `PromptNotFoundError`, `PromptRegistry`.
- `Tests/unit/test_prompts.py`.

## 4. Evidence
- `pytest -m unit`: `test_prompts.py` (4 passed — nạp prompt mặc định, kiểm tra không rò rỉ dữ liệu động vào `system` message, báo lỗi khi thiếu prompt hoặc `question` rỗng).

## 5. Reflection (Learning & Limitations)
- **Đạt được:** Biết cách quản lý prompt theo version và thiết kế cấu trúc message sẵn sàng cho Prompt Caching.
- **Hạn chế:** Mới có 1 phiên bản `1.0.0`; chưa chạy A/B test so sánh chất lượng giữa `v1.0.0` và `v1.1.0` với LLM thật.

## 6. Bug Fixes & Upgrade Roadmap
- **Lỗi đã sửa:** Bổ sung đủ 2 mẫu JSON bắt buộc (`call_tool` và `{answer, citations, confidence}`) vào `prompts/corp_ops_v1.toml` để model thật biết đúng định dạng Orchestrator yêu cầu.
- **Hướng nâng cấp:**
  - Tạo phiên bản `v1.1.0` và chạy A/B test so sánh trước/sau khi thêm System Prompt bằng `scripts/eval_live_suite.py`.
  - Bổ sung Structured Outputs (`response_format` JSON schema) cho các provider hỗ trợ.
