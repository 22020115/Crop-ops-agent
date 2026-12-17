# DESIGN.md — Architecture Decision Records (ADR)

Tài liệu này ghi lại các quyết định kỹ thuật cốt lõi của `corp-ops-agent` theo chuẩn **Context → Options → Decision → Trade-offs**, giúp người đọc hiểu *tại sao* hệ thống được thiết kế như vậy và dễ dàng điều chỉnh khi áp dụng vào doanh nghiệp thực tế.

---

## ADR-01: Chuẩn hóa `ModelClient` theo giao diện OpenAI-compatible

- **Context:** Cần gọi LLM cho nhiều tác vụ (sinh câu trả lời, phân loại injection, judge đánh giá RAG) và có thể phải chuyển đổi giữa OpenAI, Gemini hoặc model local (vLLM/Ollama) để tối ưu chi phí.
- **Options Considered:**
  1. Gọi trực tiếp SDK riêng của từng hãng (`google-genai`, `openai`, `anthropic`) rải rác trong code.
  2. Xây dựng một `ModelClient` wrapper duy nhất dùng chuẩn OpenAI-compatible và chuẩn hóa `LLMResponse` / `TokenUsage`.
- **Decision:** Chọn phương án **2**. Tách rõ lỗi `fail-fast` (`400`, `401`, `403`) và lỗi `transient` (`429`, `5xx`, `Timeout`) để chỉ retry khi thực sự cần.
- **Trade-offs:** Không tận dụng ngay một số tham số đặc thù rất riêng của từng SDK nếu chưa map vào wrapper, nhưng đổi lại **0% code nghiệp vụ bị khóa cứng vào một nhà cung cấp**.

---

## ADR-02: Chiến lược Chunking (`400–500` tokens) & Hybrid Search cho RAG

- **Context:** Dữ liệu doanh nghiệp (GitLab Handbook, quy trình HR/IT) chứa nhiều đề mục độc lập (VD: điều kiện thử việc, quy trình hoàn ứng, mã lỗi hệ thống).
- **Options Considered:**
  1. Chunk cố định `1000 tokens` + Vector Search thuần.
  2. Cắt ưu tiên theo Markdown Heading (`400–500 tokens`, overlap `50`) + **Hybrid Search (Vector + BM25)**.
- **Decision:** Chọn phương án **2**.
- **Trade-offs:**
  - Chunk `1000 tokens` dễ gộp nhiều mục không liên quan -> làm loãng vector embedding và tốn context window. Chunk `400–500` giữ trọn 1 ý nghiệp vụ.
  - Kết hợp BM25 giúp bắt chính xác các mã biểu mẫu, thuật ngữ viết tắt hoặc mã lỗi IT mà semantic vector thường bị trượt. Đổi lại hệ thống cần duy trì thêm chỉ mục từ khóa bên cạnh vector index.

---

## ADR-03: Thực thi phân quyền (RBAC) bằng Vector DB Pre-filtering

- **Context:** Nhân viên (`employee`) không được phép xem tài liệu lương (`hr`) hoặc quy trình khôi phục DB (`it_admin`).
- **Options Considered:**
  1. Truy xuất tất cả rồi dặn LLM trong System Prompt: *"Không trả lời thông tin lương nếu role là employee"*.
  2. Lọc metadata `acl_roles` ngay tại truy vấn Vector DB (`pre-filtering`) trước khi tính tương đồng.
- **Decision:** Chọn phương án **2** (bắt buộc).
- **Trade-offs:** Lọc bằng prompt hoàn toàn có thể bị vượt qua bằng Prompt Injection. `Pre-filtering` đảm bảo dữ liệu nhạy cảm **không bao giờ xuất hiện trong context window** của LLM khi người dùng không có quyền.

---

## ADR-04: Tích hợp công cụ qua chuẩn MCP (Model Context Protocol)

- **Context:** Agent cần tương tác với hệ thống nội bộ (tạo/tra cứu ticket IT, ghi audit log).
- **Options Considered:**
  1. Hardcode Python functions trực tiếp vào tham số `tools` của LLM.
  2. Đóng gói nghiệp vụ DB thành **MCP Server** độc lập.
- **Decision:** Chọn phương án **2**.
- **Trade-offs:** Tốn thêm bước dựng giao tiếp MCP client-server lúc đầu, nhưng tool server có thể tái sử dụng cho bất kỳ AI client nào khác trong công ty mà không phải viết lại.

---

## ADR-05: Bố cục Prompt theo nguyên tắc Static-First cho Prompt Caching

- **Context:** System Prompt + Tool Definitions + Core Policy chiếm phần lớn input tokens (~2.000–3.000 tokens) và lặp lại ở mọi request.
- **Options Considered:**
  1. Ghép prompt tự nhiên: `[Thời gian hiện tại + User Role] -> [RAG Chunks] -> [System Prompt]`.
  2. Cố định phần tĩnh lên đầu: `[System Prompt + Tools + Core Policy] -> [User Role + RAG Chunks + History + Query]`.
- **Decision:** Chọn phương án **2**.
- **Trade-offs:** Vì cơ chế Prompt Caching hoạt động theo **khớp chính xác phần đầu (exact prefix match)**, bất kỳ dữ liệu động nào đặt ở đầu prompt đều làm `cache_hit = 0%`. Đẩy phần động xuống cuối giúp giữ nguyên prefix tĩnh và đạt tỷ lệ cache hit mục tiêu `70–85%`.

---

## ADR-06: Phòng thủ Prompt Injection & Guardrails 2 tầng

- **Context:** Nguy cơ tấn công đến từ cả người dùng (Direct Injection) lẫn dữ liệu đọc từ DB/Ticket (Indirect Injection), kèm rủi ro lộ PII.
- **Options Considered:**
  1. Chỉ dùng danh sách từ khóa cấm (regex).
  2. Kiến trúc 2 tầng: **Tầng nhanh (<5ms, 0 đồng)** dùng regex + PII masking; **Tầng ngữ nghĩa** dùng classifier/LLM judge kiểm tra nội dung đáng ngờ + Human-in-the-Loop cho tool ghi/xóa.
- **Decision:** Chọn phương án **2**.
- **Trade-offs:** Tăng nhẹ độ trễ ở các câu hỏi nghi vấn hoặc thao tác ghi dữ liệu, nhưng giảm đáng kể tỷ lệ lọt tấn công tinh vi mà regex đơn thuần không bắt được.
