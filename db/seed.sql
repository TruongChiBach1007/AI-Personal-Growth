-- ============================================================================
-- AI PERSONAL OPERATING SYSTEM - SEED DATA
-- ============================================================================

USE personal_os;

-- 1. Tạo 4 trụ cột mặc định của hệ thống (user_id = NULL)
INSERT INTO pillars (id, user_id, code, name, description, color_hex, icon, is_default, display_order) VALUES
(1, NULL, 'FINANCE', 'Tài chính & Sự nghiệp', 'Nghề nghiệp, thu nhập, kinh doanh, đầu tư và năng lực tạo giá trị.', '#10B981', 'briefcase', TRUE, 1),
(2, NULL, 'MIND',    'Trí tuệ & Tri thức',    'Đọc sách, học tập, tư duy phản biện và kỹ năng chuyên môn.',      '#3B82F6', 'book-open', TRUE, 2),
(3, NULL, 'HEALTH',  'Sức khỏe',              'Thể chất, tinh thần, vận động, dinh dưỡng và giấc ngủ.',          '#EF4444', 'heart-pulse', TRUE, 3),
(4, NULL, 'FAMILY',  'Gia đình & Quan hệ',    'Gia đình, người thân, bạn bè, kết nối và giao tiếp lành mạnh.',   '#F59E0B', 'users', TRUE, 4);

-- 2. Tạo 1 người dùng mẫu (Password giả định: "hashed_password_demo_123")
INSERT INTO users (
    id, email, password_hash, full_name, timezone,
    free_hours_config, days_off, notification_config, telegram_chat_id
) VALUES (
    1,
    'demo@personalos.vn',
    '$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW',
    'Nguyễn Văn Demo',
    'Asia/Ho_Chi_Minh',
    '{"mon": 2.5, "tue": 2.5, "wed": 2.5, "thu": 2.5, "fri": 2.0, "sat": 4.0, "sun": 0.0}',
    '["sun"]',
    '{"morning_time": "07:00", "evening_time": "21:30"}',
    '123456789'
);

-- 3. Tạo 1 bản Life Audit mẫu cho người dùng
INSERT INTO life_audits (
    id, user_id, period_label, ratings, free_text_notes,
    priority_tiers, time_budget_hours_per_week, ai_summary, is_confirmed, confirmed_at
) VALUES (
    1, 1, '2026',
    '{"FINANCE": 6, "MIND": 5, "HEALTH": 7, "FAMILY": 8}',
    '{"FINANCE": "Cần hoàn thiện dự án phần mềm", "MIND": "Đọc sách chưa đều", "HEALTH": "Đang duy trì chạy bộ tốt", "FAMILY": "Ổn định"}',
    '{"FINANCE": "focus", "MIND": "focus", "HEALTH": "maintain", "FAMILY": "develop"}',
    16.00,
    'Trọng tâm năm 2026 tập trung vào Tài chính & Sự nghiệp và Trí tuệ & Tri thức, duy trì nền tảng Sức khỏe.',
    TRUE, NOW()
);

-- 4. Tạo cây mục tiêu 4 cấp mẫu (Năm -> Tháng -> Tuần -> Ngày): "Đọc 48 quyển sách/năm"
-- Cấp NĂM (Chủ tịch)
INSERT INTO goals (
    id, user_id, pillar_id, parent_id, life_audit_id, title, description,
    level, goal_type, priority_tier, target_value, current_value, unit,
    progress_pct, verification_level, start_date, due_date, status, is_locked, locked_at, version
) VALUES (
    1, 1, 2, NULL, 1, 'Đọc 48 quyển sách trong năm 2026', 'Mở rộng kiến thức chuyên ngành và tư duy hệ thống',
    'year', 'measurable', 'focus', 48.00, 1.00, 'quyển',
    2.08, 'required', '2026-01-01', '2026-12-31', 'active', TRUE, NOW(), 1
);

-- Cấp THÁNG (Tổng giám đốc)
INSERT INTO goals (
    id, user_id, pillar_id, parent_id, life_audit_id, title,
    level, goal_type, priority_tier, target_value, current_value, unit,
    progress_pct, verification_level, start_date, due_date, status, is_locked, version
) VALUES (
    2, 1, 2, 1, 1, 'Tháng 1: Đọc 4 quyển sách',
    'month', 'measurable', 'focus', 4.00, 1.00, 'quyển',
    25.00, 'required', '2026-01-01', '2026-01-31', 'active', TRUE, 1
);

-- Cấp TUẦN (Sếp)
INSERT INTO goals (
    id, user_id, pillar_id, parent_id, life_audit_id, title,
    level, goal_type, priority_tier, target_value, current_value, unit,
    progress_pct, verification_level, start_date, due_date, status, is_locked, version
) VALUES (
    3, 1, 2, 2, 1, 'Tuần 1: Đọc xong quyển Designing Data-Intensive Applications (300 trang)',
    'week', 'measurable', 'focus', 300.00, 50.00, 'trang',
    16.67, 'required', '2026-01-01', '2026-01-07', 'active', TRUE, 1
);

-- Cấp NGÀY (Trưởng nhóm)
INSERT INTO goals (
    id, user_id, pillar_id, parent_id, life_audit_id, title,
    level, goal_type, priority_tier, target_value, current_value, unit,
    progress_pct, verification_level, start_date, due_date, status, is_locked, version
) VALUES (
    4, 1, 2, 3, 1, 'Ngày 1: Đọc 50 trang đầu tiên',
    'day', 'measurable', 'focus', 50.00, 50.00, 'trang',
    100.00, 'required', '2026-01-01', '2026-01-01', 'completed', TRUE, 1
);

-- 5. Lưu bản chụp khóa mục tiêu gốc vào Plan_Revisions
INSERT INTO plan_revisions (goal_id, user_id, version_number, change_reason, snapshot_data) VALUES (
    1, 1, 1, 'Khóa phiên bản mục tiêu gốc sau khi duyệt kế hoạch năm.',
    '{"title": "Đọc 48 quyển sách trong năm 2026", "target_value": 48, "unit": "quyển", "monthly_target": 4, "weekly_target": 1}'
);

-- 6. Tạo Task mẫu cho cấp Ngày
INSERT INTO tasks (
    id, user_id, goal_id, title, priority, scheduled_date, due_date,
    estimated_minutes, actual_minutes, target_value, actual_value, unit,
    requires_evidence, status, completed_at
) VALUES
(1, 1, 4, 'Đọc chương 1-2 (trang 1 đến 50)', 'high', CURDATE(), CURDATE(), 60, 55, 50.00, 50.00, 'trang', TRUE, 'done', NOW()),
(2, 1, 3, 'Đọc chương 3-4 (trang 51 đến 100)', 'high', CURDATE(), CURDATE(), 60, NULL, 50.00, 0.00, 'trang', TRUE, 'todo', NULL);