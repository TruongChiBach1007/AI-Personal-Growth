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
    decompose_confirmed_draft_to_db,
    generate_weekly_review_commentary,
    adapt_goal_for_heavy_item,
    auto_adjust_monthly_workload,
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
    est_daily_minutes = draft.daily_sample_tasks[0].estimated_minutes if draft.daily_sample_tasks else 45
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
    saved = decompose_confirmed_draft_to_db(
        session=session,
        user=current_user,
        pillar_id=payload.pillar_id,
        start_date=payload.start_date,
        deadline=payload.deadline,
        verification_level=payload.verification_level,
        draft=payload.confirmed_draft,
    )
    return APIResponse(data={
        "message": "Đã lưu và phân rã kế hoạch cá nhân hóa từ Tháng → Tuần → Hành động từng ngày.",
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


@router.get("/monthly-health", response_model=APIResponse)
def get_monthly_workload_health(
    lookback_days: int = 30,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Kiểm tra tỷ lệ miss nhiệm vụ trong 30 ngày gần nhất (chỉ kiểm tra, chưa ghi DB)."""
    res = auto_adjust_monthly_workload(
        session=session,
        user=current_user,
        lookback_days=lookback_days,
        dry_run=True,
    )
    return APIResponse(data=res)


@router.post("/auto-adjust-monthly", response_model=APIResponse)
def auto_adjust_monthly_workload_endpoint(
    lookback_days: int = 30,
    force: bool = False,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Tự động giảm khối lượng nhiệm vụ mềm sắp tới nếu miss quá nhiều trong tháng (giữ 100% Hard Habit)."""
    res = auto_adjust_monthly_workload(
        session=session,
        user=current_user,
        lookback_days=lookback_days,
        dry_run=False,
        force=force,
    )
    return APIResponse(data=res)
