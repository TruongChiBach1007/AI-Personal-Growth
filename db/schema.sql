-- ============================================================================
-- AI PERSONAL OPERATING SYSTEM - DATABASE SCHEMA (MySQL 8.0+)
-- Phụ trách: Duy (Database Master)
-- ============================================================================

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

CREATE DATABASE IF NOT EXISTS personal_os
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE personal_os;

-- 1. BẢNG USERS
DROP TABLE IF EXISTS users;
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(150) NOT NULL,
    timezone VARCHAR(64) NOT NULL DEFAULT 'Asia/Ho_Chi_Minh',
    -- Lưu giờ rảnh theo thứ trong tuần, VD: {"mon": 3.0, "tue": 3.0, ..., "sun": 5.0}
    free_hours_config JSON NULL,
    -- Danh sách ngày nghỉ cố định hoặc ngày bận đột xuất, VD: ["sun", "2026-05-01"]
    days_off JSON NULL,
    notification_config JSON NULL,
    telegram_chat_id VARCHAR(64) NULL UNIQUE,
    telegram_link_code VARCHAR(32) NULL,
    telegram_code_expires_at DATETIME NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2. BẢNG PILLARS (4 trụ cột mặc định + trụ cột tùy chỉnh của người dùng)
DROP TABLE IF EXISTS pillars;
CREATE TABLE pillars (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NULL, -- NULL nếu là 4 trụ cột hệ thống mặc định
    code VARCHAR(50) NOT NULL,
    name VARCHAR(150) NOT NULL,
    description TEXT NULL,
    color_hex VARCHAR(10) NOT NULL DEFAULT '#3B82F6',
    icon VARCHAR(50) NULL,
    is_default BOOLEAN NOT NULL DEFAULT FALSE,
    display_order INT NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_pillars_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_pillars_user (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. BẢNG LIFE_AUDITS (Đánh giá cuộc sống đầu kỳ)
DROP TABLE IF EXISTS life_audits;
CREATE TABLE life_audits (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    period_label VARCHAR(50) NOT NULL, -- VD: '2026', '2026-Q1'
    ratings JSON NOT NULL,             -- Điểm tự đánh giá từng trụ cột (thang 1-10)
    free_text_notes JSON NULL,         -- Ghi chú tự do: điểm mạnh, khoảng trống từng trụ cột
    priority_tiers JSON NOT NULL,      -- Phân nhóm: {"FINANCE": "focus", "MIND": "focus", "HEALTH": "maintain", "FAMILY": "develop"}
    time_budget_hours_per_week DECIMAL(5,2) NULL,
    ai_summary TEXT NULL,
    assumptions_and_risks JSON NULL,
    is_confirmed BOOLEAN NOT NULL DEFAULT FALSE,
    confirmed_at DATETIME NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_audits_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_audits_user_period (user_id, period_label)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4. BẢNG GOALS (Cây mục tiêu phân cấp: Năm -> Tháng -> Tuần -> Ngày)
DROP TABLE IF EXISTS goals;
CREATE TABLE goals (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    pillar_id INT NOT NULL,
    parent_id INT NULL, -- Tự tham chiếu lên mục tiêu cha
    life_audit_id INT NULL,
    title VARCHAR(255) NOT NULL,
    description TEXT NULL,
    level ENUM('year', 'month', 'week', 'day') NOT NULL,
    goal_type ENUM('measurable', 'project', 'habit') NOT NULL,
    priority_tier ENUM('focus', 'maintain', 'develop') NOT NULL DEFAULT 'focus',
    target_value DECIMAL(12,2) NULL,
    current_value DECIMAL(12,2) NOT NULL DEFAULT 0.00,
    unit VARCHAR(50) NULL,              -- VD: 'quyển', 'trang', 'km', 'giờ', 'module'
    frequency_per_week INT NULL,        -- Dùng cho loại 'habit'
    progress_pct DECIMAL(5,2) NOT NULL DEFAULT 0.00,
    verification_level ENUM('required', 'encouraged', 'auto') NOT NULL DEFAULT 'encouraged',
    assumptions JSON NULL,              -- Giả định của AI khi lập kế hoạch
    start_date DATE NULL,
    due_date DATE NULL,
    status ENUM('draft', 'active', 'completed', 'paused', 'cancelled') NOT NULL DEFAULT 'draft',
    is_locked BOOLEAN NOT NULL DEFAULT FALSE,
    locked_at DATETIME NULL,
    version INT NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_goals_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_goals_pillar FOREIGN KEY (pillar_id) REFERENCES pillars(id) ON DELETE RESTRICT,
    CONSTRAINT fk_goals_parent FOREIGN KEY (parent_id) REFERENCES goals(id) ON DELETE CASCADE,
    CONSTRAINT fk_goals_audit FOREIGN KEY (life_audit_id) REFERENCES life_audits(id) ON DELETE SET NULL,
    INDEX idx_goals_user_level (user_id, level),
    INDEX idx_goals_parent (parent_id),
    INDEX idx_goals_pillar (pillar_id),
    INDEX idx_goals_status_due (user_id, status, due_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 5. BẢNG MILESTONES (Các cột mốc của mục tiêu dạng Project)
DROP TABLE IF EXISTS milestones;
CREATE TABLE milestones (
    id INT AUTO_INCREMENT PRIMARY KEY,
    goal_id INT NOT NULL,
    depends_on_id INT NULL, -- Milestone phụ thuộc phải xong trước
    title VARCHAR(255) NOT NULL,
    description TEXT NULL,
    sequence_order INT NOT NULL DEFAULT 1,
    estimated_hours DECIMAL(6,2) NULL,
    start_date DATE NULL,
    due_date DATE NULL,
    status ENUM('pending', 'in_progress', 'completed', 'delayed') NOT NULL DEFAULT 'pending',
    completed_at DATETIME NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_milestones_goal FOREIGN KEY (goal_id) REFERENCES goals(id) ON DELETE CASCADE,
    CONSTRAINT fk_milestones_depends FOREIGN KEY (depends_on_id) REFERENCES milestones(id) ON DELETE SET NULL,
    INDEX idx_milestones_goal (goal_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 6. BẢNG TASKS (Nhiệm vụ cụ thể hàng ngày)
DROP TABLE IF EXISTS tasks;
CREATE TABLE tasks (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    goal_id INT NOT NULL,
    milestone_id INT NULL,
    title VARCHAR(255) NOT NULL,
    description TEXT NULL,
    priority ENUM('high', 'medium', 'low') NOT NULL DEFAULT 'medium',
    scheduled_date DATE NOT NULL,
    due_date DATE NULL,
    estimated_minutes INT NOT NULL DEFAULT 30,
    actual_minutes INT NULL,
    target_value DECIMAL(10,2) NULL,
    actual_value DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    unit VARCHAR(50) NULL,
    requires_evidence BOOLEAN NOT NULL DEFAULT FALSE,
    status ENUM('todo', 'in_progress', 'pending_verification', 'done', 'skipped', 'overdue') NOT NULL DEFAULT 'todo',
    -- Phân biệt 3 lý do chưa hoàn thành theo báo cáo: không muốn / không kịp / không thể
    incomplete_reason ENUM('unwilling', 'no_time', 'unable') NULL,
    incomplete_note TEXT NULL,
    completed_at DATETIME NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_tasks_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_tasks_goal FOREIGN KEY (goal_id) REFERENCES goals(id) ON DELETE CASCADE,
    CONSTRAINT fk_tasks_milestone FOREIGN KEY (milestone_id) REFERENCES milestones(id) ON DELETE SET NULL,
    INDEX idx_tasks_user_date_status (user_id, scheduled_date, status),
    INDEX idx_tasks_goal (goal_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 7. BẢNG PROGRESS (Lịch sử các lần cập nhật tiến độ)
DROP TABLE IF EXISTS progress;
CREATE TABLE progress (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    goal_id INT NOT NULL,
    task_id INT NULL,
    delta_value DECIMAL(12,2) NOT NULL DEFAULT 0.00,
    new_Actual_value DECIMAL(12,2) NOT NULL DEFAULT 0.00,
    progress_pct_snapshot DECIMAL(5,2) NOT NULL DEFAULT 0.00,
    note TEXT NULL,
    source ENUM('web', 'telegram', 'ai_vision', 'system') NOT NULL DEFAULT 'web',
    recorded_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_progress_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_progress_goal FOREIGN KEY (goal_id) REFERENCES goals(id) ON DELETE CASCADE,
    CONSTRAINT fk_progress_task FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE SET NULL,
    INDEX idx_progress_goal_time (goal_id, recorded_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 8. BẢNG EVIDENCE (Bằng chứng hoàn thành & kết quả AI Vision)
DROP TABLE IF EXISTS evidence;
CREATE TABLE evidence (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    task_id INT NOT NULL,
    evidence_type ENUM('image', 'document', 'link', 'note') NOT NULL,
    file_path VARCHAR(500) NULL,
    external_url VARCHAR(500) NULL,
    text_content TEXT NULL,
    file_hash VARCHAR(64) NULL, -- SHA-256 chống upload trùng ảnh
    ai_extracted JSON NULL,     -- Dữ liệu AI đọc được (số trang, tên sách, km...)
    ai_confidence DECIMAL(4,3) NULL, -- Độ tin cậy 0.000 -> 1.000
    status ENUM('received', 'needs_more_info', 'pending_confirm', 'rejected') NOT NULL DEFAULT 'pending_confirm',
    is_appealed BOOLEAN NOT NULL DEFAULT FALSE,
    appeal_reason TEXT NULL,
    submitted_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    verified_at DATETIME NULL,
    CONSTRAINT fk_evidence_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_evidence_task FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE CASCADE,
    -- Ràng buộc chống nộp trùng cùng 1 file cho cùng 1 task
    CONSTRAINT uq_evidence_user_task_hash UNIQUE (user_id, task_id, file_hash),
    INDEX idx_evidence_task (task_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 9. BẢNG PLAN_REVISIONS (Lưu lịch sử phiên bản khi khóa và sửa mục tiêu)
DROP TABLE IF EXISTS plan_revisions;
CREATE TABLE plan_revisions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    goal_id INT NOT NULL,
    user_id INT NOT NULL,
    version_number INT NOT NULL,
    change_reason TEXT NOT NULL, -- Bắt buộc ghi lý do khi sửa mục tiêu đã khóa
    snapshot_data JSON NOT NULL, -- Bản chụp toàn bộ cấu trúc mục tiêu tại phiên bản đó
    confirmed_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_revisions_goal FOREIGN KEY (goal_id) REFERENCES goals(id) ON DELETE CASCADE,
    CONSTRAINT fk_revisions_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE KEY uq_goal_version (goal_id, version_number)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 10. BẢNG NOTIFICATIONS (Quản lý lịch nhắc Telegram & chống gửi trùng)
DROP TABLE IF EXISTS notifications;
CREATE TABLE notifications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    notification_type ENUM('morning_digest', 'evening_summary', 'deadline_alert', 'weekly_review', 'custom') NOT NULL,
    channel ENUM('telegram', 'web') NOT NULL DEFAULT 'telegram',
    payload JSON NOT NULL,
    -- Khóa duy nhất chống gửi trùng (VD: "user_1_morning_digest_2026-05-10")
    idempotency_key VARCHAR(150) NOT NULL UNIQUE,
    status ENUM('pending', 'sent', 'failed') NOT NULL DEFAULT 'pending',
    retry_count INT NOT NULL DEFAULT 0,
    last_error TEXT NULL,
    scheduled_at DATETIME NOT NULL,
    sent_at DATETIME NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_notifications_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_notifications_status_schedule (status, scheduled_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 11. BẢNG REVIEWS (Báo cáo đánh giá Ngày / Tuần / Tháng / Năm)
DROP TABLE IF EXISTS reviews;
CREATE TABLE reviews (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    review_type ENUM('daily', 'weekly', 'monthly', 'yearly') NOT NULL,
    period_start DATE NOT NULL,
    period_end DATE NOT NULL,
    completion_rate DECIMAL(5,2) NOT NULL DEFAULT 0.00,
    evidence_rate DECIMAL(5,2) NOT NULL DEFAULT 0.00,
    stats_payload JSON NOT NULL, -- Chi tiết milestone trễ, độ phủ 4 trụ cột, nhóm nguyên nhân trễ
    ai_feedback TEXT NULL,
    ai_adjustments_suggested JSON NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_reviews_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE KEY uq_user_review_period (user_id, review_type, period_start)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

SET FOREIGN_KEY_CHECKS = 1;