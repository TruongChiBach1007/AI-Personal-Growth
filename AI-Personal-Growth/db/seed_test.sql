-- ============================================================================
-- SEED DATA NGHIỆM THU 7 KỊCH BẢN QUAN TRỌNG (NGÀY 18 - 19)
-- Dự án: AI Personal Operating System (MySQL 8.0+ / TiDB Cloud)
-- Phụ trách: Duy (Database Master)
-- ============================================================================

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

-- 0. Đảm bảo 4 trụ cột mặc định hệ thống luôn tồn tại
INSERT IGNORE INTO pillars (id, user_id, code, name, description) VALUES
(1, NULL, 'finance',   'Tài chính & Sự nghiệp', 'Quản lý tài chính cá nhân, thu nhập và phát triển sự nghiệp'),
(2, NULL, 'intellect', 'Trí tuệ & Tri thức',    'Học tập, nâng cao kỹ năng chuyên môn và tư duy'),
(3, NULL, 'health',    'Sức khỏe',              'Thể chất, giấc ngủ, dinh dưỡng và năng lượng'),
(4, NULL, 'family',    'Gia đình & Quan hệ',    'Gia đình, bạn bè và các mối quan hệ xã hội');

-- Làm sạch triệt để dữ liệu mẫu của 2 user nghiệm thu (900101, 900102) nếu chạy lại nhiều lần
DELETE FROM evidence WHERE user_id IN (900101, 900102) OR id IN (906001, 906002, 906020);
DELETE FROM progress WHERE user_id IN (900101, 900102) OR id IN (909001, 909002, 909003, 909004, 909020);
DELETE FROM notifications WHERE user_id IN (900101, 900102) OR id IN (907001, 907002, 907003, 907020);
DELETE FROM reviews WHERE user_id IN (900101, 900102) OR id IN (908001, 908020);
DELETE FROM plan_revisions WHERE user_id IN (900101, 900102) OR id IN (905001, 905002);
DELETE FROM life_audits WHERE user_id IN (900101, 900102) OR id IN (904001, 904002, 904003, 904004, 904005);
DELETE FROM tasks WHERE user_id IN (900101, 900102) OR id IN (902001, 902002, 902003, 902004, 902005, 902006, 902007, 902008, 902020);
DELETE FROM milestones WHERE goal_id IN (901001, 901002, 901003, 901004, 901005, 901006, 901020) OR id IN (903001, 903002);
DELETE FROM goals WHERE user_id IN (900101, 900102) OR id IN (901001, 901002, 901003, 901004, 901005, 901006, 901020);
DELETE FROM pillars WHERE user_id IN (900101, 900102) OR id IN (900101, 900102);
DELETE FROM users WHERE id IN (900101, 900102) OR email IN ('duy.acceptance@uet.vnu.edu.vn', 'bach.isolated@uet.vnu.edu.vn');

-- ============================================================================
-- KỊCH BẢN 1 & 7: ĐĂNG KÝ 2 USER ĐỘC LẬP, TRỤ CỘT TÙY CHỈNH & LIFE AUDIT
-- ============================================================================
INSERT INTO users (
    id, email, full_name, hashed_password, timezone, free_hours_per_day, rest_days_json,
    morning_reminder_time, evening_reminder_time, telegram_chat_id, telegram_link_code,
    google_sub, occupation, main_goal, interests_json, health_status, health_note,
    onboarding_completed, created_at
) VALUES
(
    900101, 'duy.acceptance@uet.vnu.edu.vn', 'Phan Minh Duy (Acceptance)',
    '$2b$12$DummyHashedPasswordForSeedTesting1234567890', 'Asia/Ho_Chi_Minh',
    3.0, '[6]', '07:00', '21:30', 'tg_duy_101', 'DUY101', NULL,
    'Sinh viên Mạng máy tính UET', 'Đạt GPA 3.6+ và hoàn thành đồ án AI Personal OS',
    '["Cybersecurity", "Database", "Gym"]', 'healthy', 'Thể lực tốt', 1, UTC_TIMESTAMP()
),
(
    900102, 'bach.isolated@uet.vnu.edu.vn', 'Trương Chí Bách (Isolated User)',
    '$2b$12$DummyHashedPasswordForSeedTesting1234567890', 'Asia/Ho_Chi_Minh',
    4.0, '[5, 6]', '07:30', '22:00', 'tg_bach_102', 'BACH02', NULL,
    'Backend & AI Lead', 'Xây dựng hệ thống AI Planner chuẩn xác',
    '["FastAPI", "LLM", "Reading"]', 'healthy', 'Ổn định', 1, UTC_TIMESTAMP()
);

-- Trụ cột tùy chỉnh riêng cho từng User (kiểm chứng cô lập và FK ON DELETE RESTRICT)
INSERT INTO pillars (id, user_id, code, name, description) VALUES
(900101, 900101, 'cybersec',    'An toàn thông tin & Mạng', 'Danh mục chuyên ngành riêng của Duy'),
(900102, 900102, 'ai_research', 'Nghiên cứu AI Backend',    'Danh mục chuyên ngành riêng của Bách');

-- Life Audit 4 trụ cột của User 900101 và 1 bản ghi của User 900102
INSERT INTO life_audits (id, user_id, pillar_id, score, current_state, gap, priority_group, created_at) VALUES
(904001, 900101, 1, 6, 'Sinh viên năm 2 đang tích lũy dự án thực tế', 'Cần hoàn thiện portfolio kỹ thuật', 'develop', UTC_TIMESTAMP()),
(904002, 900101, 2, 8, 'Đang học sâu Mạng máy tính, CSDL & AI tại UET', 'Mục tiêu đạt học bổng & GPA 3.6+', 'focus', UTC_TIMESTAMP()),
(904003, 900101, 3, 7, 'Tập luyện thể thao đều đặn', 'Cần giữ kỷ luật ngủ trước 23h30', 'maintain', UTC_TIMESTAMP()),
(904004, 900101, 4, 8, 'Gia đình và nhóm đồ án gắn kết tốt', 'Duy trì chia sẻ cuối tuần', 'maintain', UTC_TIMESTAMP()),
(904005, 900102, 2, 9, 'Nắm vững kiến trúc Backend & LLM', 'Tối ưu độ trễ gọi API AI', 'focus', UTC_TIMESTAMP());

-- ============================================================================
-- KỊCH BẢN 1, 2 & 3: CÂY MỤC TIÊU 4 CẤP (NĂM -> THÁNG -> TUẦN -> NGÀY),
-- HARD HABIT & DỰ ÁN CÓ MILESTONE
-- ============================================================================
INSERT INTO goals (
    id, user_id, pillar_id, parent_id, title, description, level, goal_type,
    target_value, current_value, unit, frequency_per_week, is_hard_habit,
    daily_throughput_limit, start_date, deadline, verification_level,
    assumptions_json, is_locked, version, status, created_at
) VALUES
(
    901001, 900101, 2, NULL,
    'Đọc 48 cuốn sách chuyên ngành Mạng & Hệ phân tán',
    'Mục tiêu năm đã khóa và điều chỉnh nâng định mức từ 36 lên 48 quyển',
    'year', 'measurable', 48.0, 24.0, 'quyển', NULL, 0, NULL,
    DATE_SUB(CURDATE(), INTERVAL 60 DAY), DATE_ADD(CURDATE(), INTERVAL 305 DAY),
    'required', '["Đọc trung bình 50 trang mỗi ngày làm việc"]', 1, 2, 'active', UTC_TIMESTAMP()
),
(
    901002, 900101, 2, 901001,
    'Tháng hiện tại: Hoàn thành 4 cuốn sách Thiết kế Hệ thống & CSDL',
    'Mục tiêu cấp tháng thuộc cây mục tiêu năm 901001',
    'month', 'measurable', 4.0, 2.0, 'quyển', NULL, 0, NULL,
    DATE_SUB(CURDATE(), INTERVAL 15 DAY), DATE_ADD(CURDATE(), INTERVAL 15 DAY),
    'required', '["Mỗi tuần hoàn thành 1 cuốn 300-350 trang"]', 1, 1, 'active', UTC_TIMESTAMP()
),
(
    901003, 900101, 2, 901002,
    'Tuần hiện tại: Đọc xong cuốn Designing Data-Intensive Applications',
    'Mục tiêu cấp tuần thuộc tháng 901002',
    'week', 'measurable', 350.0, 175.0, 'trang', NULL, 0, NULL,
    DATE_SUB(CURDATE(), INTERVAL 3 DAY), DATE_ADD(CURDATE(), INTERVAL 4 DAY),
    'required', '["Chia đều 50 trang/ngày"]', 1, 1, 'active', UTC_TIMESTAMP()
),
(
    901004, 900101, 2, 901003,
    'Mục tiêu ngày: Đọc 100 trang chương Replication & Partitioning',
    'Mục tiêu cấp ngày (lá) gắn trực tiếp với các Task đọc sách hôm nay',
    'day', 'measurable', 100.0, 50.0, 'trang', NULL, 0, 50.0,
    CURDATE(), CURDATE(),
    'required', '["Chia làm 2 phiên đọc sáng và tối"]', 1, 1, 'active', UTC_TIMESTAMP()
),
(
    901005, 900101, 3, NULL,
    'Tập Gym & Cardio duy trì thể lực 5 buổi/tuần',
    'Thói quen cứng bắt buộc duy trì, ghim đầu bảng và không bị cắt giảm',
    'year', 'habit', 240.0, 60.0, 'buổi', 5, 1, NULL,
    DATE_SUB(CURDATE(), INTERVAL 60 DAY), DATE_ADD(CURDATE(), INTERVAL 305 DAY),
    'encouraged', '["Tập 90 phút mỗi buổi chiều"]', 1, 1, 'active', UTC_TIMESTAMP()
),
(
    901006, 900101, 900101, NULL,
    'Dự án Lab Phân tích gói tin Wireshark & Bảo mật mạng',
    'Dự án thực hành trên danh mục tùy chỉnh của User 900101',
    'month', 'project', 100.0, 40.0, 'percent', NULL, 0, NULL,
    DATE_SUB(CURDATE(), INTERVAL 14 DAY), DATE_ADD(CURDATE(), INTERVAL 16 DAY),
    'required', '["Hoàn thành 2 milestone thực hành"]', 1, 1, 'active', UTC_TIMESTAMP()
),
(
    901020, 900102, 900102, NULL,
    'Tối ưu hóa Prompt AI Planner đạt độ chính xác 98%',
    'Mục tiêu riêng của Bách, hoàn toàn tách biệt với Duy',
    'year', 'project', 100.0, 80.0, 'percent', NULL, 1, NULL,
    DATE_SUB(CURDATE(), INTERVAL 30 DAY), DATE_ADD(CURDATE(), INTERVAL 180 DAY),
    'required', '["Benchmark trên 50 kịch bản mẫu"]', 1, 1, 'active', UTC_TIMESTAMP()
);

-- ============================================================================
-- KỊCH BẢN 2: LỊCH SỬ PHIÊN BẢN MỤC TIÊU ĐÃ KHÓA (PLAN_REVISIONS: v1 -> v2)
-- ============================================================================
INSERT INTO plan_revisions (
    id, goal_id, user_id, version, reason,
    previous_snapshot_json, new_snapshot_json, confirmed_at
) VALUES
(
    905001, 901001, 900101, 1,
    'Khởi tạo và khóa phiên bản mục tiêu gốc (36 quyển/năm)',
    '{}',
    '{"id": 901001, "title": "Đọc 36 cuốn sách chuyên ngành Mạng", "target_value": 36.0, "version": 1, "is_locked": true}',
    DATE_SUB(UTC_TIMESTAMP(), INTERVAL 10 DAY)
),
(
    905002, 901001, 900101, 2,
    'Tăng định mức từ 36 lên 48 quyển/năm sau khi tối ưu khung giờ đọc buổi sáng',
    '{"id": 901001, "title": "Đọc 36 cuốn sách chuyên ngành Mạng", "target_value": 36.0, "version": 1, "is_locked": true}',
    '{"id": 901001, "title": "Đọc 48 cuốn sách chuyên ngành Mạng & Hệ phân tán", "target_value": 48.0, "version": 2, "is_locked": true}',
    DATE_SUB(UTC_TIMESTAMP(), INTERVAL 2 DAY)
);

-- ============================================================================
-- KỊCH BẢN 6: MILESTONES (1 HOÀN THÀNH, 1 TRỄ HẠN CHƯA HOÀN THÀNH)
-- ============================================================================
INSERT INTO milestones (
    id, goal_id, title, order_index, estimated_hours, depends_on_id, deadline, is_completed
) VALUES
(
    903001, 901006, 'Milestone 1: Dựng mô hình mạng ảo hóa và cấu hình định tuyến',
    1, 6.0, NULL, DATE_SUB(CURDATE(), INTERVAL 5 DAY), 1
),
(
    903002, 901006, 'Milestone 2: Bắt gói tin TCP 3-way Handshake và viết báo cáo phân tích',
    2, 8.0, 903001, DATE_SUB(CURDATE(), INTERVAL 2 DAY), 0
);

-- ============================================================================
-- KỊCH BẢN 1, 3, 6 & 7: TASKS TRONG TUẦN & HÔM NAY
-- ============================================================================
INSERT INTO tasks (
    id, user_id, goal_id, milestone_id, title, due_date, estimated_minutes,
    target_value, completed_value, unit, is_hard_habit, priority_rank, status,
    incomplete_reason_type, incomplete_reason_note, requires_evidence, created_at
) VALUES
(
    902001, 900101, 901004, NULL, 'Đọc 50 trang phần 1: Chương Replication',
    CURDATE(), 60, 50.0, 50.0, 'trang', 0, 2, 'completed',
    NULL, NULL, 1, UTC_TIMESTAMP()
),
(
    902002, 900101, 901004, NULL, 'Đọc 50 trang phần 2: Chương Partitioning',
    CURDATE(), 60, 50.0, 0.0, 'trang', 0, 2, 'pending',
    NULL, NULL, 1, UTC_TIMESTAMP()
),
(
    902003, 900101, 901005, NULL, 'Hard Habit: Tập Gym & Cardio 90 phút buổi chiều',
    CURDATE(), 90, 1.0, 0.0, 'buổi', 1, 1, 'pending',
    NULL, NULL, 1, UTC_TIMESTAMP()
),
(
    902004, 900101, 901006, 903002, 'Phân tích tập file pcap bằng Wireshark',
    CURDATE(), 120, 1.0, 0.0, 'bài lab', 0, 3, 'pending',
    NULL, NULL, 0, UTC_TIMESTAMP()
),
(
    902005, 900101, 901006, 903002, 'Viết script lọc gói tin SYN/ACK tự động',
    DATE_SUB(CURDATE(), INTERVAL 3 DAY), 90, 1.0, 0.0, 'script', 0, 2, 'missed',
    'no_time', 'Lịch học thực hành trên trường kéo dài cả ngày không kịp làm', 0, UTC_TIMESTAMP()
),
(
    902006, 900101, 901006, 903002, 'Cấu hình mirror port trên switch ảo hóa',
    DATE_SUB(CURDATE(), INTERVAL 2 DAY), 60, 1.0, 0.0, 'task', 0, 2, 'missed',
    'unable', 'Gặp lỗi driver card mạng ảo chưa tương thích kernel', 0, UTC_TIMESTAMP()
),
(
    902007, 900101, 901003, NULL, 'Tóm tắt ghi chú chương 4 vào Notion',
    DATE_SUB(CURDATE(), INTERVAL 1 DAY), 45, 1.0, 0.0, 'bản ghi', 0, 3, 'delayed',
    'unwilling', 'Buổi tối mệt nên chủ động dời lịch sang cuối tuần', 0, UTC_TIMESTAMP()
),
(
    902008, 900101, 901005, NULL, 'Hard Habit: Tập Gym buổi chiều hôm qua',
    DATE_SUB(CURDATE(), INTERVAL 1 DAY), 90, 1.0, 1.0, 'buổi', 1, 1, 'completed',
    NULL, NULL, 0, UTC_TIMESTAMP()
),
(
    902020, 900102, 901020, NULL, 'Viết bộ test phân loại 15 mục tiêu cho AI Planner',
    CURDATE(), 90, 15.0, 15.0, 'test_cases', 1, 1, 'completed',
    NULL, NULL, 1, UTC_TIMESTAMP()
);

-- ============================================================================
-- KỊCH BẢN 1: NHẬT KÝ CỘNG DỒN TIẾN ĐỘ (PROGRESS)
-- ============================================================================
INSERT INTO progress (
    id, user_id, goal_id, task_id, delta_value, new_value, source, note, created_at
) VALUES
(909001, 900101, 901004, 902001, 50.0, 50.0,  'ai_vision', 'Hoàn thành 50 trang sách có ảnh minh chứng hợp lệ', UTC_TIMESTAMP()),
(909002, 900101, 901003, NULL,   50.0, 175.0, 'ai_vision', 'Auto rollup (week): 50.0%', UTC_TIMESTAMP()),
(909003, 900101, 901002, NULL,   0.5,  2.0,   'ai_vision', 'Auto rollup (month): 50.0%', UTC_TIMESTAMP()),
(909004, 900101, 901001, NULL,   4.0,  24.0,  'ai_vision', 'Auto rollup (year): 50.0%', UTC_TIMESTAMP()),
(909020, 900102, 901020, 902020, 20.0, 80.0,  'web',       'Cập nhật tiến độ độc lập của User 900102', UTC_TIMESTAMP());

-- ============================================================================
-- KỊCH BẢN 4: BẰNG CHỨNG AI VISION (ACCEPTED >= 0.8, NEEDS_SUPPLEMENT < 0.5,
-- KHIẾU NẠI APPEAL & CHỐNG TRÙNG FILE_HASH SHA-256)
-- ============================================================================
INSERT INTO evidence (
    id, user_id, task_id, evidence_type, file_path_or_url, file_hash,
    ai_extracted_json, ai_confidence, status, appeal_flag, appeal_note, created_at
) VALUES
(
    906001, 900101, 902001, 'image', 'uploads/duy_ddia_page50.jpg',
    'sha256_duy_valid_ddia_page_50_hash_001',
    '{"book_title": "Designing Data-Intensive Applications", "pages_read": 50, "is_relevant": true}',
    0.94, 'accepted', 0, NULL, UTC_TIMESTAMP()
),
(
    906002, 900101, 902002, 'image', 'uploads/duy_blurry_note.jpg',
    'sha256_duy_blurry_note_hash_002',
    '{"warning": "Ảnh chụp thiếu sáng hơi mờ", "is_anomaly_or_blurry": true}',
    0.36, 'needs_supplement', 1,
    'Ảnh chụp ban đêm hơi tối nhưng vẫn rõ tiêu đề chương Partitioning, xin duyệt bổ sung',
    UTC_TIMESTAMP()
),
(
    906020, 900102, 902020, 'link', 'https://github.com/TruongChiBach1007/AI-Personal-Growth/pull/18',
    'sha256_bach_pr18_commit_hash_020',
    '{"pr_number": 18, "tests_passed": 15}',
    0.98, 'accepted', 0, NULL, UTC_TIMESTAMP()
);

-- ============================================================================
-- KỊCH BẢN 5: HÀNG ĐỢI THÔNG BÁO TELEGRAM (CHỐNG TRÙNG DEDUP_KEY & THỬ LẠI 3 LẦN)
-- ============================================================================
INSERT INTO notifications (
    id, user_id, notification_type, dedup_key, message_text,
    status, retry_count, last_error, scheduled_at, sent_at, created_at
) VALUES
(
    907001, 900101, 'morning_digest', 'morning_digest:900101:seed_today',
    'Chào buổi sáng Duy! Hôm nay bạn có 1 Hard Habit (Tập Gym) và 2 nhiệm vụ học tập.',
    'sent', 0, NULL, UTC_TIMESTAMP(), UTC_TIMESTAMP(), UTC_TIMESTAMP()
),
(
    907002, 900101, 'evening_summary', 'evening_summary:900101:seed_today',
    'Tổng kết tối: Bạn đã hoàn thành 50 trang sách, còn 1 Hard Habit đang chờ thực hiện.',
    'pending', 1, 'Telegram API timeout (attempt 1/3)',
    DATE_SUB(UTC_TIMESTAMP(), INTERVAL 5 MINUTE), NULL, UTC_TIMESTAMP()
),
(
    907003, 900101, 'weekly_review', 'weekly_review:900101:seed_last_week',
    'Báo cáo tuần trước của Duy',
    'failed', 3, 'Network unreachable after 3 retries (max_retries=3 reached)',
    DATE_SUB(UTC_TIMESTAMP(), INTERVAL 1 DAY), NULL, UTC_TIMESTAMP()
),
(
    907020, 900102, 'morning_digest', 'morning_digest:900102:seed_today',
    'Chào buổi sáng Bách! Danh sách công việc AI Backend hôm nay.',
    'sent', 0, NULL, UTC_TIMESTAMP(), UTC_TIMESTAMP(), UTC_TIMESTAMP()
);

-- ============================================================================
-- KỊCH BẢN 6: BÁO CÁO ĐÁNH GIÁ TUẦN (WEEKLY PERFORMANCE REVIEW)
-- ============================================================================
INSERT INTO reviews (
    id, user_id, review_type, period_start, period_end,
    completion_rate, evidence_rate, summary_stats_json, ai_feedback, created_at
) VALUES
(
    908001, 900101, 'weekly',
    DATE_SUB(CURDATE(), INTERVAL 6 DAY), CURDATE(),
    25.0, 50.0,
    '{"total_tasks": 8, "completed_tasks": 2, "delayed_milestones_count": 1, "reasons_breakdown": {"no_time": 1, "unable": 1, "unwilling": 1}}',
    'Tuần này bạn duy trì tốt việc đọc sách có bằng chứng nhưng đang quá tải vào ngày hiện tại và có 1 milestone Lab mạng bị trễ hạn. Đề xuất giữ nguyên Hard Habit Tập Gym và giãn deadline bài Lab thêm 1 tuần.',
    UTC_TIMESTAMP()
),
(
    908020, 900102, 'weekly',
    DATE_SUB(CURDATE(), INTERVAL 6 DAY), CURDATE(),
    100.0, 100.0,
    '{"total_tasks": 1, "completed_tasks": 1, "delayed_milestones_count": 0}',
    'Hiệu suất tuần đạt 100%, tiếp tục duy trì nhịp độ hiện tại.',
    UTC_TIMESTAMP()
);

SET FOREIGN_KEY_CHECKS = 1;