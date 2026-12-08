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
HealthStatusCode = Literal["healthy", "low_activity", "chronic", "recovering", "prefer_not_say"]

class OnboardingPillarAuditItem(BaseModel):
    """Kết quả trắc nghiệm Life Audit cho từng trụ cột ngay lúc mới đăng nhập."""
    pillar_id: int
    score: int = Field(default=6, ge=1, le=10)
    priority_group: Literal["focus", "develop", "maintain"] = "develop"
    current_state: str = ""
    gap: str = ""


class OnboardingRequest(BaseModel):
    """Khảo sát cá nhân hóa + Life Audit trắc nghiệm 4 trụ cột ngay lần đầu đăng nhập."""
    occupation: str = Field(min_length=2, max_length=255, description="Nghề nghiệp / Vai trò hiện tại")
    main_goal: str = Field(min_length=3, max_length=2000, description="Định hướng lớn nhất")
    interests: list[str] = Field(default_factory=list, max_length=20, description="Sở thích")
    health_status: HealthStatusCode = Field(description="Tình trạng sức khỏe (mã cố định)")
    health_note: Optional[str] = Field(default=None, max_length=1000)
    free_hours_per_day: Optional[float] = Field(default=None, ge=0.5, le=16.0)
    rest_days: Optional[list[int]] = Field(default=None, description="0=Thứ 2 ... 6=Chủ nhật")
    pillar_audits: Optional[list[OnboardingPillarAuditItem]] = Field(default=None)
class UserProfileUpdate(BaseModel):
    full_name: Optional[str] = None
    timezone: Optional[str] = "Asia/Ho_Chi_Minh"
    free_hours_per_day: Optional[float] = Field(default=3.0, ge=0.5, le=16.0)
    rest_days: Optional[list[int]] = Field(default=[6], description="0=Thứ 2 ... 6=Chủ nhật")

# --- CATALOG (PILLARS) & LIFE AUDIT ---
class CatalogCreateRequest(BaseModel):
    code: str = Field(description="Mã danh mục, vd: coding, reading, gym")
    name: str = Field(description="Tên danh mục hiển thị")
    description: str = "Danh mục mục tiêu cá nhân hóa"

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
    pillar_id: int = Field(description="ID danh mục Catalog (4 danh mục sẵn có hoặc tự tạo)")
    title: str
    description: str = ""
    goal_type: Literal["measurable", "project", "habit"]
    target_value: float = Field(gt=0)
    unit: str = "quyển"
    frequency_per_week: Optional[int] = Field(default=3, ge=1, le=7)
    is_hard_habit: bool = Field(
        default=False,
        description="Nếu True: Đánh dấu là việc bắt buộc phải làm trong ngày, ghim lên đầu Catalog và bảo vệ không bị cắt giảm khi chèn dự án mới"
    )
    daily_throughput_limit: Optional[float] = Field(
        default=None,
        description="Năng lực thực thi tối đa mỗi ngày (VD: đọc tối đa 50 trang/ngày)"
    )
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

# --- AI PLANNER & ADAPTIVE PERSONALIZATION ---
class PlannerDraftRequest(BaseModel):
    pillar_id: int
    raw_goal_statement: str = Field(description="Mục tiêu nhập bằng lời tự nhiên")
    is_hard_habit: bool = False
    daily_throughput_limit: Optional[float] = None
    start_date: date = Field(default_factory=date.today)
    deadline: date
    user_answers: Optional[dict[str, str]] = None

# Lưu ý: KHÔNG dùng dict[str, Any] trong các schema gửi cho Gemini làm response_schema.
# Pydantic sẽ sinh "additionalProperties" trong JSON schema và Gemini Developer API từ chối.
class MonthlyTargetItem(BaseModel):
    month: int = 1
    target: float = 0.0
    unit: str = ""

class WeeklyTargetItem(BaseModel):
    week: int = 1
    target: float = 0.0
    unit: str = ""

class DailySampleTaskItem(BaseModel):
    day_offset: int = 0
    title: str = ""
    method_guide: str = Field(default="", description="Hướng dẫn cách thực hiện / phương pháp cụ thể trong ngày")
    estimated_minutes: int = 45
    is_hard_habit: bool = False


class MonthlyRoadmapItem(BaseModel):
    """Mốc kế hoạch cấp Tháng (tiêu đề giai đoạn lớn + trọng tâm tháng)."""
    month_index: int = 1
    title: str = Field(description="VD: Tháng 1 - Nắm chắc nền tảng lý thuyết & xây dựng hệ thống Flashcard")
    focus_summary: str = Field(default="", description="Phương pháp và kết quả cần đạt trong tháng này")
    target_metric: str = Field(default="", description="Chỉ số kiểm chứng thực tế cuối tháng")


class WeeklyRoadmapItem(BaseModel):
    """Mốc kế hoạch cấp Tuần chia nhỏ từ Tháng."""
    week_index: int = 1
    month_index: int = 1
    title: str = Field(description="VD: Tuần 1 - Hệ thống hóa đề cương 3 môn nhiều tín chỉ & ôn chương 1-2")
    focus_actions: str = Field(default="", description="Các đầu việc trọng tâm cần hoàn thành trong tuần")


class DiscoveryQuestionItem(BaseModel):
    """Câu hỏi thăm dò dạng bảng khảo sát tương tác để thu thập thông tin lập kế hoạch."""
    question_id: str = "q1"
    question: str = Field(description="Câu hỏi thăm dò cụ thể, sát thực tế mục tiêu người dùng vừa nhập")
    placeholder: str = Field(default="", description="Ví dụ gợi ý cách trả lời")
    suggested_options: list[str] = Field(default_factory=list, description="3-4 lựa chọn trắc nghiệm gợi ý nhanh")


class AIPlanDraftSchema(BaseModel):
    goal_type: Literal["measurable", "project", "habit"]
    suggested_title: str
    strategy_overview: str = Field(
        default="",
        description="Tóm tắt chiến lược chuyên gia: học/tập cái gì, bao lâu mỗi ngày, dùng phương pháp khoa học nào",
    )
    target_value: float
    unit: str
    frequency_per_week: Optional[int] = None
    is_hard_habit: bool = False
    daily_throughput_limit: Optional[float] = None
    needs_clarification: bool = False
    clarifying_questions: list[str] = Field(default_factory=list, max_length=5)
    assumptions: list[str] = Field(default_factory=list)
    uncertainties: list[str] = Field(default_factory=list)
    milestones: list[MilestoneInput] = Field(default_factory=list)
    monthly_targets: list[MonthlyTargetItem] = Field(default_factory=list)
    weekly_targets: list[WeeklyTargetItem] = Field(default_factory=list)
    monthly_roadmap: list[MonthlyRoadmapItem] = Field(default_factory=list)
    weekly_roadmap: list[WeeklyRoadmapItem] = Field(default_factory=list)
    daily_sample_tasks: list[DailySampleTaskItem] = Field(default_factory=list)

class PlannerConfirmRequest(BaseModel):
    pillar_id: int
    start_date: date = Field(default_factory=date.today)
    deadline: date
    verification_level: Literal["required", "encouraged", "auto"] = "encouraged"
    confirmed_draft: AIPlanDraftSchema

class AdaptiveItemWorkloadRequest(BaseModel):
    """
    Bài toán 1: Mục tiêu là '1 quyển sách/tuần' nhưng tuần này mua phải quyển 1.000 trang,
    trong khi năng lực mỗi ngày chỉ đọc được 50 trang.
    """
    goal_id: int = Field(description="ID mục tiêu gốc (VD: Đọc 48 quyển sách/năm)")
    item_title: str = Field(description="Tên thực thể cụ thể tuần này (VD: Sách Clean Code 1000 trang)")
    actual_workload: float = Field(gt=0, description="Khối lượng thực tế của cuốn sách/công việc (VD: 1000 trang)")
    workload_unit: str = Field(default="trang")
    daily_capacity: float = Field(gt=0, description="Năng lực thực thi mỗi ngày của người dùng (VD: 50 trang/ngày)")
    standard_unit_equivalent: float = Field(default=300.0, description="Khối lượng chuẩn của 1 đơn vị mục tiêu (VD: 1 quyển trung bình = 300 trang)")
    start_date: date = Field(default_factory=date.today)

class InjectAdhocProjectRequest(BaseModel):
    """
    Bài toán 2: Đang chạy lịch bình thường thì phát sinh 1 dự án lập trình deadline 30 ngày.
    Hệ thống chèn vào lịch, phân rã theo ngày, GIỮ NGUYÊN Hard Habits (vd Gym 5b/tuần) và tự động giảm nhẹ các việc mềm.
    """
    pillar_id: int = Field(description="Catalog gắn dự án (VD: 1 - Tài chính/Sự nghiệp hoặc Catalog Lập trình)")
    project_title: str = Field(description="Tên dự án đột xuất, VD: Dự án lập trình Web trong 30 ngày")
    total_estimated_hours: float = Field(default=45.0, gt=0, description="Tổng số giờ ước tính hoàn thành dự án")
    start_date: date = Field(default_factory=date.today)
    deadline_days: int = Field(default=30, ge=3, le=180, description="Số ngày deadline (VD: 30 ngày)")
    auto_throttle_elastic_tasks: bool = Field(
        default=True,
        description="Tự động giảm nhẹ các nhiệm vụ mềm (không phải Hard Habit) trong suốt thời gian chạy dự án nếu vượt giờ rảnh"
    )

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
class GeminiVisionOutput(BaseModel):
    """Schema trả về cho mô hình thị giác: mọi trường đều có kiểu cố định."""
    extracted_data_json: str = Field(description="Các giá trị trích xuất dưới dạng chuỗi JSON object")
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
    reasons_breakdown: dict[str, int]
    pillar_progress: dict[str, float]


# --- AI PILLAR EXPERT & NOTEBOOKLM SOURCES ---
SourceTypeLiteral = Literal["youtube", "pdf", "docx", "web", "text"]


class KnowledgeLinkRequest(BaseModel):
    pillar_id: int
    source_type: Literal["youtube", "web", "text"] = "youtube"
    url_or_title: str = Field(min_length=2, max_length=500)
    raw_text: Optional[str] = None


class KnowledgeToggleRequest(BaseModel):
    is_active: bool


class GeminiSourceSummarySchema(BaseModel):
    """Schema tóm tắt tài liệu gửi cho Gemini (không chứa dict[str, Any])."""
    title: str = ""
    summary: str = ""
    key_points: list[str] = Field(default_factory=list)


class CitationItem(BaseModel):
    source_title: str = ""
    locator: str = ""
    snippet: str = ""


class ExtractedFactItem(BaseModel):
    key: str = ""
    value: str = ""


class GeminiExpertTurnSchema(BaseModel):
    """Schema phản hồi của Chuyên gia AI theo trụ cột (tương thích 100% Gemini response_schema)."""
    expert_reply_markdown: str
    discovery_stage: Literal["discovering", "ready_to_plan", "plan_generated", "free_chat"] = "discovering"
    readiness_score: int = Field(default=40, ge=0, le=100)
    discovery_form: list[DiscoveryQuestionItem] = Field(
        default_factory=list,
        description="Bảng 3-4 câu hỏi thăm dò kèm gợi ý chọn nhanh khi người dùng mới đặt mục tiêu",
    )
    follow_up_questions: list[str] = Field(default_factory=list)
    quick_replies: list[str] = Field(default_factory=list)
    extracted_facts: list[ExtractedFactItem] = Field(default_factory=list)
    citations: list[CitationItem] = Field(default_factory=list)
    proposed_plan: Optional[AIPlanDraftSchema] = None


class ExpertSessionCreateRequest(BaseModel):
    pillar_id: int
    title: Optional[str] = None


class ExpertChatTurnRequest(BaseModel):
    session_id: Optional[int] = None
    pillar_id: int
    message: str = Field(min_length=1, max_length=4000)
    source_ids: Optional[list[int]] = None
    force_generate_plan: bool = False
    start_date: date = Field(default_factory=date.today)
    deadline: Optional[date] = None
    is_hard_habit: bool = False
    daily_throughput_limit: Optional[float] = None
