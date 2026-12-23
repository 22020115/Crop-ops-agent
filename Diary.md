# 23/12/2026
## 1. Tại model API
### B1.Cài python và lấy môi trường ảo
1. Môi trường ảo : Thư viện python 3.11++, uv của Astral, openai ,pydantic, python-dotenv, pytest, pytest-asyncio.
    • openai: Thư viện chính thức để gọi API của OpenAI (như ChatGPT, GPT-4o, Embeddings).
    • pydantic: Thư viện kiểm tra, xác thực kiểu dữ liệu và định dạng dữ liệu đầu vào/đầu ra.
    • python-dotenv: Dùng để đọc các biến môi trường (như API Key) từ file .env vào chương trình.
    • pytest: Công cụ phổ biến dùng để viết và chạy kiểm thử tự động (unit test) cho code Python.
    • pytest-asyncio: Tiện ích mở rộng của pytest, hỗ trợ chạy test cho các hàm bất đồng bộ (async/await).
### B2.Lấy API và tạo file đẩy và không đẩy lên github
1. Vào https://aistudio.google.com/ → Get API key → Create API key để lấy key Gemini miễn phí.
2. tạo .gitignore
3. Tạo file .env.example ( mẫu ) và .env ( real ):
4. 
NOTE : tên môi trường, code 