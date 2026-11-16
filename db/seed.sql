-- ============================================================================
-- SEED DATA CHUẨN (MySQL 8, đồng bộ với app/models.py)
-- Chạy sau khi đã có bảng (alembic upgrade head):
--   mysql --default-character-set=utf8mb4 -u posuser -p personal_os < db/seed.sql
-- Chạy lại nhiều lần vẫn an toàn (không tạo trùng).
-- Lưu ý: bảng do Alembic tạo KHÔNG có DEFAULT cấp DB nên các cột NOT NULL như created_at phải ghi rõ.
-- ============================================================================

-- 1. 4 trụ cột mặc định hệ thống (user_id = NULL)
INSERT IGNORE INTO pillars (id, user_id, code, name, description) VALUES
(1, NULL, 'finance',   'Tài chính & Sự nghiệp', 'Quản lý tài chính cá nhân, thu nhập và phát triển sự nghiệp'),
(2, NULL, 'intellect', 'Trí tuệ & Tri thức',    'Học tập, nâng cao kỹ năng chuyên môn và tư duy'),
(3, NULL, 'health',    'Sức khỏe',              'Thể chất, giấc ngủ, dinh dưỡng và năng lượng'),
(4, NULL, 'family',    'Gia đình & Quan hệ',    'Gia đình, bạn bè và các mối quan hệ xã hội');

-- 2. 1 người dùng mẫu (mật khẩu mẫu đã hash)
INSERT IGNORE INTO users
  (id, email, full_name, hashed_password, timezone, free_hours_per_day, rest_days_json,
   morning_reminder_time, evening_reminder_time, created_at)
VALUES
  (1, 'duy@uet.vnu.edu.vn', 'Phan Minh Duy', '$2b$12$DummyHashedPasswordForSeedTesting1234567890',
   'Asia/Ho_Chi_Minh', 4.0, '[6]', '07:00', '21:30', UTC_TIMESTAMP());

-- 3. Life Audit mẫu của user 1 trên 4 trụ cột (chỉ chèn nếu user 1 chưa có audit nào)
INSERT INTO life_audits (user_id, pillar_id, score, current_state, gap, priority_group, created_at)
SELECT v.user_id, v.pillar_id, v.score, v.current_state, v.gap, v.priority_group, v.created_at
FROM (
  SELECT 1 AS user_id, 1 AS pillar_id, 6 AS score,
         'Sinh viên năm 2, đang tích lũy kỹ năng' AS current_state,
         'Cần thêm dự án thực tế' AS gap, 'develop' AS priority_group, UTC_TIMESTAMP() AS created_at
  UNION ALL SELECT 1, 2, 7, 'Đang học Mạng máy tính & AI tại UET', 'Mục tiêu đạt GPA 3.6+', 'focus', UTC_TIMESTAMP()
  UNION ALL SELECT 1, 3, 7, 'Duy trì sinh hoạt ổn định', 'Cần ngủ sớm hơn khi chạy deadline', 'maintain', UTC_TIMESTAMP()
  UNION ALL SELECT 1, 4, 8, 'Quan hệ gia đình và bạn bè nhóm đồ án tốt', 'Duy trì kết nối thường xuyên', 'maintain', UTC_TIMESTAMP()
) AS v
WHERE EXISTS (SELECT 1 FROM users WHERE id = 1)
  AND NOT EXISTS (SELECT 1 FROM life_audits WHERE user_id = 1);