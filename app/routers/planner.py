from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session
from app.core.db import get_session
from app.core.security import get_current_user
from app.models import User, Goal
from app.schemas import (
    APIResponse,
    PlannerDraftRequest,
    PlannerConfirmRequest,
    GoalCreateRequest,
    ReplanRequest,
    WeeklyMetricsInput,
    AdaptiveItemWorkloadRequest,
    InjectAdhocProjectRequest,
)
from app.services.planner import (
    generate_ai_plan_draft,
    decompose_goal_python,
    generate_weekly_review_commentary,
    adapt_goal_for_heavy_item,
    inject_adhoc_project_with_rebalancing,
)
from app.services.capacity import check_user_capacity

router = APIRouter(prefix="/planner", tags=["5. AI Adaptive Planner, Book Pacing & 30-Day Project Injection"])

@router.post("/draft", response_model=APIResponse)
def create_planner_draft(
    payload: PlannerDraftRequest,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    draft, engine_used = generate_ai_plan_draft(payload, current_user)
    est_daily_minutes = draft.daily_sample_tasks[0].get("estimated_minutes", 45) if draft.daily_sample_tasks else 45
    capacity_check = check_user_capacity(
        session=session,
        user=current_user,
        start_date=payload.start_date,
        end_date=min(payload.deadline, payload.start_date + timedelta(days=14)),
        additional_daily_minutes=est_daily_minutes
    )
    return APIResponse(data={
        "engine_used": engine_used,
        "draft": draft.model_dump(),
        "capacity_warning": capacity_check
    })

@router.post("/confirm", response_model=APIResponse)
def confirm_and_save_plan(
    payload: PlannerConfirmRequest,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    d = payload.confirmed_draft
    create_req = GoalCreateRequest(
        pillar_id=payload.pillar_id,
        title=d.suggested_title,
        description="Mục tiêu được khởi tạo qua AI Planner | Giả định: " + "; ".join(d.assumptions),
        goal_type=d.goal_type,
        target_value=d.target_value,
        unit=d.unit,
        frequency_per_week=d.frequency_per_week,
        is_hard_habit=d.is_hard_habit,
        daily_throughput_limit=d.daily_throughput_limit,
        start_date=payload.start_date,
        deadline=payload.deadline,
        verification_level=payload.verification_level,
        milestones=d.milestones
    )
    saved = decompose_goal_python(session, current_user, create_req)
    return APIResponse(data={
        "message": "Đã lưu kế hoạch chính thức vào hệ thống.",
        "plan_summary": saved
    })

@router.post("/adapt-item-workload", response_model=APIResponse)
def adapt_heavy_item_workload_endpoint(
    payload: AdaptiveItemWorkloadRequest,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """
    [TÍNH NĂNG MỚI 1] Xử lý bài toán 'Mục tiêu 1 quyển/tuần nhưng gặp quyển 1.000 trang, mỗi ngày chỉ đọc được 50 trang':
    - Tự động tính số ngày thực tế cần đọc (VD: 1000 / 50 = 20 ngày làm việc).
    - Tự động giãn lịch cuốn sách ra nhiều tuần (không ép đọc quá 50 trang/ngày).
    - Quy đổi cuốn 1.000 trang tương đương 3.33 quyển chuẩn (300 trang/quyển) để không bị tính là trễ hạn mục tiêu tháng.
    """
    result = adapt_goal_for_heavy_item(session, current_user, payload)
    return APIResponse(data=result)

@router.post("/inject-project", response_model=APIResponse)
def inject_adhoc_project_endpoint(
    payload: InjectAdhocProjectRequest,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """
    [TÍNH NĂNG MỚI 2] Xử lý bài toán 'Chèn dự án lập trình đột xuất deadline 30 ngày vào lịch đang chạy':
    - Cho phép thêm dự án ngắn hạn vào bất kỳ lúc nào, AI tự phân rã thành 4 pha kỹ thuật và chia việc từng ngày trong 30 ngày.
    - Bảo vệ 100% các Hard Habit (như tập Gym 5 buổi/tuần vẫn ghim lên đầu).
    - Tự động giảm nhẹ khối lượng các mục tiêu mềm (Elastic Goals) trong 30 ngày đó để không bị cháy lịch.
    """
    result = inject_adhoc_project_with_rebalancing(session, current_user, payload)
    return APIResponse(data=result)

@router.post("/replan", response_model=APIResponse)
def suggest_recovery_replan(
    payload: ReplanRequest,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    goal = session.get(Goal, payload.goal_id)
    if not goal or goal.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy mục tiêu")

    options = [
        {
            "strategy": "reduce_scope",
            "title": "Phương án 1: Giảm nhẹ phạm vi (Khuyên dùng nếu 'không kịp làm')",
            "description": f"Giảm 15% mục tiêu từ {goal.target_value} xuống {round(goal.target_value * 0.85, 1)} {goal.unit}, giữ nguyên nhịp độ mỗi ngày mà không dồn việc sang ngày mai.",
            "new_target_value": round(goal.target_value * 0.85, 1),
            "new_deadline": str(goal.deadline)
        },
        {
            "strategy": "extend_deadline",
            "title": "Phương án 2: Kéo giãn thời hạn (Giữ nguyên chất lượng đầu ra)",
            "description": f"Giữ nguyên mục tiêu {goal.target_value} {goal.unit} nhưng dời deadline thêm 7 ngày để rải đều phần việc bị trễ.",
            "new_target_value": goal.target_value,
            "new_deadline": str(goal.deadline + timedelta(days=7))
        },
        {
            "strategy": "reprioritize",
            "title": "Phương án 3: Đổi thứ tự ưu tiên",
            "description": "Tạm dừng các nhiệm vụ mềm trong tuần này, chỉ giữ lại các nhiệm vụ Hard Habit bắt buộc.",
            "new_target_value": goal.target_value,
            "new_deadline": str(goal.deadline)
        }
    ]
    return APIResponse(data={
        "goal_id": goal.id,
        "recorded_reason_type": payload.reason_type,
        "anti_burnout_policy": "Hệ thống không dồn cục nhiệm vụ bị lỡ sang ngày kế tiếp.",
        "options": options
    })

@router.post("/weekly-review-ai", response_model=APIResponse)
def generate_ai_weekly_review(
    payload: WeeklyMetricsInput,
    current_user: User = Depends(get_current_user)
):
    commentary = generate_weekly_review_commentary(payload)
    return APIResponse(data=commentary)
