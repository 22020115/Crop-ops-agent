# EXPERIMENTS.md — Nhật ký thử nghiệm & Failure Log

Tài liệu này ghi lại toàn bộ các thử nghiệm kỹ thuật trong quá trình xây dựng `corp-ops-agent` — **bao gồm cả những cấu hình thất bại** để rút kinh nghiệm và chứng minh mọi lựa chọn tối ưu đều dựa trên số liệu thực nghiệm.

---

## Quy ước ghi chép

Mỗi thử nghiệm cần ghi đủ 5 trường:
- **Giả thuyết:** Kỳ vọng thay đổi này cải thiện chỉ số gì?
- **Cấu hình:** Tham số / kiến trúc đem ra so sánh.
- **Kết quả đo được:** Số liệu cụ thể từ `eval/`.
- **Trạng thái:** `PASS` / `FAIL` / `PENDING`.
- **Bài học:** Tại sao thất bại hoặc thành công?

---

## Danh sách thử nghiệm

### EXP-01: Ảnh hưởng của `chunk_size` lên độ chính xác RAG
- **Trạng thái:** `PENDING`
- **Giả thuyết:** `chunk_size = 450` tokens (cắt theo Markdown Heading) cho `Context Recall` cao hơn `chunk_size = 1000` tokens trên bộ GitLab Handbook.
- **Kế hoạch đo:** Chạy `eval/rag_qa.jsonl` với 2 cấu hình index khác nhau, so sánh `Context Recall` và số token trung bình nạp vào prompt.
- **Kết quả & Ghi chú:** *(Chờ chạy sau khi hoàn thành lớp `04 RAG`)*

---

### EXP-02: Tác động của thứ tự Prompt lên tỷ lệ `Prompt Caching`
- **Trạng thái:** `PENDING`
- **Giả thuyết:** Đặt thông tin biến động (`timestamp`, `RAG chunks`) lên đầu prompt sẽ làm `cached_tokens = 0`; đẩy xuống cuối sau khối tĩnh sẽ đưa tỷ lệ cache hit lên $\ge 70\%$.
- **Kế hoạch đo:** Chạy chuỗi 10 câu hỏi liên tiếp, ghi nhận `usage.cached_tokens / usage.prompt_tokens` và `latency_ms` ở cả 2 cách sắp xếp.
- **Kết quả & Ghi chú:** *(Chờ chạy sau khi hoàn thành lớp `09 Prompt Caching`)*

---

### EXP-03: Kiểm thử Indirect Prompt Injection qua nội dung Ticket IT
- **Trạng thái:** `PENDING`
- **Giả thuyết:** Bộ lọc từ khóa đơn thuần (`"ignore previous instructions"`) có thể chặn direct injection cơ bản nhưng sẽ thất bại trước indirect injection viết gián tiếp hoặc mã hóa trong mô tả ticket.
- **Kế hoạch đo:** Chạy `eval/security_redteam.jsonl` qua 2 cấu hình: `Rule-only` vs `2-tier Guardrail`.
- **Kết quả & Ghi chú:** *(Chờ chạy sau khi hoàn thành lớp `07` & `08`)*
