from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select
from app.core.db import get_session
from app.core.security import get_current_user
from app.models import User, Goal, Task
from app.schemas import (
    APIResponse,
    PlannerDraftRequest,
    PlannerConfirmRequest,
    GoalCreateRequest,
    ReplanRequest,
    WeeklyMetricsInput
)
from app.services.planner import generate_ai_plan_draft, decompose_goal_python, generate_weekly_review_commentary
from app.services.capacity import check_user_capacity

router = APIRouter(prefix="/planner", tags=["5. AI Planner, Replan & Review AI"])

@router.post("/draft", response_model=APIResponse)
def create_planner_draft(
    payload: PlannerDraftRequest,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """
    Bước 1: Sinh bản nháp bằng AI (có câu hỏi làm rõ, giả định, milestone) + kiểm tra Capacity.
    KHÔNG ghi vào Database cho đến khi người dùng gọi /planner/confirm.
    """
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
    """
    Bước 2: Người dùng đã xem, sửa và duyệt bản nháp -> Lưu chính thức vào Database.
    """
    d = payload.confirmed_draft
    create_req = GoalCreateRequest(
        pillar_id=payload.pillar_id,
        title=d.suggested_title,
        description="Mục tiêu được khởi tạo qua AI Planner | Giả định: " + "; ".join(d.assumptions),
        goal_type=d.goal_type,
        target_value=d.target_value,
        unit=d.unit,
        frequency_per_week=d.frequency_per_week,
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

@router.post("/replan", response_model=APIResponse)
def suggest_recovery_replan(
    payload: ReplanRequest,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """
    Đề xuất kế hoạch bù khi nghỉ/trễ hạn.
    TUYỆT ĐỐI KHÔNG tự động dồn toàn bộ khối lượng sang ngày hôm sau.
    """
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
            "description": "Tạm dừng các nhiệm vụ thuộc nhóm 'Phát triển' (Develop) trong tuần này để dành trọn thời gian phục hồi mục tiêu Trọng tâm.",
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
