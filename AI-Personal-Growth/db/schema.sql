-- ============================================================================
-- AI PERSONAL OPERATING SYSTEM - DATABASE SCHEMA (MySQL 8.0+ / TiDB Cloud)
-- Phiên bản Schema: v5 (Alembic Head: e5a7c1d9f3b6)
-- Đồng bộ 100% với app/models.py và chuỗi Migrations v1 -> v5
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
    full_name VARCHAR(150) NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    timezone VARCHAR(64) NOT NULL DEFAULT 'Asia/Ho_Chi_Minh',
    free_hours_per_day FLOAT NOT NULL DEFAULT 3.0,
    rest_days_json VARCHAR(100) NOT NULL DEFAULT '[6]',
    morning_reminder_time VARCHAR(10) NOT NULL DEFAULT '07:00',
    evening_reminder_time VARCHAR(10) NOT NULL DEFAULT '21:30',
    telegram_chat_id VARCHAR(64) NULL UNIQUE,
    telegram_link_code VARCHAR(32) NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    google_sub VARCHAR(255) NULL UNIQUE,
    occupation VARCHAR(255) NULL,
    main_goal TEXT NULL,
    interests_json TEXT NULL,
    health_status VARCHAR(64) NULL,
    health_note TEXT NULL,
    onboarding_completed TINYINT(1) NULL,
    INDEX ix_users_email (email),
    INDEX ix_users_telegram_chat_id (telegram_chat_id),
    INDEX ix_users_telegram_link_code (telegram_link_code),
    INDEX ix_users_google_sub (google_sub)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2. BẢNG PILLARS
DROP TABLE IF EXISTS pillars;
CREATE TABLE pillars (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NULL,
    code VARCHAR(50) NOT NULL,
    name VARCHAR(150) NOT NULL,
    description TEXT NULL,
    CONSTRAINT fk_pillars_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT uq_pillars_user_code UNIQUE (user_id, code),
    INDEX ix_pillars_user_id (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. BẢNG LIFE_AUDITS
DROP TABLE IF EXISTS life_audits;
CREATE TABLE life_audits (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    pillar_id INT NOT NULL,
    score INT NOT NULL DEFAULT 5,
    current_state TEXT NULL,
    gap TEXT NULL,
    priority_group VARCHAR(32) NOT NULL DEFAULT 'maintain',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_life_audits_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_life_audits_pillar FOREIGN KEY (pillar_id) REFERENCES pillars(id) ON DELETE CASCADE,
    INDEX ix_life_audits_user_id (user_id),
    INDEX ix_life_audits_pillar_id (pillar_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4. BẢNG GOALS
DROP TABLE IF EXISTS goals;
CREATE TABLE goals (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    pillar_id INT NOT NULL,
    parent_id INT NULL,
    title VARCHAR(255) NOT NULL,
    description TEXT NULL,
    level VARCHAR(20) NOT NULL DEFAULT 'year',
    goal_type VARCHAR(32) NOT NULL DEFAULT 'measurable',
    target_value FLOAT NOT NULL DEFAULT 100.0,
    current_value FLOAT NOT NULL DEFAULT 0.0,
    unit VARCHAR(50) NOT NULL DEFAULT 'percent',
    frequency_per_week INT NULL,
    is_hard_habit BOOLEAN NOT NULL DEFAULT FALSE,
    daily_throughput_limit FLOAT NULL,
    start_date DATE NOT NULL,
    deadline DATE NOT NULL,
    verification_level VARCHAR(32) NOT NULL DEFAULT 'encouraged',
    assumptions_json TEXT NULL,
    is_locked BOOLEAN NOT NULL DEFAULT FALSE,
    version INT NOT NULL DEFAULT 1,
    status VARCHAR(32) NOT NULL DEFAULT 'active',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_goals_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_goals_pillar FOREIGN KEY (pillar_id) REFERENCES pillars(id) ON DELETE RESTRICT,
    CONSTRAINT fk_goals_parent FOREIGN KEY (parent_id) REFERENCES goals(id) ON DELETE CASCADE,
    INDEX ix_goals_user_id (user_id),
    INDEX ix_goals_pillar_id (pillar_id),
    INDEX ix_goals_parent_id (parent_id),
    INDEX ix_goals_level (level),
    INDEX ix_goals_is_hard_habit (is_hard_habit),
    INDEX ix_goals_deadline (deadline),
    INDEX ix_goals_status (status),
    INDEX ix_goals_user_parent (user_id, parent_id),
    INDEX ix_goals_user_level (user_id, level),
    INDEX ix_goals_user_pillar (user_id, pillar_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 5. BẢNG MILESTONES
DROP TABLE IF EXISTS milestones;
CREATE TABLE milestones (
    id INT AUTO_INCREMENT PRIMARY KEY,
    goal_id INT NOT NULL,
    title VARCHAR(255) NOT NULL,
    order_index INT NOT NULL DEFAULT 1,
    estimated_hours FLOAT NOT NULL DEFAULT 2.0,
    depends_on_id INT NULL,
    deadline DATE NOT NULL,
    is_completed BOOLEAN NOT NULL DEFAULT FALSE,
    CONSTRAINT fk_milestones_goal FOREIGN KEY (goal_id) REFERENCES goals(id) ON DELETE CASCADE,
    CONSTRAINT fk_milestones_depends FOREIGN KEY (depends_on_id) REFERENCES milestones(id) ON DELETE SET NULL,
    INDEX ix_milestones_goal_id (goal_id),
    INDEX ix_milestones_deadline (deadline),
    INDEX ix_milestones_goal_completed_deadline (goal_id, is_completed, deadline)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 6. BẢNG TASKS
DROP TABLE IF EXISTS tasks;
CREATE TABLE tasks (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    goal_id INT NOT NULL,
    milestone_id INT NULL,
    title VARCHAR(255) NOT NULL,
    due_date DATE NOT NULL,
    estimated_minutes INT NOT NULL DEFAULT 60,
    target_value FLOAT NOT NULL DEFAULT 1.0,
    completed_value FLOAT NOT NULL DEFAULT 0.0,
    unit VARCHAR(50) NOT NULL DEFAULT 'task',
    is_hard_habit BOOLEAN NOT NULL DEFAULT FALSE,
    priority_rank INT NOT NULL DEFAULT 2,
    status VARCHAR(32) NOT NULL DEFAULT 'pending',
    incomplete_reason_type VARCHAR(32) NULL,
    incomplete_reason_note TEXT NULL,
    requires_evidence BOOLEAN NOT NULL DEFAULT FALSE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_tasks_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_tasks_goal FOREIGN KEY (goal_id) REFERENCES goals(id) ON DELETE CASCADE,
    CONSTRAINT fk_tasks_milestone FOREIGN KEY (milestone_id) REFERENCES milestones(id) ON DELETE SET NULL,
    INDEX ix_tasks_user_id (user_id),
    INDEX ix_tasks_goal_id (goal_id),
    INDEX ix_tasks_milestone_id (milestone_id),
    INDEX ix_tasks_due_date (due_date),
    INDEX ix_tasks_is_hard_habit (is_hard_habit),
    INDEX ix_tasks_priority_rank (priority_rank),
    INDEX ix_tasks_status (status),
    INDEX ix_tasks_user_due_priority (user_id, due_date, is_hard_habit, priority_rank),
    INDEX ix_tasks_user_due_status (user_id, due_date, status),
    INDEX ix_tasks_user_due_reason (user_id, due_date, incomplete_reason_type),
    INDEX ix_tasks_goal_due (goal_id, due_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 7. BẢNG PROGRESS
DROP TABLE IF EXISTS progress;
CREATE TABLE progress (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    goal_id INT NOT NULL,
    task_id INT NULL,
    delta_value FLOAT NOT NULL DEFAULT 0.0,
    new_value FLOAT NOT NULL DEFAULT 0.0,
    source VARCHAR(32) NOT NULL DEFAULT 'web',
    note TEXT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_progress_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_progress_goal FOREIGN KEY (goal_id) REFERENCES goals(id) ON DELETE CASCADE,
    CONSTRAINT fk_progress_task FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE SET NULL,
    INDEX ix_progress_user_id (user_id),
    INDEX ix_progress_goal_id (goal_id),
    INDEX ix_progress_task_id (task_id),
    INDEX ix_progress_goal_created (goal_id, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 8. BẢNG PLAN_REVISIONS
DROP TABLE IF EXISTS plan_revisions;
CREATE TABLE plan_revisions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    goal_id INT NOT NULL,
    user_id INT NOT NULL,
    version INT NOT NULL,
    reason TEXT NOT NULL,
    previous_snapshot_json TEXT NOT NULL,
    new_snapshot_json TEXT NOT NULL,
    confirmed_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_plan_revisions_goal FOREIGN KEY (goal_id) REFERENCES goals(id) ON DELETE CASCADE,
    CONSTRAINT fk_plan_revisions_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX ix_plan_revisions_goal_id (goal_id),
    INDEX ix_plan_revisions_user_id (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 9. BẢNG EVIDENCE
DROP TABLE IF EXISTS evidence;
CREATE TABLE evidence (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    task_id INT NOT NULL,
    evidence_type VARCHAR(32) NOT NULL DEFAULT 'image',
    file_path_or_url VARCHAR(500) NOT NULL,
    file_hash VARCHAR(64) NULL,
    ai_extracted_json TEXT NULL,
    ai_confidence FLOAT NOT NULL DEFAULT 0.0,
    status VARCHAR(32) NOT NULL DEFAULT 'pending',
    appeal_flag BOOLEAN NOT NULL DEFAULT FALSE,
    appeal_note TEXT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_evidence_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_evidence_task FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE CASCADE,
    CONSTRAINT uq_evidence_user_hash UNIQUE (user_id, file_hash),
    CONSTRAINT uq_evidence_user_task_hash UNIQUE (user_id, task_id, file_hash),
    INDEX ix_evidence_user_id (user_id),
    INDEX ix_evidence_task_id (task_id),
    INDEX ix_evidence_file_hash (file_hash),
    INDEX ix_evidence_user_status (user_id, status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 10. BẢNG NOTIFICATIONS
DROP TABLE IF EXISTS notifications;
CREATE TABLE notifications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    notification_type VARCHAR(50) NOT NULL DEFAULT 'morning_digest',
    dedup_key VARCHAR(150) NOT NULL UNIQUE,
    message_text TEXT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'pending',
    retry_count INT NOT NULL DEFAULT 0,
    last_error TEXT NULL,
    scheduled_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    sent_at DATETIME NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_notifications_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX ix_notifications_user_id (user_id),
    INDEX ix_notifications_dedup_key (dedup_key),
    INDEX ix_notifications_status (status),
    INDEX ix_notifications_scheduled_at (scheduled_at),
    INDEX ix_notifications_status_scheduled (status, scheduled_at),
    INDEX ix_notifications_user_type_created (user_id, notification_type, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 11. BẢNG REVIEWS
DROP TABLE IF EXISTS reviews;
CREATE TABLE reviews (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    review_type VARCHAR(32) NOT NULL DEFAULT 'weekly',
    period_start DATE NOT NULL,
    period_end DATE NOT NULL,
    completion_rate FLOAT NOT NULL DEFAULT 0.0,
    evidence_rate FLOAT NOT NULL DEFAULT 0.0,
    summary_stats_json TEXT NULL,
    ai_feedback TEXT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_reviews_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX ix_reviews_user_id (user_id),
    INDEX ix_reviews_period_start (period_start),
    INDEX ix_reviews_user_type_period (user_id, review_type, period_start)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 12. BẢNG KNOWLEDGE_SOURCES (Tài liệu ngoài kiểu NotebookLM gắn theo Trụ cột)
DROP TABLE IF EXISTS knowledge_sources;
CREATE TABLE knowledge_sources (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    pillar_id INT NOT NULL,
    source_type VARCHAR(32) NOT NULL DEFAULT 'pdf',
    title VARCHAR(300) NOT NULL,
    source_url_or_name VARCHAR(500) NOT NULL DEFAULT '',
    content_text MEDIUMTEXT NULL,
    summary TEXT NULL,
    key_points_json TEXT NULL,
    chunks_json MEDIUMTEXT NULL,
    word_count INT NOT NULL DEFAULT 0,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_knowledge_sources_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_knowledge_sources_pillar FOREIGN KEY (pillar_id) REFERENCES pillars(id) ON DELETE CASCADE,
    INDEX ix_knowledge_sources_user_pillar (user_id, pillar_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 13. BẢNG EXPERT_CHAT_SESSIONS (Phiên tư vấn Chuyên gia AI theo Trụ cột)
DROP TABLE IF EXISTS expert_chat_sessions;
CREATE TABLE expert_chat_sessions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    pillar_id INT NOT NULL,
    title VARCHAR(255) NOT NULL DEFAULT 'Phiên tư vấn mới',
    extracted_context_json TEXT NULL,
    latest_draft_json MEDIUMTEXT NULL,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_expert_sessions_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_expert_sessions_pillar FOREIGN KEY (pillar_id) REFERENCES pillars(id) ON DELETE CASCADE,
    INDEX ix_expert_chat_sessions_user_id (user_id),
    INDEX ix_expert_chat_sessions_pillar_id (pillar_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 14. BẢNG EXPERT_CHAT_MESSAGES (Lịch sử tin nhắn Boxchat Tư vấn & Trích dẫn nguồn)
DROP TABLE IF EXISTS expert_chat_messages;
CREATE TABLE expert_chat_messages (
    id INT AUTO_INCREMENT PRIMARY KEY,
    session_id INT NOT NULL,
    role VARCHAR(20) NOT NULL,
    content MEDIUMTEXT NULL,
    citations_json TEXT NULL,
    follow_up_questions_json TEXT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_expert_messages_session FOREIGN KEY (session_id) REFERENCES expert_chat_sessions(id) ON DELETE CASCADE,
    INDEX ix_expert_chat_messages_session_id (session_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

SET FOREIGN_KEY_CHECKS = 1;