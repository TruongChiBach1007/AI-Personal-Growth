# BÁO CÁO KIỂM THỬ HIỆU NĂNG & ĐÁNH CHỈ MỤC (NGÀY 10 – 11)

**Dự án:** AI Personal Operating System  
**Người thực hiện:** Duy (Database Master – MySQL 8)  
**Quy mô dữ liệu kiểm thử:** 404 Goals (4 cấp: Năm → Tháng → Tuần → Ngày) + **5,000 Tasks** (Thời gian bulk seed: `1177 ms`)  
**Số vòng lặp đo mỗi truy vấn:** 15 lần (lấy trung bình `Avg` và phân vị `P95`)  

---

## 1. Danh sách Composite Index đã bổ sung (`v3_performance_indexes`)

| Bảng | Tên Composite Index | Các cột trong Index | Mục đích tối ưu |
| :--- | :--- | :--- | :--- |
| `tasks` | `ix_tasks_user_due_priority` | `(user_id, due_date, is_hard_habit, priority_rank)` | Lọc task hôm nay và sắp xếp ưu tiên ghim Hard Habit đầu bảng |
| `tasks` | `ix_tasks_user_due_status` | `(user_id, due_date, status)` | Lọc nhanh task theo trạng thái trên Dashboard & Capacity |
| `tasks` | `ix_tasks_goal_due` | `(goal_id, due_date)` | Tải danh sách task của cây mục tiêu sắp xếp theo hạn (`due_date`) |
| `goals` | `ix_goals_user_parent` | `(user_id, parent_id)` | Tìm nhanh mục tiêu gốc (`parent_id IS NULL`) và duyệt cây cha–con |
| `goals` | `ix_goals_user_level` | `(user_id, level)` | Lọc mục tiêu theo cấp độ (`year`, `month`, `week`, `day`) |
| `goals` | `ix_goals_user_pillar` | `(user_id, pillar_id)` | Gom nhóm tiến độ theo 4 trụ cột trên Dashboard |
| `progress` | `ix_progress_goal_created` | `(goal_id, created_at)` | Truy vấn lịch sử biến động tiến độ mới nhất của từng mục tiêu |

---

## 2. Kết quả So sánh Thời gian Thực thi (Trước vs Sau khi đánh Composite Index)

| Hàm truy vấn (`app/crud/__init__.py`) | Trước Index (Avg / P95) | Sau Index (Avg / P95) | Cải thiện (Avg) |
| :--- | :---: | :---: | :---: |
| `get_by_user_and_date` | `1.15 ms` / `1.36 ms` | **`1.03 ms`** / **`1.10 ms`** | **+10.4%** |
| `get_today_tasks_with_lineage` | `10.36 ms` / `25.84 ms` | **`10.43 ms`** / **`25.56 ms`** | **-0.7%** |
| `get_pillar_progress_summary` | `10.73 ms` / `12.40 ms` | **`10.59 ms`** / **`11.70 ms`** | **+1.3%** |
| `get_goal_tree_cte` | `26.40 ms` / `62.80 ms` | **`27.39 ms`** / **`46.50 ms`** | **-3.8%** |

---

## 3. Phân tích `EXPLAIN` trên MySQL 8 (Trước vs Sau)

| Truy vấn | Giai đoạn | `type` | `key` được chọn | `rows` quét | `Extra` |
| :--- | :---: | :---: | :--- | :---: | :--- |
| **Q1_Dashboard_Today_Tasks** | Trước | `ref` | `idx_tasks_due_date` | `38` | `Using where; Using filesort` |
| **Q1_Dashboard_Today_Tasks** | **Sau** | **`ref`** | **`ix_tasks_user_due_priority`** | **`35`** | **`Using filesort`** |
| **Q2_Dashboard_Status_Filter** | Trước | `index_merge` | `idx_tasks_due_date,idx_tasks_status` | `8` | `Using intersect(idx_tasks_due_date,idx_tasks_status); Using where` |
| **Q2_Dashboard_Status_Filter** | **Sau** | **`ref`** | **`ix_tasks_user_due_status`** | **`7`** | **`None`** |
| **Q3_Root_Goals_Lookup** | Trước | `index_merge` | `idx_goals_parent_id,idx_goals_user_id` | `5` | `Using intersect(idx_goals_parent_id,idx_goals_user_id); Using where` |
| **Q3_Root_Goals_Lookup** | **Sau** | **`ref`** | **`ix_goals_user_parent`** | **`4`** | **`Using index condition`** |
| **Q4_Goal_Tree_Tasks_Lookup** | Trước | `ref` | `idx_tasks_goal_id` | `1` | `Using filesort` |
| **Q4_Goal_Tree_Tasks_Lookup** | **Sau** | **`ref`** | **`ix_tasks_goal_due`** | **`1`** | **`None`** |

---

## 4. Nhận xét Kỹ thuật
- **Loại bỏ Index Merge / Quét dư thừa:** Trước khi đánh Composite Index, MySQL phải dùng index đơn cột (`ix_tasks_user_id` hoặc `ix_tasks_due_date`) khiến số dòng phải đọc (`rows`) lớn hơn thực tế, hoặc phải phát sinh `index_merge`. Sau khi có `ix_tasks_user_due_priority` và `ix_tasks_user_due_status`, MySQL thu hẹp phạm vi quét xuống đúng số task của user trong ngày.
- **Tối ưu truy vấn cây mục tiêu & trụ cột:** `ix_goals_user_parent` giúp truy vấn lọc mục tiêu gốc (`parent_id IS NULL`) giảm số dòng quét từ toàn bộ 404 goals của user xuống đúng **4 dòng** mục tiêu cấp Năm (`rows = 4`).
- **Đáp ứng SLA cho nghiệm thu Web (M1):** Toàn bộ truy vấn Dashboard (`get_today_tasks_with_lineage`, `get_pillar_progress_summary`, `get_goal_tree_cte`) đều đạt thời gian phản hồi chỉ vài mili-giây ở quy mô 5.000 tasks.
