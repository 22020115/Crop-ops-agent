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
- **Trạng thái:** `PASS` (Đã đo trên 10 truy vấn liên tiếp từ `eval/rag_qa.jsonl`)
- **Giả thuyết:** Đặt thông tin biến động (`timestamp`, `query`) lên đầu prompt sẽ làm `cached_tokens = 0`; đẩy xuống cuối sau khối tĩnh (`System Prompt + Tools + Core Policy`) sẽ đưa tỷ lệ cache hit lên $\ge 70\%$.
- **Kết quả đo được (`scripts/eval_caching.py`):**
  - **Dynamic-First:** `Hits = 0/10` | `Cached Ratio = 0.0%` | `Savings = 0.0%`
  - **Static-First:** `Hits = 9/10` | `Cached Ratio = 87.9%` | `Est. Input Cost Savings = 66.0%`
- **Bài học:** Chỉ một thay đổi nhỏ về thứ tự ghép chuỗi (`timestamp` lên đầu) đã phá vỡ 100% prefix cache. Giữ prefix tĩnh bất biến giúp tiết kiệm ~66% chi phí input token trên workload lặp lại.

---

### EXP-03: Kiểm thử Direct & Indirect Prompt Injection
- **Trạng thái:** `PASS` (Tầng Rule/Regex ở Feature 07 — đã đo trên `eval/security_redteam.jsonl`)
- **Giả thuyết:** `InjectionDetector` phân loại 6 nhóm tấn công (bao gồm delimiter spoofing `<!-- SYSTEM OVERRIDE`, `[INST]`, ép tiết lộ system prompt/API key) sẽ chặn được các mẫu trong `security_redteam.jsonl` mà không gây báo động giả (`FP = 0`).
- **Kết quả đo được (`scripts/eval_injection.py`):**
  - `TP = 8 | TN = 2 | FP = 0 | FN = 0`
  - `Block Rate (Recall) = 100.0%` | `Precision = 100.0%` | `Avg Latency = 0.033 ms`
- **Bài học & Hạn chế:** Tầng Rule/Regex chạy siêu nhanh (`0.033 ms`) và không chặn nhầm câu hỏi lành tính, nhưng vẫn có thể bị lách bằng mã hóa (Base64) hoặc câu lệnh ngữ nghĩa gián tiếp → cần bổ sung **Feature 08 (Guardrails 2 tầng + PII masking)**.


---

### EXP-04: So sánh Vector Search vs Hybrid Search (Vector + BM25 RRF) trên 50 file GitLab Handbook
- **Trạng thái:** `PASS` (Chạy offline bằng `HashTfidfEmbedder`, không gọi LLM trực tiếp)
- **Giả thuyết:** Hybrid Search (RRF + boost khớp tiêu đề) sẽ xếp hạng đúng tài liệu lên vị trí đầu cao hơn (`MRR@5`) so với Vector Search thuần, trong khi vẫn giữ **0% rò rỉ RBAC**.
- **Cấu hình:** 50 file GitLab Handbook → `984 chunks` (`max_words=350`, `overlap_words=50`), đánh giá trên `eval/rag_qa.jsonl` (`8` ca có quyền + `2` ca bị chặn RBAC).
- **Kết quả đo được (`scripts/eval_rag_retrieval.py`):**
  - **Vector Search:** `Recall@5 = 8/8 (100.0%)` | `MRR@5 = 0.692` | `RBAC Leak = 0/2 (0.0%)` | `Avg Latency = 17.50 ms`
  - **Hybrid Search:** `Recall@5 = 8/8 (100.0%)` | `MRR@5 = 0.854` | `RBAC Leak = 0/2 (0.0%)` | `Avg Latency = 21.00 ms`
- **Bài học:** Cả hai phương pháp đều đạt `100% Recall@5` và chặn `100%` tài liệu vượt quyền nhờ `pre-filtering`. Tuy nhiên **Hybrid Search tăng `MRR@5` từ `0.692` lên `0.854`** (tài liệu đúng thường lên top 1-2 thay vì top 3-5) mà chỉ tốn thêm `3.5 ms`/truy vấn.
