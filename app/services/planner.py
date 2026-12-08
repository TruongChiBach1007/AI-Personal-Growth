import json
import math
import logging
from datetime import date, timedelta
from typing import Any
from sqlmodel import Session, select
from app.core.config import settings
from app.core.llm import get_genai_client
from app.models import Goal, Task, Milestone, User
from app.schemas import (
    GoalCreateRequest,
    PlannerDraftRequest,
    AIPlanDraftSchema,
    MilestoneInput,
    WeeklyMetricsInput,
    AdaptiveItemWorkloadRequest,
    InjectAdhocProjectRequest,
    MonthlyTargetItem,
    WeeklyTargetItem,
    DailySampleTaskItem,
    MonthlyRoadmapItem,
    WeeklyRoadmapItem,
)

logger = logging.getLogger(__name__)

# ==========================================================
# 1. THUẬT TOÁN PYTHON THUẦN & HỖ TRỢ HARD HABIT / THROUGHPUT
# ==========================================================
def get_available_workdays(start_date: date, end_date: date, rest_days: list[int]) -> list[date]:
    days = []
    curr = start_date
    while curr <= end_date:
        if curr.weekday() not in rest_days:
            days.append(curr)
        curr += timedelta(days=1)
    return days

def decompose_goal_python(
    session: Session,
    user: User,
    req: GoalCreateRequest
) -> dict[str, Any]:
    rest_days = json.loads(user.rest_days_json or "[6]")
    requires_ev = (req.verification_level == "required")
    # Hard Habit được ưu tiên rank 1 (ghim lên đầu Catalog & Dashboard), Project rank 2, Measurable/Elastic rank 3
    default_rank = 1 if req.is_hard_habit else (2 if req.goal_type == "project" else 3)

    # 1. Tạo Goal gốc (Level: Year hoặc Sprint)
    year_goal = Goal(
        user_id=user.id,
        pillar_id=req.pillar_id,
        parent_id=None,
        title=req.title,
        description=req.description,
        level="year",
        goal_type=req.goal_type,
        target_value=req.target_value,
        unit=req.unit,
        frequency_per_week=req.frequency_per_week,
        is_hard_habit=req.is_hard_habit,
        daily_throughput_limit=req.daily_throughput_limit,
        start_date=req.start_date,
        deadline=req.deadline,
        verification_level=req.verification_level,
        is_locked=False,
        version=1
    )
    session.add(year_goal)
    session.flush()

    created_months = []
    created_weeks = []
    created_tasks = []

    total_days = max(1, (req.deadline - req.start_date).days + 1)
    num_months = max(1, min(12, math.ceil(total_days / 30)))

    if req.goal_type == "measurable":
        monthly_val = round(req.target_value / num_months, 2)
        for m in range(num_months):
            m_start = req.start_date + timedelta(days=m * 30)
            m_end = min(req.deadline, m_start + timedelta(days=29))
            if m_start > req.deadline:
                break
            m_goal = Goal(
                user_id=user.id,
                pillar_id=req.pillar_id,
                parent_id=year_goal.id,
                title=f"Tháng {m+1}: {req.title} ({monthly_val} {req.unit})",
                level="month",
                goal_type="measurable",
                target_value=monthly_val,
                unit=req.unit,
                is_hard_habit=req.is_hard_habit,
                daily_throughput_limit=req.daily_throughput_limit,
                start_date=m_start,
                deadline=m_end,
                verification_level=req.verification_level
            )
            session.add(m_goal)
            session.flush()
            created_months.append(m_goal)

            weekly_val = round(monthly_val / 4, 2)
            for w in range(4):
                w_start = m_start + timedelta(days=w * 7)
                w_end = min(m_end, w_start + timedelta(days=6))
                if w_start > m_end:
                    break
                w_goal = Goal(
                    user_id=user.id,
                    pillar_id=req.pillar_id,
                    parent_id=m_goal.id,
                    title=f"Tuần {m*4 + w + 1}: Đạt {weekly_val} {req.unit}",
                    level="week",
                    goal_type="measurable",
                    target_value=weekly_val,
                    unit=req.unit,
                    is_hard_habit=req.is_hard_habit,
                    daily_throughput_limit=req.daily_throughput_limit,
                    start_date=w_start,
                    deadline=w_end,
                    verification_level=req.verification_level
                )
                session.add(w_goal)
                session.flush()
                created_weeks.append(w_goal)

                if m == 0 and w < 2:
                    workdays = get_available_workdays(w_start, w_end, rest_days) or [w_start]
                    daily_val = round(weekly_val / len(workdays), 2)
                    if req.daily_throughput_limit and daily_val > req.daily_throughput_limit:
                        daily_val = req.daily_throughput_limit
                    for d in workdays:
                        prefix = "📌 [BẮT BUỘC] " if req.is_hard_habit else ""
                        t = Task(
                            user_id=user.id,
                            goal_id=w_goal.id,
                            title=f"{prefix}{req.title} - Hoàn thành {daily_val} {req.unit}",
                            due_date=d,
                            estimated_minutes=45,
                            target_value=daily_val,
                            unit=req.unit,
                            is_hard_habit=req.is_hard_habit,
                            priority_rank=default_rank,
                            requires_evidence=requires_ev
                        )
                        session.add(t)
                        created_tasks.append(t)

    elif req.goal_type == "habit":
        freq = req.frequency_per_week or 5
        for m in range(num_months):
            m_start = req.start_date + timedelta(days=m * 30)
            m_end = min(req.deadline, m_start + timedelta(days=29))
            if m_start > req.deadline:
                break
            m_goal = Goal(
                user_id=user.id,
                pillar_id=req.pillar_id,
                parent_id=year_goal.id,
                title=f"Tháng {m+1}: Duy trì {req.title} ({freq * 4} buổi)",
                level="month",
                goal_type="habit",
                target_value=float(freq * 4),
                unit="buổi",
                frequency_per_week=freq,
                is_hard_habit=req.is_hard_habit,
                start_date=m_start,
                deadline=m_end,
                verification_level=req.verification_level
            )
            session.add(m_goal)
            session.flush()
            created_months.append(m_goal)

            for w in range(4):
                w_start = m_start + timedelta(days=w * 7)
                w_end = min(m_end, w_start + timedelta(days=6))
                if w_start > m_end:
                    break
                w_goal = Goal(
                    user_id=user.id,
                    pillar_id=req.pillar_id,
                    parent_id=m_goal.id,
                    title=f"Tuần {m*4 + w + 1}: {freq} buổi {req.title}",
                    level="week",
                    goal_type="habit",
                    target_value=float(freq),
                    unit="buổi",
                    frequency_per_week=freq,
                    is_hard_habit=req.is_hard_habit,
                    start_date=w_start,
                    deadline=w_end,
                    verification_level=req.verification_level
                )
                session.add(w_goal)
                session.flush()
                created_weeks.append(w_goal)

                if m == 0 and w < 2:
                    workdays = get_available_workdays(w_start, w_end, rest_days) or [w_start]
                    selected_days = workdays[:freq] if freq >= 4 else workdays[::2][:freq]
                    if len(selected_days) < min(freq, len(workdays)):
                        selected_days = workdays[:freq]
                    for d in selected_days:
                        prefix = "📌 [HARD HABIT] " if req.is_hard_habit else ""
                        t = Task(
                            user_id=user.id,
                            goal_id=w_goal.id,
                            title=f"{prefix}{req.title} (1 buổi)",
                            due_date=d,
                            estimated_minutes=60,
                            target_value=1.0,
                            unit="buổi",
                            is_hard_habit=req.is_hard_habit,
                            priority_rank=1 if req.is_hard_habit else 2,
                            requires_evidence=requires_ev
                        )
                        session.add(t)
                        created_tasks.append(t)

    else:  # project
        ms_list = req.milestones or [
            MilestoneInput(title="Giai đoạn 1: Khởi tạo & Thiết kế", order_index=1, estimated_hours=10, deadline_offset_days=7),
            MilestoneInput(title="Giai đoạn 2: Triển khai cốt lõi", order_index=2, estimated_hours=20, depends_on_order=1, deadline_offset_days=21),
            MilestoneInput(title="Giai đoạn 3: Kiểm thử & Nghiệm thu", order_index=3, estimated_hours=10, depends_on_order=2, deadline_offset_days=30),
        ]
        m_goal = Goal(
            user_id=user.id,
            pillar_id=req.pillar_id,
            parent_id=year_goal.id,
            title=f"Tháng 1: Triển khai dự án {req.title}",
            level="month",
            goal_type="project",
            target_value=float(len(ms_list)),
            unit="milestone",
            is_hard_habit=req.is_hard_habit,
            start_date=req.start_date,
            deadline=req.deadline,
            verification_level=req.verification_level
        )
        session.add(m_goal)
        session.flush()
        created_months.append(m_goal)

        prev_ms_id = None
        for idx, ms_in in enumerate(ms_list):
            ms_deadline = min(req.deadline, req.start_date + timedelta(days=ms_in.deadline_offset_days))
            ms = Milestone(
                goal_id=year_goal.id,
                title=ms_in.title,
                order_index=ms_in.order_index,
                estimated_hours=ms_in.estimated_hours,
                depends_on_id=prev_ms_id,
                deadline=ms_deadline
            )
            session.add(ms)
            session.flush()
            prev_ms_id = ms.id

            w_goal = Goal(
                user_id=user.id,
                pillar_id=req.pillar_id,
                parent_id=m_goal.id,
                title=f"Tuần {idx+1}: {ms_in.title}",
                level="week",
                goal_type="project",
                target_value=1.0,
                unit="milestone",
                is_hard_habit=req.is_hard_habit,
                start_date=req.start_date + timedelta(days=idx * 7),
                deadline=ms_deadline,
                verification_level=req.verification_level
            )
            session.add(w_goal)
            session.flush()
            created_weeks.append(w_goal)

            t = Task(
                user_id=user.id,
                goal_id=w_goal.id,
                title=f"Thực thi Milestone: {ms_in.title}",
                due_date=min(ms_deadline, req.start_date + timedelta(days=idx * 7)),
                estimated_minutes=int(ms_in.estimated_hours * 60 / 3),
                target_value=1.0,
                unit="milestone",
                is_hard_habit=req.is_hard_habit,
                priority_rank=default_rank,
                requires_evidence=requires_ev
            )
            session.add(t)
            created_tasks.append(t)

    session.commit()
    session.refresh(year_goal)
    return {
        "year_goal_id": year_goal.id,
        "title": year_goal.title,
        "goal_type": year_goal.goal_type,
        "is_hard_habit": year_goal.is_hard_habit,
        "months_created": len(created_months),
        "weeks_created": len(created_weeks),
        "sample_tasks_created": len(created_tasks)
    }


def decompose_confirmed_draft_to_db(
    session: Session,
    user: User,
    pillar_id: int,
    start_date: date,
    deadline: date,
    verification_level: str,
    draft: AIPlanDraftSchema,
) -> dict[str, Any]:
    """
    Phân rã Bản đề xuất Cá nhân hóa đã được người dùng duyệt thành Cây Mục tiêu 4 cấp thực chất:
    - Cấp 1 (Year/Root): Định hướng mục tiêu lớn (tiêu đề chuẩn, chiến lược tổng thể).
    - Cấp 2 (Month): Các giai đoạn tháng mang tiêu đề chuyên môn rõ ràng (từ monthly_roadmap).
    - Cấp 3 (Week): Các chặng tuần cụ thể hóa từ tháng (từ weekly_roadmap) — TUYỆT ĐỐI KHÔNG chia lẻ vô nghĩa kiểu '0.07 đơn vị'.
    - Cấp 4 (Day Tasks): Các đầu việc hành động chi tiết từng ngày (học gì, tập gì, phương pháp nào, bao nhiêu phút)
      được rải trực tiếp vào lịch làm việc thực tế (bao gồm cả hôm nay nếu nằm trong khung kế hoạch).
    """
    if not draft.monthly_roadmap and not draft.daily_sample_tasks:
        # Tương thích ngược nếu client cũ gọi confirm mà không có roadmap chi tiết
        fallback_req = GoalCreateRequest(
            pillar_id=pillar_id,
            title=draft.suggested_title,
            description=draft.strategy_overview or ("Giả định: " + "; ".join(draft.assumptions)),
            goal_type=draft.goal_type,
            target_value=max(1.0, draft.target_value),
            unit=draft.unit or "buổi",
            frequency_per_week=draft.frequency_per_week or 4,
            is_hard_habit=draft.is_hard_habit,
            daily_throughput_limit=draft.daily_throughput_limit,
            start_date=start_date,
            deadline=deadline,
            verification_level=verification_level,  # type: ignore[arg-type]
            milestones=draft.milestones,
        )
        return decompose_goal_python(session, user, fallback_req)

    rest_days = json.loads(user.rest_days_json or "[6]")
    requires_ev = verification_level == "required"
    default_rank = 1 if draft.is_hard_habit else (2 if draft.goal_type == "project" else 2)

    total_days = max(7, (deadline - start_date).days + 1)
    num_months = max(1, min(12, math.ceil(total_days / 30)))

    # Chuẩn bị danh sách đầu việc hàng ngày đã được cá nhân hóa
    blueprint_tasks = [t for t in draft.daily_sample_tasks if t.title.strip()]
    if not blueprint_tasks:
        blueprint_tasks = [
            DailySampleTaskItem(
                day_offset=0,
                title=f"Thực hiện phiên trọng tâm: {draft.suggested_title[:80]}",
                method_guide="Tập trung sâu không xao nhãng, ghi nhận kết quả sau buổi.",
                estimated_minutes=45,
                is_hard_habit=draft.is_hard_habit,
            )
        ]

    freq_per_week = draft.frequency_per_week or min(6, max(3, 7 - len(rest_days)))
    estimated_total_sessions = float(max(len(blueprint_tasks), num_months * 4 * freq_per_week))

    desc_parts = []
    if draft.strategy_overview:
        desc_parts.append(draft.strategy_overview.strip())
    if draft.assumptions:
        desc_parts.append("Cơ sở cá nhân hóa: " + "; ".join(draft.assumptions))

    # 1. Tạo Root Goal (Cấp định hướng lớn)
    root_goal = Goal(
        user_id=user.id,
        pillar_id=pillar_id,
        parent_id=None,
        title=draft.suggested_title.strip(),
        description=" | ".join(desc_parts)[:2000],
        level="year",
        goal_type=draft.goal_type,
        target_value=round(max(1.0, draft.target_value or estimated_total_sessions), 1),
        unit=draft.unit.strip() or "buổi",
        frequency_per_week=freq_per_week,
        is_hard_habit=draft.is_hard_habit,
        daily_throughput_limit=draft.daily_throughput_limit,
        start_date=start_date,
        deadline=deadline,
        verification_level=verification_level,
        assumptions_json=json.dumps(draft.assumptions, ensure_ascii=False),
        is_locked=False,
        version=1,
    )
    session.add(root_goal)
    session.flush()

    # Lưu Milestones nếu có
    prev_ms_id = None
    for idx_ms, ms_in in enumerate(draft.milestones, start=1):
        ms_dl = min(deadline, start_date + timedelta(days=max(1, ms_in.deadline_offset_days)))
        ms_row = Milestone(
            goal_id=root_goal.id,
            title=ms_in.title,
            order_index=ms_in.order_index or idx_ms,
            estimated_hours=ms_in.estimated_hours,
            depends_on_id=prev_ms_id,
            deadline=ms_dl,
        )
        session.add(ms_row)
        session.flush()
        prev_ms_id = ms_row.id

    # 2. Tạo các Mục tiêu Tháng (từ monthly_roadmap)
    roadmap_months = list(draft.monthly_roadmap)
    created_months: list[Goal] = []
    created_weeks: list[Goal] = []
    created_tasks: list[Task] = []

    roadmap_weeks_by_month: dict[int, list[WeeklyRoadmapItem]] = {}
    for w_item in draft.weekly_roadmap:
        roadmap_weeks_by_month.setdefault(w_item.month_index, []).append(w_item)

    all_weeks_flat = list(draft.weekly_roadmap)
    global_week_counter = 0

    for m_idx in range(num_months):
        m_num = m_idx + 1
        m_start = start_date + timedelta(days=m_idx * 30)
        m_end = min(deadline, m_start + timedelta(days=29)) if m_idx < num_months - 1 else deadline
        if m_start > deadline:
            break

        if m_idx < len(roadmap_months):
            rm = roadmap_months[m_idx]
            m_title = rm.title.strip()
            if not m_title.lower().startswith("tháng"):
                m_title = f"Tháng {m_num}: {m_title}"
            m_desc = f"{rm.focus_summary} | Đích tháng: {rm.target_metric}".strip(" |")
        else:
            m_title = f"Tháng {m_num}: Tăng tốc thực thi & củng cố kỷ luật — {draft.suggested_title[:70]}"
            m_desc = "Duy trì đều đặn các đầu việc cốt lõi và đánh giá tiến bộ cuối tháng."

        m_goal = Goal(
            user_id=user.id,
            pillar_id=pillar_id,
            parent_id=root_goal.id,
            title=m_title[:250],
            description=m_desc[:1000],
            level="month",
            goal_type=draft.goal_type,
            target_value=float(freq_per_week * 4),
            unit="buổi hoàn thành",
            frequency_per_week=freq_per_week,
            is_hard_habit=draft.is_hard_habit,
            daily_throughput_limit=draft.daily_throughput_limit,
            start_date=m_start,
            deadline=m_end,
            verification_level=verification_level,
        )
        session.add(m_goal)
        session.flush()
        created_months.append(m_goal)

        # 3. Chia từng Tháng thành các Tuần cụ thể
        month_week_candidates = roadmap_weeks_by_month.get(m_num, [])
        for w_in_m in range(4):
            w_start = m_start + timedelta(days=w_in_m * 7)
            w_end = min(m_end, w_start + timedelta(days=6))
            if w_start > m_end:
                break
            global_week_counter += 1

            if w_in_m < len(month_week_candidates):
                rw = month_week_candidates[w_in_m]
                w_title = rw.title.strip()
                w_desc = rw.focus_actions.strip()
            elif global_week_counter - 1 < len(all_weeks_flat):
                rw = all_weeks_flat[global_week_counter - 1]
                w_title = rw.title.strip()
                w_desc = rw.focus_actions.strip()
            else:
                sample_focus = blueprint_tasks[(global_week_counter - 1) % len(blueprint_tasks)].title
                w_title = f"Tuần {global_week_counter}: Thực hành chuyên sâu — {sample_focus[:80]}"
                w_desc = "Hoàn thành đầy đủ các phiên hành động trọng tâm trong tuần."

            if not w_title.lower().startswith("tuần"):
                w_title = f"Tuần {global_week_counter}: {w_title}"

            w_goal = Goal(
                user_id=user.id,
                pillar_id=pillar_id,
                parent_id=m_goal.id,
                title=w_title[:250],
                description=w_desc[:1000],
                level="week",
                goal_type=draft.goal_type,
                target_value=float(freq_per_week),
                unit="nhiệm vụ",
                frequency_per_week=freq_per_week,
                is_hard_habit=draft.is_hard_habit,
                daily_throughput_limit=draft.daily_throughput_limit,
                start_date=w_start,
                deadline=w_end,
                verification_level=verification_level,
            )
            session.add(w_goal)
            session.flush()
            created_weeks.append(w_goal)

            # 4. Rải các Hành động Ngày chi tiết (cho 4 tuần đầu tiên + tuần chứa ngày hôm nay)
            today_dt = date.today()
            is_current_week = w_start <= today_dt <= w_end
            if global_week_counter <= 4 or is_current_week:
                workdays = get_available_workdays(w_start, w_end, rest_days) or [w_start]
                # Đảm bảo hôm nay luôn có hành động bắt đầu ngay nếu hôm nay thuộc tuần hiện tại
                if is_current_week and today_dt not in workdays:
                    workdays = sorted(set([today_dt] + workdays))

                selected_days = workdays[:freq_per_week] if freq_per_week >= len(workdays) - 1 else workdays[:freq_per_week]
                if is_current_week and today_dt not in selected_days:
                    selected_days = sorted(set([today_dt] + selected_days[: max(1, freq_per_week - 1)]))

                for d_idx, d_val in enumerate(selected_days):
                    # Vào ngày hôm nay hoặc ngày khởi đầu, nếu kế hoạch có 2 hoạt động bổ trợ ngắn (VD Học lý thuyết + Ôn Flashcard <= 90p),
                    # có thể xếp tối đa 2 đầu việc con rõ ràng trong ngày nếu tổng phút <= quỹ giờ rảnh.
                    primary_bp = blueprint_tasks[(global_week_counter + d_idx - 1) % len(blueprint_tasks)]
                    is_pinned = bool(primary_bp.is_hard_habit or draft.is_hard_habit)
                    pin_prefix = "📌 " if is_pinned and not primary_bp.title.startswith("📌") else ""
                    method_suffix = f" · [{primary_bp.method_guide}]" if primary_bp.method_guide.strip() else ""
                    task_title = f"{pin_prefix}{primary_bp.title.strip()}{method_suffix}"[:250]

                    t_main = Task(
                        user_id=user.id,
                        goal_id=w_goal.id,
                        title=task_title,
                        due_date=d_val,
                        estimated_minutes=max(15, int(primary_bp.estimated_minutes or 45)),
                        target_value=1.0,
                        unit="phiên",
                        is_hard_habit=is_pinned,
                        priority_rank=1 if is_pinned else default_rank,
                        requires_evidence=requires_ev,
                    )
                    session.add(t_main)
                    created_tasks.append(t_main)

                    # Nếu có từ 2 đầu việc hàng ngày khác nhau trở lên (VD: Ôn bài mới + Luyện đề/Flashcard) và còn dư quỹ giờ
                    if len(blueprint_tasks) >= 2 and d_val == today_dt:
                        second_bp = blueprint_tasks[(global_week_counter + d_idx) % len(blueprint_tasks)]
                        if second_bp.title.strip() != primary_bp.title.strip():
                            sec_method = f" · [{second_bp.method_guide}]" if second_bp.method_guide.strip() else ""
                            t_sec = Task(
                                user_id=user.id,
                                goal_id=w_goal.id,
                                title=f"{second_bp.title.strip()}{sec_method}"[:250],
                                due_date=d_val,
                                estimated_minutes=max(15, int(second_bp.estimated_minutes or 25)),
                                target_value=1.0,
                                unit="phiên",
                                is_hard_habit=False,
                                priority_rank=2,
                                requires_evidence=False,
                            )
                            session.add(t_sec)
                            created_tasks.append(t_sec)

    session.commit()
    session.refresh(root_goal)
    return {
        "year_goal_id": root_goal.id,
        "title": root_goal.title,
        "goal_type": root_goal.goal_type,
        "is_hard_habit": root_goal.is_hard_habit,
        "months_created": len(created_months),
        "weeks_created": len(created_weeks),
        "sample_tasks_created": len(created_tasks),
    }

# ==========================================================
# 2. GIẢI QUYẾT BÀI TOÁN 1: SÁCH 1.000 TRANG / NĂNG LỰC 50 TRANG/NGÀY
# ==========================================================
def adapt_goal_for_heavy_item(
    session: Session,
    user: User,
    req: AdaptiveItemWorkloadRequest
) -> dict[str, Any]:
    """
    Khi mục tiêu là '1 quyển/tuần' nhưng gặp cuốn sách dày 1.000 trang và user chỉ đọc được 50 trang/ngày:
    1. Tính tổng số ngày làm việc thực tế cần thiết: ceil(1000 / 50) = 20 ngày làm việc (~3.3 tuần).
    2. Tự động giãn tiến độ đọc cuốn sách này ra nhiều tuần theo đúng trần 50 trang/ngày (không ép đọc 143 trang/ngày).
    3. Quy đổi tương đương (Equivalent Credit): Ghi nhận cuốn 1.000 trang tương đương 3.33 quyển sách chuẩn (300 trang/quyển)
       để người dùng không bị báo trễ hạn mục tiêu tháng/năm một cách vô lý.
    """
    root_goal = session.get(Goal, req.goal_id)
    rest_days = json.loads(user.rest_days_json or "[6]")

    required_workdays = math.ceil(req.actual_workload / req.daily_capacity)
    equivalent_units = round(req.actual_workload / req.standard_unit_equivalent, 2)

    # Tạo 1 Goal con chuyên biệt cho cuốn sách/thực thể nặng này
    item_goal = Goal(
        user_id=user.id,
        pillar_id=root_goal.pillar_id if root_goal else 2,
        parent_id=root_goal.id if root_goal else None,
        title=f"[Adaptive Pacing] {req.item_title} ({int(req.actual_workload)} {req.workload_unit} ~ {equivalent_units} {root_goal.unit if root_goal else 'quyển'})",
        description=f"Tự động giãn lịch theo năng lực {req.daily_capacity} {req.workload_unit}/ngày. Quy đổi tương đương {equivalent_units} đơn vị chuẩn.",
        level="week",
        goal_type="measurable",
        target_value=req.actual_workload,
        unit=req.workload_unit,
        daily_throughput_limit=req.daily_throughput_limit if hasattr(req, "daily_throughput_limit") else req.daily_capacity,
        start_date=req.start_date,
        deadline=req.start_date + timedelta(days=int(required_workdays * 1.2) + 2)
    )
    session.add(item_goal)
    session.flush()

    # Rải task từng ngày đúng bằng daily_capacity (50 trang/ngày), bỏ qua ngày nghỉ
    remaining = req.actual_workload
    curr_date = req.start_date
    daily_tasks_created = []
    page_cursor = 1

    while remaining > 0:
        if curr_date.weekday() not in rest_days:
            chunk = min(remaining, req.daily_capacity)
            end_page = int(page_cursor + chunk - 1)
            t = Task(
                user_id=user.id,
                goal_id=item_goal.id,
                title=f"Đọc '{req.item_title}': từ {req.workload_unit} {page_cursor} đến {end_page} ({int(chunk)} {req.workload_unit})",
                due_date=curr_date,
                estimated_minutes=60,
                target_value=chunk,
                unit=req.workload_unit,
                is_hard_habit=False,
                priority_rank=2
            )
            session.add(t)
            daily_tasks_created.append({
                "due_date": str(curr_date),
                "title": t.title,
                "workload": chunk
            })
            remaining -= chunk
            page_cursor = end_page + 1
        curr_date += timedelta(days=1)

    item_goal.deadline = curr_date - timedelta(days=1)
    session.add(item_goal)
    session.commit()

    weeks_spanned = math.ceil(len(daily_tasks_created) / (7 - len(rest_days)))
    return {
        "adaptive_goal_id": item_goal.id,
        "item_title": req.item_title,
        "actual_workload": req.actual_workload,
        "daily_capacity": req.daily_capacity,
        "required_workdays": required_workdays,
        "weeks_spanned": weeks_spanned,
        "equivalent_standard_units": equivalent_units,
        "new_adjusted_deadline": str(item_goal.deadline),
        "explanation": (
            f"Với khối lượng {int(req.actual_workload)} {req.workload_unit} và năng lực tối đa {int(req.daily_capacity)} {req.workload_unit}/ngày, "
            f"hệ thống KHÔNG ép bạn đọc {math.ceil(req.actual_workload / 6)} {req.workload_unit}/ngày để kịp 1 tuần. "
            f"Thay vào đó, AI đã trải phẳng thành {required_workdays} buổi đọc ({weeks_spanned} tuần) và ghi nhận cuốn này tương đương "
            f"{equivalent_units} quyển sách chuẩn trong tiến độ tháng/năm."
        ),
        "sample_daily_schedule": daily_tasks_created[:7]
    }

# ==========================================================
# 3. GIẢI QUYẾT BÀI TOÁN 2: CHÈN DỰ ÁN LẬP TRÌNH 30 NGÀY & BẢO VỆ HARD HABIT
# ==========================================================
def inject_adhoc_project_with_rebalancing(
    session: Session,
    user: User,
    req: InjectAdhocProjectRequest
) -> dict[str, Any]:
    """
    Khi người dùng chèn thêm 1 dự án ngắn hạn (VD: Dự án lập trình deadline 30 ngày) vào lịch đang chạy:
    1. Tạo Sprint Goal độc lập trong Catalog đã chọn.
    2. Phân rã ngược từ Deadline (Backward Scheduling) qua 4 pha kỹ thuật xuống tận từng ngày làm việc.
    3. Kiểm tra quỹ giờ rảnh:
       - TUYỆT ĐỐI GIỮ NGUYÊN các Task có is_hard_habit=True (VD: Tập gym 5 buổi/tuần).
       - Tự động giảm 40% khối lượng/thời lượng của các Task mềm (Elastic Tasks) trong đúng 30 ngày chạy dự án để chống quá tải.
    """
    rest_days = json.loads(user.rest_days_json or "[6]")
    end_date = req.start_date + timedelta(days=req.deadline_days - 1)
    workdays = get_available_workdays(req.start_date, end_date, rest_days) or [req.start_date]

    daily_project_minutes = max(30, int((req.total_estimated_hours * 60) / len(workdays)))

    sprint_goal = Goal(
        user_id=user.id,
        pillar_id=req.pillar_id,
        parent_id=None,
        title=f"🚀 [Sprint {req.deadline_days} ngày] {req.project_title}",
        description=f"Dự án chèn linh hoạt ({req.total_estimated_hours} giờ / {len(workdays)} ngày làm việc)",
        level="sprint",
        goal_type="project",
        target_value=float(len(workdays)),
        unit="task",
        is_hard_habit=False,
        start_date=req.start_date,
        deadline=end_date,
        verification_level="encouraged"
    )
    session.add(sprint_goal)
    session.flush()

    # Chia 4 pha dự án chuẩn kỹ thuật
    phases = [
        (0.0, 0.20, "Pha 1 - Phân tích & Thiết kế kiến trúc/DB"),
        (0.20, 0.70, "Pha 2 - Lập trình các module chức năng cốt lõi"),
        (0.70, 0.90, "Pha 3 - Tích hợp giao diện & Kiểm thử (Testing)"),
        (0.90, 1.01, "Pha 4 - Sửa lỗi, tối ưu & Đóng gói bàn giao"),
    ]
    for idx, (_, _, phase_title) in enumerate(phases, start=1):
        ms = Milestone(
            goal_id=sprint_goal.id,
            title=phase_title,
            order_index=idx,
            estimated_hours=round(req.total_estimated_hours * 0.25, 1),
            deadline=req.start_date + timedelta(days=min(req.deadline_days, int(req.deadline_days * (idx / 4))))
        )
        session.add(ms)

    # Kiểm tra & Tự động điều tiết (Throttle) các task mềm trong khung 30 ngày, bảo vệ Hard Habits
    throttled_tasks_count = 0
    protected_hard_habits_count = 0
    throttled_details: list[dict[str, Any]] = []
    protected_details: list[dict[str, Any]] = []
    daily_limit_min = int(user.free_hours_per_day * 60)

    if req.auto_throttle_elastic_tasks:
        existing_tasks = session.exec(
            select(Task).where(
                Task.user_id == user.id,
                Task.due_date >= req.start_date,
                Task.due_date <= end_date,
                Task.status == "pending"
            )
        ).all()
        seen_protected_titles: set[str] = set()
        seen_throttled_titles: set[str] = set()
        for et in existing_tasks:
            if et.is_hard_habit or et.priority_rank == 1:
                protected_hard_habits_count += 1
                clean_t = str(et.title or "").strip()
                if clean_t not in seen_protected_titles and len(protected_details) < 12:
                    seen_protected_titles.add(clean_t)
                    protected_details.append({
                        "title": clean_t,
                        "due_date": str(et.due_date),
                        "estimated_minutes": int(et.estimated_minutes or 0),
                        "target_value": float(et.target_value or 1.0),
                        "unit": et.unit,
                    })
            else:
                # Giảm nhẹ 40% thời lượng và khối lượng các task mềm để nhường chỗ cho dự án 30 ngày
                old_mins = int(et.estimated_minutes or 30)
                new_mins = max(15, int(old_mins * 0.6))
                old_target = float(et.target_value or 1.0)
                new_target = round(max(0.5, old_target * 0.6), 1)
                orig_title = str(et.title or "").strip()
                et.estimated_minutes = new_mins
                et.target_value = new_target
                if "[Giảm tải nhường Sprint]" not in et.title:
                    et.title = f"{et.title} [Giảm tải nhường Sprint]"
                session.add(et)
                throttled_tasks_count += 1
                if orig_title not in seen_throttled_titles and len(throttled_details) < 12:
                    seen_throttled_titles.add(orig_title)
                    throttled_details.append({
                        "title": orig_title,
                        "due_date": str(et.due_date),
                        "before_minutes": old_mins,
                        "after_minutes": new_mins,
                        "before_target": old_target,
                        "after_target": new_target,
                        "unit": et.unit,
                    })

    # Sinh task ngày cho dự án trong suốt 30 ngày
    created_project_tasks = []
    total_w = len(workdays)
    for i, d in enumerate(workdays):
        progress_ratio = i / max(1, total_w)
        phase_name = "Triển khai"
        for low, high, p_title in phases:
            if low <= progress_ratio < high:
                phase_name = p_title
                break
        t = Task(
            user_id=user.id,
            goal_id=sprint_goal.id,
            title=f"[{req.project_title}] Ngày {i+1}/{total_w}: {phase_name}",
            due_date=d,
            estimated_minutes=daily_project_minutes,
            target_value=1.0,
            unit="task",
            is_hard_habit=False,
            priority_rank=2  # Đứng ngay sau Hard Habit (rank 1), đứng trước task mềm (rank 3)
        )
        session.add(t)
        created_project_tasks.append({
            "due_date": str(d),
            "title": t.title,
            "estimated_minutes": daily_project_minutes
        })

    session.commit()
    return {
        "sprint_goal_id": sprint_goal.id,
        "project_title": req.project_title,
        "pillar_id": req.pillar_id,
        "start_date": str(req.start_date),
        "deadline": str(end_date),
        "total_workdays": total_w,
        "daily_project_minutes": daily_project_minutes,
        "hard_habits_protected": protected_hard_habits_count,
        "elastic_tasks_throttled": throttled_tasks_count,
        "protected_details": protected_details,
        "throttled_details": throttled_details,
        "rebalancing_summary": (
            f"Đã chèn dự án '{req.project_title}' ({daily_project_minutes} phút/ngày trong {total_w} ngày làm việc). "
            f"Giữ nguyên 100% ({protected_hard_habits_count}) nhiệm vụ Hard Habit bắt buộc, và tự động giảm tải nhẹ "
            f"{throttled_tasks_count} nhiệm vụ mềm để bạn không bị quá tải."
        ),
        "sample_daily_tasks": created_project_tasks[:7]
    }

# ==========================================================
# 4. ĐỘNG CƠ AI PLANNER (Có Retry 2 lần + Fallback Python)
# ==========================================================
def classify_goal_rule_based(statement: str) -> tuple[str, float, str, int]:
    s = statement.lower()
    if any(k in s for k in ["mỗi tuần", "buổi/tuần", "b/tuần", "thói quen", "duy trì", "hàng ngày", "tập gym", "chạy bộ"]):
        import re
        nums = re.findall(r"\d+", s)
        freq = int(nums[0]) if nums and int(nums[0]) <= 7 else 5
        return "habit", float(freq * 52), "buổi", freq
    if any(k in s for k in ["dự án", "xây dựng", "hoàn thiện", "app", "website", "đồ án", "sản phẩm", "lập trình"]):
        return "project", 4.0, "milestone", 3
    import re
    nums = re.findall(r"\d+", s)
    val = float(nums[0]) if nums else 48.0
    unit = "quyển" if "quyển" in s or "cuốn" in s else ("trang" if "trang" in s else ("km" if "km" in s else "đơn vị"))
    return "measurable", val, unit, 5

def build_fallback_ai_draft(req: PlannerDraftRequest, user: User) -> AIPlanDraftSchema:
    g_type, val, unit, freq = classify_goal_rule_based(req.raw_goal_statement)
    needs_clarification = len(req.raw_goal_statement.strip().split()) < 4 and not req.user_answers
    questions = []
    if needs_clarification:
        questions = [
            "Mức năng lực tối đa mỗi ngày của bạn cho việc này là bao nhiêu (VD: đọc tối đa 50 trang/ngày, hay dành 60 phút/ngày)?",
            "Bạn có muốn bật chế độ 'Hard Habit' (Ghim bắt buộc lên đầu danh mục mỗi ngày) cho mục tiêu này không?",
            "Nếu phát sinh việc đột xuất trong tháng, mục tiêu này được phép co giãn hay phải giữ cố định?"
        ]
    assumptions = [
        f"Quỹ thời gian rảnh khai báo: {user.free_hours_per_day} giờ/ngày.",
        "4 trụ cột đóng vai trò là Catalog phân loại, ưu tiên cá nhân hóa theo năng lực thực tế của bạn.",
    ]
    if req.is_hard_habit:
        assumptions.append("Đã bật chế độ HARD HABIT: Việc này sẽ luôn được ghim lên đầu Catalog mỗi ngày và không bị cắt giảm khi chèn dự án mới.")
    if req.daily_throughput_limit:
        assumptions.append(f"Giới hạn năng lực thực thi: Tối đa {req.daily_throughput_limit} đơn vị/ngày (nếu gặp đầu việc lớn như sách 1.000 trang, hệ thống sẽ tự giãn tuần).")

    milestones = []
    if g_type == "project":
        milestones = [
            MilestoneInput(title="Pha 1: Phân tích yêu cầu & Thiết kế khung", order_index=1, estimated_hours=8.0, deadline_offset_days=7),
            MilestoneInput(title="Pha 2: Xây dựng chức năng cốt lõi (MVP)", order_index=2, estimated_hours=16.0, depends_on_order=1, deadline_offset_days=21),
            MilestoneInput(title="Pha 3: Kiểm thử, tối ưu & Hoàn thiện đầu ra", order_index=3, estimated_hours=8.0, depends_on_order=2, deadline_offset_days=30),
        ]
    # Tính target theo loại mục tiêu (giữ nguyên công thức cũ)
    if g_type == "measurable":
        monthly_val = round(val / 12, 2)
        weekly_val = round(val / 48, 2)
    elif g_type == "habit":
        monthly_val = float(freq * 4)
        weekly_val = float(freq)
    else:  # project
        monthly_val = 1.0
        weekly_val = 1.0
    return AIPlanDraftSchema(
        goal_type=g_type,
        suggested_title=req.raw_goal_statement.strip(),
        target_value=val,
        unit=unit,
        frequency_per_week=freq if g_type == "habit" else None,
        is_hard_habit=req.is_hard_habit,
        daily_throughput_limit=req.daily_throughput_limit,
        needs_clarification=needs_clarification,
        clarifying_questions=questions,
        assumptions=assumptions,
        uncertainties=["Khối lượng từng đầu việc thực tế (như độ dày từng cuốn sách) có thể khác nhau, dùng tính năng Adaptive Workload để tự giãn lịch khi cần."],
        milestones=milestones,
        monthly_targets=[
            MonthlyTargetItem(month=1, target=float(monthly_val), unit=unit),
            MonthlyTargetItem(month=2, target=float(monthly_val), unit=unit),
        ],
        weekly_targets=[
            WeeklyTargetItem(week=1, target=float(weekly_val), unit=unit),
            WeeklyTargetItem(week=2, target=float(weekly_val), unit=unit),
        ],
        daily_sample_tasks=[
            DailySampleTaskItem(
                day_offset=0,
                title=f"{'📌 [HARD HABIT] ' if req.is_hard_habit else ''}{req.raw_goal_statement}",
                estimated_minutes=45,
                is_hard_habit=req.is_hard_habit,
            ),
        ],
    )

def generate_ai_plan_draft(req: PlannerDraftRequest, user: User) -> tuple[AIPlanDraftSchema, str]:
    if not settings.GEMINI_API_KEY:
        return build_fallback_ai_draft(req, user), "python_fallback_no_api_key"

    try:
        from google.genai import types
        client = get_genai_client()
        if client is None:
            return build_fallback_ai_draft(req, user), "python_fallback_no_api_key"
    except Exception as e:
        logger.warning(f"Không khởi tạo được Gemini SDK: {e}")
        return build_fallback_ai_draft(req, user), "python_fallback_sdk_error"

    prompt = f"""
Bạn là Chuyên gia AI Hoạch định Mục tiêu Cá nhân hóa thực tế.
QUY TẮC SỐ 1 (CỰC KỲ QUAN TRỌNG):
- TUYỆT ĐỐI CẤM chia cơ học con số trong tên mục tiêu thành các đơn vị vô nghĩa (VD: CẤM chia "6 múi" thành "0.5 múi/tháng", CẤM chia "học bổng kỳ 2" thành "0.07 đơn vị/tuần", CẤM chia "IELTS 7.0" thành "0.6 điểm/tháng").
- Hãy quy đổi mục tiêu kết quả thành CHỈ SỐ HÀNH ĐỘNG ĐO LƯỜNG ĐƯỢC (VD: số buổi học sâu/tuần, số buổi tập kháng lực/tuần, % hoàn thành lộ trình).
- Phân rã từ Tiêu đề lớn -> `monthly_roadmap` (tiêu đề từng tháng mang tính định hướng giai đoạn) -> `weekly_roadmap` (tiêu đề từng tuần cụ thể hơn) -> `daily_sample_tasks` (3-4 đầu việc hành động chi tiết từng ngày: làm gì, học/tập nội dung gì, bằng phương pháp nào trong `method_guide`, bao nhiêu phút, TUYỆT ĐỐI KHÔNG lặp lại nguyên xi câu nhập ban đầu của người dùng).

Thông tin đầu vào của người dùng:
- Mục tiêu mong muốn: "{req.raw_goal_statement}"
- Trả lời bổ sung (nếu có): {json.dumps(req.user_answers or {}, ensure_ascii=False)}
- Có phải Hard Habit bắt buộc trong ngày không: {req.is_hard_habit}
- Giới hạn năng lực mỗi ngày (daily_throughput_limit): {req.daily_throughput_limit}
- Ngày bắt đầu: {req.start_date} | Hạn hoàn thành: {req.deadline}
- Quỹ giờ rảnh mỗi ngày: {user.free_hours_per_day} giờ | Ngày nghỉ: {user.rest_days_json}
"""
    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model=settings.GEMINI_MODEL_TEXT,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=AIPlanDraftSchema,
                    temperature=0.2,
                ),
            )
            parsed = AIPlanDraftSchema.model_validate_json(response.text)
            return parsed, f"gemini_ai_attempt_{attempt+1}"
        except Exception as e:
            logger.error(f"AI Planner attempt {attempt+1} failed: {e}")

    return build_fallback_ai_draft(req, user), "python_fallback_after_retries"

def generate_weekly_review_commentary(metrics: WeeklyMetricsInput) -> dict[str, Any]:
    fallback_comment = {
        "summary": (
            f"Trong tuần ({metrics.week_start} đến {metrics.week_end}), bạn đạt tỷ lệ hoàn thành "
            f"{metrics.completion_rate:.1f}%, có {metrics.delayed_milestones_count} cột mốc bị trễ và "
            f"{metrics.evidence_coverage_rate:.1f}% nhiệm vụ có minh chứng."
        ),
        "insights": [
            "Các nhiệm vụ Hard Habit được ưu tiên giữ nhịp ổn định đầu ngày.",
            "Các mục tiêu định lượng linh hoạt được điều chỉnh theo năng lực thực tế."
        ],
        "next_week_suggestions": [
            "Nếu tuần tới đọc sách dày hoặc có dự án ngắn hạn, hãy dùng chế độ Adaptive Pacing để tự giãn lịch.",
            "Tiếp tục ghim các Hard Habit quan trọng lên đầu mỗi Catalog."
        ],
        "engine": "rule_based_verified"
    }
    return fallback_comment


def auto_adjust_monthly_workload(
    session: Session,
    user: User,
    lookback_days: int = 30,
    miss_rate_threshold: float = 0.35,
    min_missed_count: int = 3,
    dry_run: bool = False,
    force: bool = False,
) -> dict[str, Any]:
    """
    Quét lịch sử nhiệm vụ trong `lookback_days` ngày gần nhất (mặc định 30 ngày).
    Nếu người dùng miss quá nhiều nhiệm vụ (tỷ lệ miss >= 35% hoặc >= 3 nhiệm vụ bị lỡ):
    - Mức vừa (35%–54% hoặc 3–5 task miss): tự động giảm 20% thời lượng & mục tiêu các nhiệm vụ mềm sắp tới.
    - Mức nặng (>= 55% hoặc >= 6 task miss): tự động giảm 35% thời lượng & mục tiêu các nhiệm vụ mềm sắp tới.
    - Bảo vệ 100% các Hard Habit (is_hard_habit=True) không bị cắt giảm.
    """
    today = date.today()
    window_start = today - timedelta(days=max(7, lookback_days))

    past_tasks = list(
        session.exec(
            select(Task).where(
                Task.user_id == user.id,
                Task.due_date >= window_start,
                Task.due_date < today,
            )
        ).all()
    )
    explicit_missed_today = list(
        session.exec(
            select(Task).where(
                Task.user_id == user.id,
                Task.due_date == today,
                Task.status == "missed",
            )
        ).all()
    )

    evaluated = past_tasks + explicit_missed_today
    total_evaluated = len(evaluated)
    missed_tasks = [t for t in evaluated if t.status != "completed"]
    missed_count = len(missed_tasks)
    completed_count = total_evaluated - missed_count
    miss_rate = (missed_count / total_evaluated) if total_evaluated > 0 else 0.0

    triggered = force or (total_evaluated > 0 and (miss_rate >= miss_rate_threshold or missed_count >= min_missed_count))
    if not triggered:
        severity = "ok"
        reduction_pct = 0
    elif miss_rate >= 0.55 or missed_count >= 6:
        severity = "severe"
        reduction_pct = 35
    else:
        severity = "moderate"
        reduction_pct = 20

    if force and reduction_pct == 0:
        severity = "moderate"
        reduction_pct = 25

    upcoming_tasks = list(
        session.exec(
            select(Task).where(
                Task.user_id == user.id,
                Task.due_date >= today,
                Task.due_date <= today + timedelta(days=30),
                Task.status == "pending",
            )
        ).all()
    )
    hard_habits = [t for t in upcoming_tasks if t.is_hard_habit]
    soft_tasks = [t for t in upcoming_tasks if not t.is_hard_habit]

    adjusted_preview: list[dict[str, Any]] = []
    saved_minutes_total = 0
    adjusted_count = 0

    if triggered and reduction_pct > 0:
        factor = (100 - reduction_pct) / 100.0
        for t in soft_tasks:
            # Tránh giảm tải lặp lại nhiều lần cùng một nhiệm vụ
            already_reduced = "[Giảm tải" in (t.title or "")
            if already_reduced and not force:
                continue
            old_mins = int(t.estimated_minutes or 30)
            new_mins = max(10, int(round(old_mins * factor / 5.0) * 5))
            old_target = float(t.target_value or 1.0)
            new_target = round(max(0.5, old_target * factor), 1)
            delta_mins = max(0, old_mins - new_mins)

            if not dry_run:
                t.estimated_minutes = new_mins
                t.target_value = new_target
                if "[Giảm tải" not in (t.title or ""):
                    t.title = f"{t.title} [Giảm tải -{reduction_pct}%]"[:250]
                t.incomplete_reason_note = (
                    f"AI tự động giảm {reduction_pct}% khối lượng do miss {missed_count}/{total_evaluated} nhiệm vụ trong {lookback_days} ngày qua."
                )
                session.add(t)

            saved_minutes_total += delta_mins
            adjusted_count += 1
            if len(adjusted_preview) < 8:
                adjusted_preview.append(
                    {
                        "task_id": t.id,
                        "title": t.title,
                        "due_date": str(t.due_date),
                        "before_minutes": old_mins,
                        "after_minutes": new_mins,
                        "before_target": old_target,
                        "after_target": new_target,
                        "unit": t.unit,
                    }
                )

        if not dry_run and adjusted_count > 0:
            session.commit()

    if not triggered:
        summary_msg = (
            f"Nhịp độ 30 ngày qua đang ổn định (lỡ {missed_count}/{total_evaluated} nhiệm vụ · "
            f"{miss_rate * 100:.0f}%). Chưa cần giảm tải."
        )
    elif dry_run:
        summary_msg = (
            f"Phát hiện lỡ {missed_count}/{total_evaluated} nhiệm vụ ({miss_rate * 100:.0f}%) trong {lookback_days} ngày qua. "
            f"AI khuyến nghị tự động giảm {reduction_pct}% khối lượng cho {adjusted_count} nhiệm vụ mềm sắp tới "
            f"(tiết kiệm ~{saved_minutes_total} phút, bảo vệ 100% {len(hard_habits)} Hard Habit)."
        )
    else:
        summary_msg = (
            f"AI đã tự động giảm {reduction_pct}% khối lượng cho {adjusted_count} nhiệm vụ mềm sắp tới "
            f"(tiết kiệm ~{saved_minutes_total} phút) và giữ nguyên 100% {len(hard_habits)} Hard Habit!"
        )

    return {
        "triggered": triggered,
        "dry_run": dry_run,
        "severity": severity,
        "lookback_days": lookback_days,
        "total_evaluated": total_evaluated,
        "completed_count": completed_count,
        "missed_count": missed_count,
        "miss_rate_percent": round(miss_rate * 100, 1),
        "reduction_percent": reduction_pct,
        "adjusted_tasks_count": adjusted_count,
        "protected_hard_habits_count": len(hard_habits),
        "saved_minutes_total": saved_minutes_total,
        "summary_message": summary_msg,
        "adjusted_preview": adjusted_preview,
    }
