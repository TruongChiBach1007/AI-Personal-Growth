# HỢP ĐỒNG API (API CONTRACT v2.1) - AI PERSONAL OPERATING SYSTEM
**Đầu mối phụ trách:** Bách (Backend Lead & AI Core)  
**Cập nhật mới nhất:** Bổ sung **Hard Habit (Ghim việc bắt buộc lên đầu Catalog)**, **Tự tạo Catalog tùy chỉnh**, **Adaptive Item Workload (Bài toán sách 1.000 trang)** và **Ad-hoc Project Injection (Chèn dự án 30 ngày tự động cân bằng tải)**.

---

## 1. Các tính năng cá nhân hóa & AI Planner nâng cao (MỚI)

### 1.1. Chế độ `Hard Habit` (Việc bắt buộc phải làm trong ngày - Ghim đầu Catalog)
- **Khi tạo Goal (`POST /goals` hoặc `POST /planner/draft`):** Truyền thêm `"is_hard_habit": true` (VD: *Tập Gym 5 buổi/tuần*).
- **Bật/tắt linh hoạt cho từng Task lẻ (`PUT /tasks/{task_id}/toggle-hard-habit?is_hard_habit=true`):** Cho phép người dùng ghim hoặc bỏ ghim bất kỳ việc nào trong ngày.
- **Cơ chế ưu tiên hiển thị & bảo vệ:**
  1. Trong `GET /dashboard` và `GET /tasks/today`, các nhiệm vụ có `is_hard_habit = true` luôn có `priority_rank = 1`, gắn nhãn `📌 HARD HABIT (BẮT BUỘC)` và **luôn được đẩy lên vị trí đầu tiên** trong mục Catalog đó (`tasks_by_catalog -> pinned_hard_habits`).
  2. Khi người dùng chèn dự án đột xuất gây quá tải, các nhiệm vụ `Hard Habit` được **bảo vệ 100%** (không bao giờ bị cắt giảm thời lượng).

### 1.2. Giải quyết bài toán "Sách 1.000 trang / Mỗi ngày chỉ đọc được 50 trang"
- **Endpoint:** `POST /planner/adapt-item-workload`
- **Payload mẫu:**
```json
{
  "goal_id": 1,
  "item_title": "Sách Deep Learning Toàn Tập (1000 trang)",
  "actual_workload": 1000,
  "workload_unit": "trang",
  "daily_capacity": 50,
  "standard_unit_equivalent": 300,
  "start_date": "2026-11-06"
}
```
- **Cách AI Planner xử lý:**
  - Tính ra cần `20 ngày làm việc` (`1000 / 50`), tự động trải phẳng lịch đọc cuốn sách này ra `~3.3 tuần` (mỗi ngày đúng 50 trang: *Trang 1-50, Trang 51-100...*), tuyệt đối không ép người dùng đọc 167 trang/ngày.
  - Tự động quy đổi cuốn 1.000 trang tương đương **`3.33 quyển sách chuẩn`** (`equivalent_standard_units = 3.33`) để ghi nhận đúng nỗ lực vào mục tiêu tháng/năm.

### 1.3. Giải quyết bài toán "Chèn dự án lập trình deadline 30 ngày vào lịch đang chạy"
- **Endpoint:** `POST /planner/inject-project`
- **Payload mẫu:**
```json
{
  "pillar_id": 1,
  "project_title": "Dự án lập trình Web AI trong 30 ngày",
  "total_estimated_hours": 45.0,
  "start_date": "2026-11-06",
  "deadline_days": 30,
  "auto_throttle_elastic_tasks": true
}
```
- **Cách AI Planner xử lý:**
  - Tạo ngay 1 `Sprint Goal` 30 ngày trong Catalog được chọn, tự động chia thành **4 Pha kỹ thuật** (Thiết kế -> Code Core -> Tích hợp & Test -> Đóng gói) và rải thành nhiệm vụ cụ thể cho từng ngày làm việc.
  - **Tự động cân bằng tải (Auto-Rebalancing):** Giữ nguyên 100% các việc `Hard Habit` (như Tập Gym), đồng thời tự động giảm nhẹ 40% thời lượng/khối lượng của các nhiệm vụ mềm (`Elastic Tasks`) trong đúng 30 ngày đó để người dùng không bị cháy lịch.

### 1.4. Tự tạo thêm Catalog riêng (`POST /pillars`)
- 4 trụ cột chỉ đóng vai trò là 4 Catalog gợi ý ban đầu. Người dùng có thể gọi `POST /pillars` (`code`, `name`, `description`) để tạo thêm bất kỳ danh mục nào phù hợp với bản thân.
### 1.5. Khảo sát cá nhân hóa sau khi tạo tài khoản (POST /auth/onboarding)

### 1.6. Chuyên gia AI 4 Trụ cột & Kho tài liệu NotebookLM (`/expert/*`)
- **`GET /expert/personas`**: Lấy thông tin Chuyên gia AI tương ứng với từng Trụ cột (PT Sức khỏe, Cố vấn Tài chính & Sự nghiệp, Chuyên gia Học tập, Coach Giao tiếp & Gia đình...) kèm tóm tắt hồ sơ cá nhân hóa của người dùng.
- **`POST /expert/sources/upload` & `POST /expert/sources/link`**: Tải file (`PDF`, `DOCX`, `TXT`, `MD`) hoặc gắn `Link YouTube` / `Link Web` vào Notebook của từng trụ cột -> tự động trích xuất văn bản, chia đoạn kèm mốc trang/thời gian và sinh bản tóm tắt `summary` + `key_points`.
- **`PATCH /expert/sources/{id}/toggle` & `DELETE /expert/sources/{id}`**: Bật/tắt nguồn tài liệu được đưa vào phiên tư vấn hoặc xóa nguồn.
- **`POST /expert/sessions` & `POST /expert/chat`**: Boxchat hội thoại nhiều lượt để Chuyên gia AI đặt câu hỏi khai thác thông tin, tư vấn chuyên sâu (có trích dẫn `citations` nếu dùng nguồn ngoài) và tổng hợp thành `AIPlanDraftSchema` (`proposed_plan`) khớp với quỹ thời gian rảnh thực tế của người dùng.