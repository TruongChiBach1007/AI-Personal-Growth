from datetime import datetime, date, timezone
from typing import Optional
from sqlmodel import SQLModel, Field

def utc_now() -> datetime:
    return datetime.now(timezone.utc)

class User(SQLModel, table=True):
    __tablename__ = "users"
    id: Optional[int] = Field(default=None, primary_key=True)
    email: str = Field(index=True, unique=True)
    full_name: str
    hashed_password: str
    timezone: str = Field(default="Asia/Ho_Chi_Minh")
    free_hours_per_day: float = Field(default=3.0)
    rest_days_json: str = Field(default="[6]")  # 0=Mon ... 6=Sun
    telegram_chat_id: Optional[str] = Field(default=None, index=True)
    telegram_link_code: Optional[str] = Field(default=None, index=True)
    created_at: datetime = Field(default_factory=utc_now)

class Pillar(SQLModel, table=True):
    __tablename__ = "pillars"
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[int] = Field(default=None, index=True)  # None = Catalog mặc định hệ thống, có user_id = Catalog tự tạo
    code: str
    name: str
    description: str = Field(default="Danh mục phân loại mục tiêu (Catalog)")

class LifeAudit(SQLModel, table=True):
    __tablename__ = "life_audits"
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(index=True, foreign_key="users.id")
    pillar_id: int = Field(foreign_key="pillars.id")
    score: int = Field(default=5)  # 1 - 10
    current_state: str = Field(default="")
    gap: str = Field(default="")
    priority_group: str = Field(default="maintain")  # focus | maintain | develop
    created_at: datetime = Field(default_factory=utc_now)

class Goal(SQLModel, table=True):
    __tablename__ = "goals"
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(index=True, foreign_key="users.id")
    pillar_id: int = Field(index=True, foreign_key="pillars.id")
    parent_id: Optional[int] = Field(default=None, index=True, foreign_key="goals.id")
    title: str
    description: str = Field(default="")
    level: str = Field(default="year", index=True)  # year | month | week | day | sprint
    goal_type: str = Field(default="measurable")    # measurable | project | habit
    target_value: float = Field(default=100.0)
    current_value: float = Field(default=0.0)
    unit: str = Field(default="percent")
    frequency_per_week: Optional[int] = Field(default=None)
    is_hard_habit: bool = Field(default=False, index=True)  # True = Cố định bắt buộc làm, ghim lên đầu Catalog, không bị cắt khi quá tải
    daily_throughput_limit: Optional[float] = Field(default=None)  # VD: Tối đa 50 trang/ngày
    start_date: date = Field(default_factory=date.today)
    deadline: date = Field(default_factory=date.today)
    verification_level: str = Field(default="encouraged")  # required | encouraged | auto
    is_locked: bool = Field(default=False)
    version: int = Field(default=1)
    status: str = Field(default="active")  # active | completed | delayed | paused | throttled
    created_at: datetime = Field(default_factory=utc_now)

class Milestone(SQLModel, table=True):
    __tablename__ = "milestones"
    id: Optional[int] = Field(default=None, primary_key=True)
    goal_id: int = Field(index=True, foreign_key="goals.id")
    title: str
    order_index: int = Field(default=1)
    estimated_hours: float = Field(default=2.0)
    depends_on_id: Optional[int] = Field(default=None)
    deadline: date = Field(default_factory=date.today)
    is_completed: bool = Field(default=False)

class Task(SQLModel, table=True):
    __tablename__ = "tasks"
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(index=True, foreign_key="users.id")
    goal_id: int = Field(index=True, foreign_key="goals.id")  # Liên kết tới goal tuần/ngày/sprint
    title: str
    due_date: date = Field(index=True, default_factory=date.today)
    estimated_minutes: int = Field(default=60)
    target_value: float = Field(default=1.0)
    completed_value: float = Field(default=0.0)
    unit: str = Field(default="task")
    is_hard_habit: bool = Field(default=False, index=True)  # Ghim đầu bảng trong ngày và trong Catalog
    priority_rank: int = Field(default=2, index=True)       # 1 = Hard Habit (Bắt buộc/Pinned), 2 = Sprint/Project, 3 = Elastic/Mềm
    status: str = Field(default="pending", index=True)      # pending | completed | missed | delayed | throttled
    incomplete_reason_type: Optional[str] = Field(default=None)  # unwilling | no_time | unable
    incomplete_reason_note: Optional[str] = Field(default=None)
    requires_evidence: bool = Field(default=False)
    created_at: datetime = Field(default_factory=utc_now)

class PlanRevision(SQLModel, table=True):
    __tablename__ = "plan_revisions"
    id: Optional[int] = Field(default=None, primary_key=True)
    goal_id: int = Field(index=True, foreign_key="goals.id")
    user_id: int = Field(index=True, foreign_key="users.id")
    version: int
    reason: str
    previous_snapshot_json: str
    new_snapshot_json: str
    confirmed_at: datetime = Field(default_factory=utc_now)

class Evidence(SQLModel, table=True):
    __tablename__ = "evidence"
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(index=True, foreign_key="users.id")
    task_id: int = Field(index=True, foreign_key="tasks.id")
    evidence_type: str = Field(default="image")  # image | document | link | note
    file_path_or_url: str
    file_hash: Optional[str] = Field(default=None, index=True)
    ai_extracted_json: str = Field(default="{}")
    ai_confidence: float = Field(default=0.0)
    status: str = Field(default="pending")  # accepted | needs_confirmation | needs_supplement
    appeal_flag: bool = Field(default=False)
    appeal_note: Optional[str] = Field(default=None)
    created_at: datetime = Field(default_factory=utc_now)
