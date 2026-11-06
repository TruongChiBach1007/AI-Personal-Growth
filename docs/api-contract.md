# HỢP ĐỒNG API (API CONTRACT) - AI PERSONAL OPERATING SYSTEM
**Đầu mối phụ trách:** Bách (Backend Lead & AI Core)  
**Người nhận:** Đồng (Streamlit UI), Dũng (Telegram Bot & Scheduler), Duy (Database)

---

## 1. Quy ước chung
- **Base URL:** `http://localhost:8000` (Swagger UI tự động tại `http://localhost:8000/docs`)
- **Authentication:** `Authorization: Bearer <access_token>` (trừ `/health`, `/auth/register`, `/auth/login`)
- **Format phản hồi chuẩn toàn hệ thống:**
```json
{
  "success": true,
  "data": { ... },
  "error": null
}
```

---

## 2. Danh sách Endpoints chi tiết

### 2.1. Auth & Hồ sơ (`/auth`)
- `POST /auth/register`: Đăng ký (`email`, `full_name`, `password`) -> Trả `access_token` + `user`.
- `POST /auth/login`: Đăng nhập (`email`, `password`) -> Trả `access_token` + `user`.
- `GET /auth/me`: Lấy thông tin hồ sơ hiện tại (`timezone`, `free_hours_per_day`, `rest_days`, `telegram_chat_id`).
- `PUT /auth/me`: Cập nhật cấu hình cá nhân (`free_hours_per_day`, `rest_days`, `timezone`).
- `POST /auth/telegram-link-code`: Sinh mã 6 ký tự để người dùng gõ `/start <mã>` vào Bot của Dũng.

### 2.2. 4 Trụ cột & Personal Life Audit (`/pillars`, `/audit`)
- `GET /pillars`: Lấy 4 trụ cột mặc định (`Tài chính & Sự nghiệp`, `Trí tuệ & Tri thức`, `Sức khỏe`, `Gia đình & Quan hệ`).
- `POST /audit`: Nộp đánh giá 4 trụ cột (`pillar_id`, `score` 1-10, `current_state`, `gap`, `priority_group`: `focus | maintain | develop`).
  - **Output:** Tóm tắt `strengths`, `gaps_at_risk`, và `warnings` nếu chọn quá nhiều trụ cột `focus`.

### 2.3. Quản lý Mục tiêu, Khóa/Sửa & Dashboard (`/goals`, `/dashboard`)
- `POST /goals`: Tạo mục tiêu năm và tự động phân rã Năm -> Tháng -> Tuần -> Ngày bằng thuật toán Python.
- `GET /goals/tree`: Lấy toàn bộ cây mục tiêu 4 cấp kèm `%` tiến độ cộng dồn.
- `POST /goals/{goal_id}/lock`: Khóa mục tiêu năm, lưu bản gốc vào `Plan_Revisions`.
- `POST /goals/{goal_id}/revise`: Sửa mục tiêu đã khóa (bắt buộc truyền `reason`, tự động tăng `version` và lưu lịch sử).
- `GET /goals/{goal_id}/revisions`: Xem lịch sử các phiên bản sửa đổi (`Plan_Revisions`).
- `GET /dashboard?target_date=YYYY-MM-DD`: Trả danh sách task hôm nay (kèm `lineage_breadcrumb` truy ngược từ Task -> Tuần -> Tháng -> Năm -> Trụ cột) và tiến độ 4 trụ cột.

### 2.4. Nhiệm vụ & Cộng dồn tiến độ (`/tasks`)
- `GET /tasks/today`: Dùng cho cả Web và lệnh `/today` trên Telegram Bot của Dũng.
- `POST /tasks/{task_id}/progress`: Cập nhật tiến độ nhiệm vụ (`completed_value`, `status`, `incomplete_reason_type`: `unwilling | no_time | unable`). Tự động cộng dồn tiến độ lên Goal cha và mở khóa task tiếp theo nếu hoàn thành sớm.

### 2.5. AI Planner & Replan (`/planner`)
- `POST /planner/draft`: Nhập mục tiêu bằng lời -> AI phân loại (`measurable | project | habit`), sinh câu hỏi làm rõ (`clarifying_questions`), giả định (`assumptions`), `milestones`, kèm cảnh báo quá tải (`capacity_warning`). **Không ghi DB**.
- `POST /planner/confirm`: Người dùng duyệt/chỉnh sửa bản nháp trên UI của Đồng -> Lưu chính thức vào DB.
- `POST /planner/replan`: Đề xuất 3 phương án kế hoạch bù khi trễ hạn (`reduce_scope`, `extend_deadline`, `reprioritize`) - cam kết không dồn cục việc sang ngày hôm sau.
- `POST /planner/weekly-review-ai`: Nhận số liệu thống kê tuần từ Dũng -> AI sinh nhận xét và gợi ý tuần kế tiếp (chỉ dựa trên số liệu thật).

### 2.6. Bằng chứng & AI Vision (`/evidence`)
- `POST /evidence/upload` (`multipart/form-data`):
  - Fields: `task_id`, `evidence_type` (`image | document | link | note`), `text_or_url`, `file`.
  - Kiểm tra chống trùng ảnh bằng `SHA-256` (`409 Conflict` nếu nộp lại ảnh cũ).
  - Ngưỡng độ tin cậy: `>= 0.8` (`accepted`), `0.5 - 0.8` (`needs_confirmation`), `< 0.5` hoặc ảnh mờ (`needs_supplement`).
- `POST /evidence/{evidence_id}/appeal`: Khiếu nại hoặc bổ sung giải thích cho bằng chứng.
