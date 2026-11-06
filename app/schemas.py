from datetime import date, datetime
from typing import Optional, Literal, Any
from pydantic import BaseModel, EmailStr, Field

class APIResponse(BaseModel):
    success: bool = True
    data: Optional[Any] = None
    error: Optional[str] = None

# --- AUTH & PROFILE ---
class UserRegister(BaseModel):
    email: EmailStr
    full_name: str
    password: str = Field(min_length=6)

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserProfileUpdate(BaseModel):
    full_name: Optional[str] = None
    timezone: Optional[str] = "Asia/Ho_Chi_Minh"
    free_hours_per_day: Optional[float] = Field(default=3.0, ge=0.5, le=16.0)
    rest_days: Optional[list[int]] = Field(default=[6], description="0=Thứ 2 ... 6=Chủ nhật")

# --- LIFE AUDIT ---
class PillarAuditItemInput(BaseModel):
    pillar_id: int
    score: int = Field(ge=1, le=10)
    current_state: str
    gap: str
    priority_group: Literal["focus", "maintain", "develop"]

class LifeAuditSubmitRequest(BaseModel):
    items: list[PillarAuditItemInput]

# --- GOALS & TASKS ---
class MilestoneInput(BaseModel):
    title: str
    order_index: int = 1
    estimated_hours: float = 2.0
    depends_on_order: Optional[int] = None
    deadline_offset_days: int = 7

class GoalCreateRequest(BaseModel):
    pillar_id: int
    title: str
    description: str = ""
    goal_type: Literal["measurable", "project", "habit"]
    target_value: float = Field(gt=0)
    unit: str = "quyển"
    frequency_per_week: Optional[int] = Field(default=3, ge=1, le=7)
    start_date: date = Field(default_factory=date.today)
    deadline: date
    verification_level: Literal["required", "encouraged", "auto"] = "encouraged"
    milestones: list[MilestoneInput] = []

class GoalReviseRequest(BaseModel):
    reason: str = Field(min_length=5, description="Lý do chỉnh sửa mục tiêu đã khóa")
    new_title: Optional[str] = None
    new_target_value: Optional[float] = Field(default=None, gt=0)
    new_deadline: Optional[date] = None

class TaskProgressUpdateRequest(BaseModel):
    completed_value: float = Field(ge=0)
    status: Literal["pending", "completed", "missed", "delayed"] = "completed"
    incomplete_reason_type: Optional[Literal["unwilling", "no_time", "unable"]] = None
    incomplete_reason_note: Optional[str] = None

# --- AI PLANNER ---
class PlannerDraftRequest(BaseModel):
    pillar_id: int
    raw_goal_statement: str = Field(description="Mục tiêu nhập bằng lời tự nhiên")
    start_date: date = Field(default_factory=date.today)
    deadline: date
    user_answers: Optional[dict[str, str]] = None

class AIPlanDraftSchema(BaseModel):
    goal_type: Literal["measurable", "project", "habit"]
    suggested_title: str
    target_value: float
    unit: str
    frequency_per_week: Optional[int] = None
    needs_clarification: bool = False
    clarifying_questions: list[str] = Field(default_factory=list, max_length=3)
    assumptions: list[str] = Field(default_factory=list)
    uncertainties: list[str] = Field(default_factory=list)
    milestones: list[MilestoneInput] = Field(default_factory=list)
    monthly_targets: list[dict[str, Any]] = Field(default_factory=list)
    weekly_targets: list[dict[str, Any]] = Field(default_factory=list)
    daily_sample_tasks: list[dict[str, Any]] = Field(default_factory=list)

class PlannerConfirmRequest(BaseModel):
    pillar_id: int
    start_date: date = Field(default_factory=date.today)
    deadline: date
    verification_level: Literal["required", "encouraged", "auto"] = "encouraged"
    confirmed_draft: AIPlanDraftSchema

class ReplanRequest(BaseModel):
    goal_id: int
    reason_type: Literal["unwilling", "no_time", "unable"]
    reason_detail: str = ""
    preferred_strategy: Optional[Literal["reduce_scope", "reprioritize", "extend_deadline"]] = None

# --- AI VISION & EVIDENCE ---
class VisionAnalysisOutput(BaseModel):
    extracted_data: dict[str, Any]
    is_relevant: bool
    is_anomaly_or_blurry: bool
    ai_confidence: float = Field(ge=0.0, le=1.0)
    reasoning: str

class EvidenceAppealRequest(BaseModel):
    appeal_note: str = Field(min_length=5)
    override_value: Optional[float] = None

# --- WEEKLY REVIEW AI ---
class WeeklyMetricsInput(BaseModel):
    week_start: date
    week_end: date
    completion_rate: float
    delayed_milestones_count: int
    evidence_coverage_rate: float
    reasons_breakdown: dict[str, int]  # unwilling, no_time, unable
    pillar_progress: dict[str, float]
