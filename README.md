# Tên : Crop_ops_agent ( Trợ lý AI điều phối nghiệp vụ nội bộ doanh nghiệp )

### Vấn đề thực tế : 
Trong các ông ty, nhân viên liên tục hỏi HR/IT các câu hỏi lặp đi lặp lại ( nghỉ phép, hoàn ứng, lỗi VPN riêng, xin cấp lại tài khoản,...).Trong đó tài liệu nội bộ nằm rải rác và cs độ nhạy cảm khác nhau theo chức vụ.Nếu làm một chatbot RAG đơn thuần sẽ lại gặp các vấn đề khác như lộ tài liệu nội bộ, rồi con rò rỉ dữ liệu Prompt Injection, Sau đó còn mỗi lượt câu hỏi gửi lại toàn bộ System Prompt + Tool definitions + Policy gây chậm tốn chi phí token

### Mục tiêu hệ thống : 
Xây dựng AI Agent vừa tra cứu đúng tài liệu theo quyền hạn, vừa thực thi tác vụ trên hệ thống (tạo/tra cứu ticket IT qua chuẩn MCP), có hàng rào bảo mật, truy vết đầy đủ (trace) và tối ưu chi phí qua Prompt Caching.

## Ý tưởng và ghi chú ban đầu
- Tự code tay hòm hòm nữa
- Chắc chắn cái dự án này là dạng học nên phải có phần đư ra lựa chọn kỹ thuật -> Nên có một file DESIGN.md
- EXPERIMENTS.md nhật ký thử nghiệm, kể cả thất bại
- Cái vấn đề của bộ câu hỏi kia cũng cần một file để hỏi và chấm điểm -> eval/
- tests/ #không thiếu được
- Step by step, 10 model từ dễ dến khó 
    - model API
    - system prompt
    - log · trace
    - RAG
    - MCP · tools
    - phân quyền
    - prompt injection
    - guardrails
    - prompt caching
    - orchestrator
- Tham khảo cấu trúc chạy 
![alt text](image.png)
## Câu hỏi cần làm rõ :
1. Công nghệ và công cụ dụ kiến ?
2. Khi làm ở chỗ nào tại sao không gặp lỗi đấy ?
3. Cấu trúc của 2 file.md kia thì nên có quy ước
### Việc cần làm :
- Chia câu hỏi và vấn đề đúng chỗ 
- Code model 1