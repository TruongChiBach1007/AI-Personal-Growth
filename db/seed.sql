-- ============================================================================
-- SEED DATA CHUẨN (Đồng bộ với app/models.py)
-- ============================================================================

USE personal_os;

-- 1. Tạo 4 trụ cột mặc định hệ thống (user_id = NULL)
INSERT INTO pillars (id, user_id, code, name, description) VALUES
(1, NULL, 'finance', 'Tài chính & Sự nghiệp', 'Quản lý tài chính cá nhân, thu nhập và phát triển sự nghiệp'),
(2, NULL, 'intellect', 'Trí tuệ & Tri thức', 'Học tập, nâng cao kỹ năng chuyên môn và tư duy'),
(3, NULL, 'health', 'Sức khỏe', 'Thể chất, giấc ngủ, dinh dưỡng và năng lượng'),
(4, NULL, 'family', 'Gia đình & Quan hệ', 'Gia đình, bạn bè và các mối quan hệ xã hội');

-- 2. Tạo 1 người dùng mẫu (mật khẩu mẫu đã hash)
INSERT INTO users (id, email, full_name, hashed_password, timezone, free_hours_per_day, rest_days_json, morning_reminder_time, evening_reminder_time) VALUES
(1, 'duy@uet.vnu.edu.vn', 'Phan Minh Duy', '$2b$12$DummyHashedPasswordForSeedTesting1234567890', 'Asia/Ho_Chi_Minh', 4.0, '[6]', '07:00', '21:30');

-- 3. Tạo Life Audit mẫu cho người dùng số 1 trên 4 trụ cột
INSERT INTO life_audits (user_id, pillar_id, score, current_state, gap, priority_group) VALUES
(1, 1, 6, 'Sinh viên năm 2, đang tích lũy kỹ năng', 'Cần thêm dự án thực tế', 'develop'),
(1, 2, 7, 'Đang học Mạng máy tính & AI tại UET', 'Mục tiêu đạt GPA 3.6+', 'focus'),
(1, 3, 7, 'Duy trì sinh hoạt ổn định', 'Cần ngủ sớm hơn khi chạy deadline', 'maintain'),
(1, 4, 8, 'Quan hệ gia đình và bạn bè nhóm đồ án tốt', 'Duy trì kết nối thường xuyên', 'maintain');