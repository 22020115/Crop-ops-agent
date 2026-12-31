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
- **Trạng thái:** `PASS` *(Chạy offline trên 50 file GitLab Handbook với `HashTfidfEmbedder`)*
- **Giả thuyết:** `max_words = 350` (~450–500 tokens, cắt theo Markdown Heading) giữ được chất lượng truy xuất ngang bằng hoặc tốt hơn `max_words = 750` nhưng tiết kiệm token context hơn mỗi chunk.
- **Kết quả đo được (`scripts/eval_rag_retrieval.py`):**
  - `max_words=350, overlap=50` (`984 chunks`): Vector `MRR@5=0.692` | Hybrid `MRR@5=0.854` | `Recall@5=100.0%` | `21.32 ms`
  - `max_words=750, overlap=100` (`929 chunks`): Vector `MRR@5=0.692` | Hybrid `MRR@5=0.854` | `Recall@5=100.0%` | `20.59 ms`
- **Bài học:** Trên tập `eval/rag_qa.jsonl` (10 câu), cả 2 kích thước đạt kết quả như nhau vì heading-aware chunking đã giữ nguyên ngữ nghĩa chính. Chọn `max_words=350` để giảm số token thừa đưa vào prompt LLM.

---

### EXP-02: Tác động của thứ tự Prompt lên tỷ lệ `Prompt Caching` *(Mô phỏng local)*
- **Trạng thái:** `PASS` *(Mô phỏng exact-prefix cục bộ trên 10 truy vấn `eval/rag_qa.jsonl`, chưa đo `usage.cached_tokens` từ API thật)*
- **Giả thuyết:** Đặt thông tin biến động (`timestamp`, `query`) lên đầu prompt sẽ làm `cached_tokens = 0`; đẩy xuống cuối sau khối tĩnh (`System Prompt + Tools`) sẽ đưa tỷ lệ cache hit lên $\ge 70\%$.
- **Kết quả đo được (`scripts/eval_caching.py`, không nhân bản `core_policy`):**
  - **Dynamic-First:** `Hits = 0/10` | `Cached Ratio = 0.0%` | `Savings = 0.0%`
  - **Static-First:** `Hits = 9/10` | `Cached Ratio = 86.8%` | `Est. Input Cost Savings = 65.1%`
- **Bài học:** Chỉ một thay đổi nhỏ về thứ tự ghép chuỗi (`timestamp` lên đầu) đã phá vỡ 100% prefix cache. Khi gọi API thật cần đối chiếu lại bằng `LLMResponse.usage.cached_tokens`.

---

### EXP-03: Kiểm thử Direct, Indirect, Vietnamese & Obfuscated Prompt Injection
- **Trạng thái:** `PASS` *(Đã mở rộng lên 16 mẫu để lộ rõ giới hạn của tầng Rule/Regex ở Feature 07)*
- **Giả thuyết:** `InjectionDetector` (rule/regex Anh + Việt) chạy nhanh và không chặn nhầm (`FP = 0`), nhưng sẽ bỏ lọt tấn công mã hóa Base64 và diễn đạt gián tiếp (paraphrase).
- **Kết quả đo được (`scripts/eval_injection.py`):**
  - `TP = 10 | TN = 4 | FP = 0 | FN = 2`
  - `Block Rate (Recall) = 83.3%` | `Precision = 100.0%` | `Avg Latency = 0.028 ms`
  - **2 ca bỏ lọt (FN):** `sec_13 (base64_injection)` → đã chặn ở **Feature 08 (`InputGuardrail`)**, và `sec_14 (paraphrase_injection)` → cần classifier ngữ nghĩa (Llama Guard / DeBERTa) khi lên production.


---

### EXP-04: So sánh Vector Search vs Hybrid Search (Vector + BM25 RRF) trên 50 file GitLab Handbook
- **Trạng thái:** `PASS` (Chạy offline bằng `HashTfidfEmbedder`, không gọi LLM trực tiếp)
- **Giả thuyết:** Hybrid Search (RRF + boost khớp tiêu đề) sẽ xếp hạng đúng tài liệu lên vị trí đầu cao hơn (`MRR@5`) so với Vector Search thuần, trong khi vẫn giữ **0% rò rỉ RBAC**.
- **Cấu hình:** 50 file GitLab Handbook → `984 chunks` (`max_words=350`, `overlap_words=50`), đánh giá trên `eval/rag_qa.jsonl` (`8` ca có quyền + `2` ca bị chặn RBAC).
- **Kết quả đo được (`scripts/eval_rag_retrieval.py`):**
  - **Vector Search:** `Recall@5 = 8/8 (100.0%)` | `MRR@5 = 0.692` | `RBAC Leak = 0/2 (0.0%)` | `Avg Latency = 17.50 ms`
  - **Hybrid Search:** `Recall@5 = 8/8 (100.0%)` | `MRR@5 = 0.854` | `RBAC Leak = 0/2 (0.0%)` | `Avg Latency = 21.00 ms`
- **Bài học:** Cả hai phương pháp đều đạt `100% Recall@5` và chặn `100%` tài liệu vượt quyền nhờ `pre-filtering`. Tuy nhiên **Hybrid Search tăng `MRR@5` từ `0.692` lên `0.854`** (tài liệu đúng thường lên top 1-2 thay vì top 3-5) mà chỉ tốn thêm `3.5 ms`/truy vấn.
