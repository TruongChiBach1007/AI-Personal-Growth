# HƯỚNG DẪN CHẠY NHANH CHO BÁCH (BACKEND & AI CORE)

## 1. Cài đặt thư viện (1 lệnh)
```bash
pip install -r requirements.txt
```

## 2. Chạy Server FastAPI ngay lập tức (Mặc định dùng SQLite tự tạo bảng + seed 4 trụ cột)
```bash
uvicorn app.main:app --reload --port 8000
```
- Mở trình duyệt vào thẳng Swagger UI: **http://localhost:8000/docs**
- Khi Duy bàn giao MySQL, chỉ cần mở file `.env` đổi dòng `DATABASE_URL="mysql+pymysql://..."` là chạy.

## 3. Chạy bộ kiểm thử tự động (Pytest)
```bash
pytest -v
```

## 4. Chạy thử Spike AI (Ngày 3)
```bash
python -m scripts.spike_ai
```
