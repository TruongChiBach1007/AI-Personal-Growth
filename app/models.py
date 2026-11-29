from datetime import datetime, date, timezone
from typing import Optional
from sqlalchemy import Column, Index, Text, UniqueConstraint
from sqlalchemy.dialects.mysql import MEDIUMTEXT
from sqlmodel import SQLModel, Field


LONG_TEXT_TYPE = Text().with_variant(MEDIUMTEXT(), "mysql")


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class User(SQLModel, table=True):
    __tablename__ = "users"
    id: Optional[int] = Field(default=None, primary_key=True)
    email: str = Field(max_length=255, index=True, unique=True)
    full_name: str = Field(max_length=150)
    hashed_password: str = Field(max_length=255)
    timezone: str = Field(default="Asia/Ho_Chi_Minh", max_length=64)
    free_hours_per_day: float = Field(default=3.0)
    rest_days_json: str = Field(default="[6]", max_length=100)  # 0=Mon ... 6=Sun
    morning_reminder_time: str = Field(default="07:00", max_length=10)
    evening_reminder_time: str = Field(default="21:30", max_length=10)
    telegram_chat_id: Optional[str] = Field(default=None, max_length=64, index=True, unique=True)
    telegram_link_code: Optional[str] = Field(default=None, max_length=32, index=True)
    created_at: datetime = Field(default_factory=utc_now)
    google_sub: Optional[str] = Field(default=None, max_length=255, index=True, unique=True)
    # --- Khảo sát cá nhân hóa (onboarding). Tất cả để Optional để ALTER TABLE an toàn trên DB cũ ---
    occupation: Optional[str] = Field(default=None, max_length=255)
    main_goal: Optional[str] = Field(default=None, sa_column=Column(Text))
    interests_json: Optional[str] = Field(default=None, sa_column=Column(Text))  # JSON list
    health_status: Optional[str] = Field(default=None, max_length=64)
    health_note: Optional[str] = Field(default=None, sa_column=Column(Text))
    # False = tài khoản mới chưa làm khảo sát; True = đã làm; None = tài khoản cũ (không bắt buộc khảo sát)
    onboarding_completed: Optional[bool] = Field(default=None)


class Pillar(SQLModel, table=True):
    __tablename__ = "pillars"
    __table_args__ = (UniqueConstraint("user_id", "code", name="uq_pillars_user_code"),)
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[int] = Field(default=None, foreign_key="users.id", index=True, ondelete="CASCADE")  # None = Catalog mặc định hệ thống, có user_id = Catalog tự tạo
    code: str = Field(max_length=50)
    name: str = Field(max_length=150)
    description: str = Field(default="Danh mục phân loại mục tiêu (Catalog)", sa_column=Column(Text))


class LifeAudit(SQLModel, table=True):
    __tablename__ = "life_audits"
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(index=True, foreign_key="users.id", ondelete="CASCADE")
    pillar_id: int = Field(index=True, foreign_key="pillars.id", ondelete="CASCADE")
    score: int = Field(default=5)  # 1 - 10
    current_state: str = Field(default="", sa_column=Column(Text))
    gap: str = Field(default="", sa_column=Column(Text))
    priority_group: str = Field(default="maintain", max_length=32)  # focus | maintain | develop
    created_at: datetime = Field(default_factory=utc_now)


class Goal(SQLModel, table=True):
    __tablename__ = "goals"
    __table_args__ = (
        Index("ix_goals_user_parent", "user_id", "parent_id"),
        Index("ix_goals_user_level", "user_id", "level"),
        Index("ix_goals_user_pillar", "user_id", "pillar_id"),
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(index=True, foreign_key="users.id", ondelete="CASCADE")
    pillar_id: int = Field(index=True, foreign_key="pillars.id", ondelete="RESTRICT")
    parent_id: Optional[int] = Field(default=None, index=True, foreign_key="goals.id", ondelete="CASCADE")
    title: str = Field(max_length=255)
    description: str = Field(default="", sa_column=Column(Text))
    level: str = Field(default="year", max_length=20, index=True)  # year | month | week | day | sprint
    goal_type: str = Field(default="measurable", max_length=32)    # measurable | project | habit
    target_value: float = Field(default=100.0)
    current_value: float = Field(default=0.0)
    unit: str = Field(default="percent", max_length=50)
    frequency_per_week: Optional[int] = Field(default=None)
    is_hard_habit: bool = Field(default=False, index=True)  # True = Cố định bắt buộc làm, ghim lên đầu Catalog, không bị cắt khi quá tải
    daily_throughput_limit: Optional[float] = Field(default=None)  # VD: Tối đa 50 trang/ngày
    start_date: date = Field(default_factory=date.today)
    deadline: date = Field(default_factory=date.today, index=True)
    verification_level: str = Field(default="encouraged", max_length=32)  # required | encouraged | auto
    assumptions_json: str = Field(default="[]", sa_column=Column(Text))    # Lưu giả định của AI Planner
    is_locked: bool = Field(default=False)
    version: int = Field(default=1)
    status: str = Field(default="active", max_length=32, index=True)  # active | completed | delayed | paused | throttled
    created_at: datetime = Field(default_factory=utc_now)


class Milestone(SQLModel, table=True):
    __tablename__ = "milestones"
    __table_args__ = (
        Index("ix_milestones_goal_completed_deadline", "goal_id", "is_completed", "deadline"),
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    goal_id: int = Field(index=True, foreign_key="goals.id", ondelete="CASCADE")
    title: str = Field(max_length=255)
    order_index: int = Field(default=1)
    estimated_hours: float = Field(default=2.0)
    depends_on_id: Optional[int] = Field(default=None, foreign_key="milestones.id", ondelete="SET NULL")
    deadline: date = Field(default_factory=date.today, index=True)
    is_completed: bool = Field(default=False)


class Task(SQLModel, table=True):
    __tablename__ = "tasks"
    __table_args__ = (
        Index("ix_tasks_user_due_priority", "user_id", "due_date", "is_hard_habit", "priority_rank"),
        Index("ix_tasks_user_due_status", "user_id", "due_date", "status"),
        Index("ix_tasks_user_due_reason", "user_id", "due_date", "incomplete_reason_type"),
        Index("ix_tasks_goal_due", "goal_id", "due_date"),
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(index=True, foreign_key="users.id", ondelete="CASCADE")
    goal_id: int = Field(index=True, foreign_key="goals.id", ondelete="CASCADE")  # Liên kết tới goal tuần/ngày/sprint
    milestone_id: Optional[int] = Field(default=None, index=True, foreign_key="milestones.id", ondelete="SET NULL")
    title: str = Field(max_length=255)
    due_date: date = Field(index=True, default_factory=date.today)
    estimated_minutes: int = Field(default=60)
    target_value: float = Field(default=1.0)
    completed_value: float = Field(default=0.0)
    unit: str = Field(default="task", max_length=50)
    is_hard_habit: bool = Field(default=False, index=True)  # Ghim đầu bảng trong ngày và trong Catalog
    priority_rank: int = Field(default=2, index=True)       # 1 = Hard Habit (Bắt buộc/Pinned), 2 = Sprint/Project, 3 = Elastic/Mềm
    status: str = Field(default="pending", max_length=32, index=True)      # pending | completed | missed | delayed | throttled
    incomplete_reason_type: Optional[str] = Field(default=None, max_length=32)  # unwilling | no_time | unable
    incomplete_reason_note: Optional[str] = Field(default=None, sa_column=Column(Text))
    requires_evidence: bool = Field(default=False)
    created_at: datetime = Field(default_factory=utc_now)


class Progress(SQLModel, table=True):
    __tablename__ = "progress"
    __table_args__ = (
        Index("ix_progress_goal_created", "goal_id", "created_at"),
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(index=True, foreign_key="users.id", ondelete="CASCADE")
    goal_id: int = Field(index=True, foreign_key="goals.id", ondelete="CASCADE")
    task_id: Optional[int] = Field(default=None, index=True, foreign_key="tasks.id", ondelete="SET NULL")
    delta_value: float = Field(default=0.0)
    new_value: float = Field(default=0.0)
    source: str = Field(default="web", max_length=32)  # web | telegram | ai_vision
    note: Optional[str] = Field(default=None, sa_column=Column(Text))
    created_at: datetime = Field(default_factory=utc_now)


class PlanRevision(SQLModel, table=True):
    __tablename__ = "plan_revisions"
    id: Optional[int] = Field(default=None, primary_key=True)
    goal_id: int = Field(index=True, foreign_key="goals.id", ondelete="CASCADE")
    user_id: int = Field(index=True, foreign_key="users.id", ondelete="CASCADE")
    version: int
    reason: str = Field(sa_column=Column(Text, nullable=False))
    previous_snapshot_json: str = Field(sa_column=Column(Text, nullable=False))
    new_snapshot_json: str = Field(sa_column=Column(Text, nullable=False))
    confirmed_at: datetime = Field(default_factory=utc_now)


class Evidence(SQLModel, table=True):
    __tablename__ = "evidence"
    __table_args__ = (
        UniqueConstraint("user_id", "file_hash", name="uq_evidence_user_hash"),
        UniqueConstraint("user_id", "task_id", "file_hash", name="uq_evidence_user_task_hash"),
        Index("ix_evidence_user_status", "user_id", "status"),
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(index=True, foreign_key="users.id", ondelete="CASCADE")
    task_id: int = Field(index=True, foreign_key="tasks.id", ondelete="CASCADE")
    evidence_type: str = Field(default="image", max_length=32)  # image | document | link | note
    file_path_or_url: str = Field(max_length=500)
    file_hash: Optional[str] = Field(default=None, max_length=64, index=True)
    ai_extracted_json: str = Field(default="{}", sa_column=Column(Text))
    ai_confidence: float = Field(default=0.0)
    status: str = Field(default="pending", max_length=32)  # accepted | needs_confirmation | needs_supplement
    appeal_flag: bool = Field(default=False)
    appeal_note: Optional[str] = Field(default=None, sa_column=Column(Text))
    created_at: datetime = Field(default_factory=utc_now)


class Notification(SQLModel, table=True):
    __tablename__ = "notifications"
    __table_args__ = (
        Index("ix_notifications_status_scheduled", "status", "scheduled_at"),
        Index("ix_notifications_user_type_created", "user_id", "notification_type", "created_at"),
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(index=True, foreign_key="users.id", ondelete="CASCADE")
    notification_type: str = Field(default="morning_digest", max_length=50)  # morning_digest | evening_summary | weekly_review
    dedup_key: str = Field(max_length=150, unique=True, index=True)  # Khóa duy nhất chống gửi trùng
    message_text: str = Field(default="", sa_column=Column(Text))
    status: str = Field(default="pending", max_length=32, index=True)  # pending | sent | failed
    retry_count: int = Field(default=0)
    last_error: Optional[str] = Field(default=None, sa_column=Column(Text))
    scheduled_at: datetime = Field(default_factory=utc_now, index=True)
    sent_at: Optional[datetime] = Field(default=None)
    created_at: datetime = Field(default_factory=utc_now)


class Review(SQLModel, table=True):
    __tablename__ = "reviews"
    __table_args__ = (
        Index("ix_reviews_user_type_period", "user_id", "review_type", "period_start"),
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(index=True, foreign_key="users.id", ondelete="CASCADE")
    review_type: str = Field(default="weekly", max_length=32)  # daily | weekly | monthly | yearly
    period_start: date = Field(index=True)
    period_end: date
    completion_rate: float = Field(default=0.0)
    evidence_rate: float = Field(default=0.0)
    summary_stats_json: str = Field(default="{}", sa_column=Column(Text))
    ai_feedback: Optional[str] = Field(default=None, sa_column=Column(Text))
    created_at: datetime = Field(default_factory=utc_now)


class KnowledgeSource(SQLModel, table=True):
    """Nguồn tài liệu bên ngoài kiểu NotebookLM (YouTube, PDF, DOCX, Web, Ghi chú) gắn theo Trụ cột."""
    __tablename__ = "knowledge_sources"
    __table_args__ = (
        Index("ix_knowledge_sources_user_pillar", "user_id", "pillar_id"),
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(index=True, foreign_key="users.id", ondelete="CASCADE")
    pillar_id: int = Field(index=True, foreign_key="pillars.id", ondelete="CASCADE")
    source_type: str = Field(default="pdf", max_length=32)  # youtube | pdf | docx | web | text
    title: str = Field(max_length=300)
    source_url_or_name: str = Field(default="", max_length=500)
    content_text: str = Field(default="", sa_column=Column(LONG_TEXT_TYPE))
    summary: str = Field(default="", sa_column=Column(Text))
    key_points_json: str = Field(default="[]", sa_column=Column(Text))
    chunks_json: str = Field(default="[]", sa_column=Column(LONG_TEXT_TYPE))
    word_count: int = Field(default=0)
    is_active: bool = Field(default=True, index=True)
    created_at: datetime = Field(default_factory=utc_now)


class ExpertChatSession(SQLModel, table=True):
    """Phiên trò chuyện khai thác thông tin & tư vấn cá nhân hóa cùng Chuyên gia AI của từng trụ cột."""
    __tablename__ = "expert_chat_sessions"
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(index=True, foreign_key="users.id", ondelete="CASCADE")
    pillar_id: int = Field(index=True, foreign_key="pillars.id", ondelete="CASCADE")
    title: str = Field(default="Phiên tư vấn mới", max_length=255)
    extracted_context_json: str = Field(default="{}", sa_column=Column(Text))
    latest_draft_json: Optional[str] = Field(default=None, sa_column=Column(LONG_TEXT_TYPE))
    updated_at: datetime = Field(default_factory=utc_now, index=True)
    created_at: datetime = Field(default_factory=utc_now)


class ExpertChatMessage(SQLModel, table=True):
    """Tin nhắn trong Boxchat Tư vấn giữa người dùng và Chuyên gia AI."""
    __tablename__ = "expert_chat_messages"
    id: Optional[int] = Field(default=None, primary_key=True)
    session_id: int = Field(index=True, foreign_key="expert_chat_sessions.id", ondelete="CASCADE")
    role: str = Field(max_length=20)  # user | assistant
    content: str = Field(default="", sa_column=Column(LONG_TEXT_TYPE))
    citations_json: str = Field(default="[]", sa_column=Column(Text))
    follow_up_questions_json: str = Field(default="[]", sa_column=Column(Text))
    created_at: datetime = Field(default_factory=utc_now, index=True)


# Ép mọi bảng dùng InnoDB + utf8mb4 (tiếng Việt, emoji) bất kể charset mặc định của server MySQL
for _table in SQLModel.metadata.tables.values():
    _table.kwargs.update(
        {
            "mysql_engine": "InnoDB",
            "mysql_charset": "utf8mb4",
            "mysql_collate": "utf8mb4_unicode_ci",
        }
    )