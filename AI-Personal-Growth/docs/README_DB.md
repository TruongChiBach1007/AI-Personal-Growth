# KIẾN TRÚC & QUẢN TRỊ CƠ SỞ DỮ LIỆU – AI PERSONAL OPERATING SYSTEM

**Phụ trách:** Phan Minh Duy (Database Master)  
**Hệ quản trị CSDL:** MySQL 8.0 (`InnoDB`, `utf8mb4_unicode_ci`) & TiDB Cloud (`ap-southeast-1`)  
**ORM & Migration:** SQLModel / SQLAlchemy 2.0 + Alembic (`head = e5a7c1d9f3b6`)  

---

## 1. Kiến trúc 11 Bảng Cốt lõi (`app/models.py` & `db/schema.sql`)

| STT | Tên bảng | Vai trò chính | Khóa ngoại & Ràng buộc quan trọng |
| :-: | :--- | :--- | :--- |
| 1 | `users` | Hồ sơ người dùng, múi giờ, giờ rảnh (`free_hours_per_day`), ngày nghỉ (`rest_days_json`), liên kết Telegram, Google OAuth & khảo sát Onboarding | `UNIQUE(email)`, `UNIQUE(telegram_chat_id)`, `UNIQUE(google_sub)` |
| 2 | `pillars` | 4 trụ cột mặc định hệ thống (`user_id IS NULL`) và danh mục tùy chỉnh của từng người dùng | `FK(user_id -> users.id ON DELETE CASCADE)`, `UNIQUE(user_id, code)` |
| 3 | `life_audits` | Lịch sử tự đánh giá thang điểm 1–10 và phân nhóm `focus` / `maintain` / `develop` | `FK(user_id -> users.id CASCADE)`, `FK(pillar_id -> pillars.id CASCADE)` |
| 4 | `goals` | Cây mục tiêu 4 cấp (`year` → `month` → `week` → `day`), loại mục tiêu (`measurable` / `project` / `habit`), `is_hard_habit`, khóa kế hoạch (`is_locked`, `version`) | Tự tham chiếu `FK(parent_id -> goals.id CASCADE)`, `FK(pillar_id -> pillars.id RESTRICT)` |
| 5 | `milestones` | Các cột mốc trung gian của mục tiêu dự án, thời lượng ước tính và thứ tự phụ thuộc | `FK(goal_id -> goals.id CASCADE)`, `FK(depends_on_id -> milestones.id SET NULL)` |
| 6 | `tasks` | Công việc hằng ngày, độ ưu tiên (`is_hard_habit`, `priority_rank`), trạng thái và 3 nhóm lý do chưa hoàn thành (`unwilling` / `no_time` / `unable`) | `FK(user_id -> users.id CASCADE)`, `FK(goal_id -> goals.id CASCADE)`, `FK(milestone_id -> milestones.id SET NULL)` |
| 7 | `progress` | Nhật ký kiểm toán mọi biến động tiến độ từ Web, Telegram Bot và AI Vision | `FK(goal_id -> goals.id CASCADE)`, `FK(task_id -> tasks.id SET NULL)` |
| 8 | `plan_revisions` | Lưu trữ snapshot JSON trước và sau mỗi lần khóa hoặc chỉnh sửa mục tiêu đã khóa | `FK(goal_id -> goals.id CASCADE)`, `FK(user_id -> users.id CASCADE)` |
| 9 | `evidence` | Lưu bằng chứng hoàn thành, dữ liệu AI Vision trích xuất, độ tin cậy (`ai_confidence`) và khiếu nại (`appeal_flag`) | Chống nộp trùng ảnh cấp tài khoản: `UNIQUE(user_id, file_hash)` |
| 10 | `notifications` | Hàng đợi thông báo Telegram bền vững trong DB, chống gửi trùng và hỗ trợ thử lại tối đa 3 lần | `UNIQUE(dedup_key)` |
| 11 | `reviews` | Báo cáo tổng kết hiệu suất tuần/tháng/năm và nhận xét từ AI | `FK(user_id -> users.id CASCADE)` |

---

## 2. Lịch sử Chuỗi Migration Alembic (`v1 → v5`)

1. `75cba085ba07` (`v1_initial_schema`): Khởi tạo toàn bộ 11 bảng chuẩn `InnoDB` + `utf8mb4`.
2. `a1f3c2d9e7b4` (`v2_user_onboarding`): Bổ sung các trường khảo sát cá nhân hóa trên bảng `users`.
3. `c3e8b9a1d4f2` (`v3_performance_indexes`): Đánh 7 Composite Indexes tối ưu truy vấn cây mục tiêu và Dashboard.
4. `d4f9a2b7c8e1` (`v4_capacity_and_weekly_review`): Đảm bảo cột lý do chưa hoàn thành trên `tasks` và thêm 3 Composite Indexes cho Capacity & Weekly Review.
5. `e5a7c1d9f3b6` (`v5_evidence_and_notifications`): Bổ sung `uq_evidence_user_hash(user_id, file_hash)` chặn tái sử dụng ảnh giữa các task khác nhau và 3 Composite Indexes cho `evidence` & `notifications`.

---

## 3. Chiến lược Đánh Chỉ mục & Kết quả Benchmark (5.000 Tasks)

Trên bộ dữ liệu thử tải **404 Goals (4 cấp) + 5.000 Tasks** (`db/benchmark_day10_11.py`):
* `CRUDTask.get_by_user_and_date`: **`1.03 ms`** (P95: `1.10 ms`) – sử dụng `ix_tasks_user_due_priority`.
* `CRUDTask.get_today_tasks_with_lineage`: **`10.43 ms`** (P95: `25.56 ms`) – dựng breadcrumb 6 mắt xích không `N+1 queries`.
* `CRUDGoal.get_pillar_progress_summary`: **`10.59 ms`** (P95: `11.70 ms`) – sử dụng `ix_goals_user_parent`.
* `CRUDGoal.get_goal_tree_cte`: **`27.39 ms`** (P95: `46.50 ms`) – dựng trọn vẹn cây JSON 4 cấp + tasks chỉ bằng 2 truy vấn SQL (Recursive CTE).

---

## 4. Quyền riêng tư Người dùng (Export & Delete)

Trong `app/crud/__init__.py` (`CRUDUser`):
* `crud.user.export_user_data(session, user_id)`: Xuất toàn bộ dữ liệu cá nhân trên 11 bảng ra cấu trúc JSON chuẩn, tự động loại bỏ `hashed_password`.
* `crud.user.delete_user_data(session, user_id)`: Xóa sạch dữ liệu của người dùng theo đúng thứ tự tô-pô khóa ngoại (gỡ `depends_on_id`, gỡ `parent_id` và xóa `goals` trước khi xóa `pillars` tùy chỉnh để không chạm `ON DELETE RESTRICT`), bảo toàn tuyệt đối 4 trụ cột hệ thống và dữ liệu của người dùng khác.

---

## 5. Hướng dẫn Vận hành, Seed & Sao lưu / Khôi phục

```bash
# 1. Nâng cấp schema lên phiên bản mới nhất (v5)
python -m alembic upgrade head

# 2. Nạp dữ liệu gốc (4 trụ cột + user mẫu) và bộ dữ liệu 7 kịch bản nghiệm thu
mysql --default-character-set=utf8mb4 -u root -p personal_os < db/seed.sql
mysql --default-character-set=utf8mb4 -u root -p personal_os < db/seed_test.sql

# 3. Chạy toàn bộ bộ kiểm thử tự động (29/29 bài test từ Ngày 1 -> 19)
pytest -v

# 4. Tạo file dump dữ liệu demo hoàn chỉnh phục vụ bảo vệ đồ án
python -m db.backup_restore backup --output db/backups/demo_final.sql

# 5. Khôi phục database từ file dump demo
python -m db.backup_restore restore --input db/backups/demo_final.sql