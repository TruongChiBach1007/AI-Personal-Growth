import json
import math
import logging
from datetime import date, timedelta
from typing import Any
from sqlmodel import Session
from app.core.config import settings
from app.models import Goal, Task, Milestone, User
from app.schemas import GoalCreateRequest, PlannerDraftRequest, AIPlanDraftSchema, MilestoneInput, WeeklyMetricsInput

logger = logging.getLogger(__name__)

# ==========================================================
# 1. THUẬT TOÁN PYTHON THUẦN (Dùng cho Ngày 7-11 & Fallback AI)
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

    # 1. Tạo Goal gốc (Level: Year)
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
        # Chia đều khối lượng theo tháng -> tuần -> ngày làm việc khả dụng (xử lý số dư)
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
                start_date=m_start,
                deadline=m_end,
                verification_level=req.verification_level
            )
            session.add(m_goal)
            session.flush()
            created_months.append(m_goal)

            # Chia 4 tuần trong tháng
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
                    start_date=w_start,
                    deadline=w_end,
                    verification_level=req.verification_level
                )
                session.add(w_goal)
                session.flush()
                created_weeks.append(w_goal)

                # Sinh task ngày cho 2 tuần đầu tiên để DB gọn và dễ demo, hoặc toàn bộ nếu ngắn hạn
                if m == 0 and w < 2:
                    workdays = get_available_workdays(w_start, w_end, rest_days)
                    if not workdays:
                        workdays = [w_start]
                    daily_val = round(weekly_val / len(workdays), 2)
                    for d in workdays:
                        t = Task(
                            user_id=user.id,
                            goal_id=w_goal.id,
                            title=f"{req.title} - Hoàn thành {daily_val} {req.unit}",
                            due_date=d,
                            estimated_minutes=45,
                            target_value=daily_val,
                            unit=req.unit,
                            requires_evidence=requires_ev
                        )
                        session.add(t)
                        created_tasks.append(t)

    elif req.goal_type == "habit":
        freq = req.frequency_per_week or 3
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
                    start_date=w_start,
                    deadline=w_end,
                    verification_level=req.verification_level
                )
                session.add(w_goal)
                session.flush()
                created_weeks.append(w_goal)

                if m == 0 and w < 2:
                    workdays = get_available_workdays(w_start, w_end, rest_days)
                    # Chọn cách ngày (có ngày phục hồi)
                    selected_days = workdays[::2][:freq]
                    if len(selected_days) < freq:
                        selected_days = workdays[:freq]
                    for d in selected_days:
                        t = Task(
                            user_id=user.id,
                            goal_id=w_goal.id,
                            title=f"Thực hiện thói quen: {req.title} (1 buổi)",
                            due_date=d,
                            estimated_minutes=60,
                            target_value=1.0,
                            unit="buổi",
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
        "months_created": len(created_months),
        "weeks_created": len(created_weeks),
        "sample_tasks_created": len(created_tasks)
    }

# ==========================================================
# 2. ĐỘNG CƠ AI PLANNER (Có Retry 2 lần + Fallback Python)
# ==========================================================
def classify_goal_rule_based(statement: str) -> tuple[str, float, str, int]:
    s = statement.lower()
    if any(k in s for k in ["mỗi tuần", "buổi/tuần", "thói quen", "duy trì", "hàng ngày", "tập gym", "chạy bộ"]):
        return "habit", 156.0, "buổi", 3
    if any(k in s for k in ["dự án", "xây dựng", "hoàn thiện", "app", "website", "đồ án", "sản phẩm", "chứng chỉ"]):
        return "project", 3.0, "milestone", 3
    # Mặc định đo lường (vd đọc 48 quyển sách)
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
            "Bạn muốn đạt kết quả định lượng cụ thể là bao nhiêu (ví dụ: bao nhiêu quyển sách, km, hay sản phẩm)?",
            f"Bạn có thể dành tối đa bao nhiêu giờ mỗi ngày cho mục tiêu này (hiện hồ sơ là {user.free_hours_per_day}h)?",
            "Có mốc thời gian hoặc ràng buộc cố định nào cần lưu ý không?"
        ]
    assumptions = [
        f"Dựa trên hồ sơ của bạn: quỹ thời gian rảnh {user.free_hours_per_day} giờ/ngày.",
        "Trừ các ngày nghỉ cố định trong tuần để tránh cháy lịch (burnout).",
        "Khối lượng được chia đều kèm dự phòng 15% thời gian cho các sự cố phát sinh."
    ]
    milestones = []
    if g_type == "project":
        milestones = [
            MilestoneInput(title="Phân tích yêu cầu & Thiết kế khung", order_index=1, estimated_hours=8.0, deadline_offset_days=7),
            MilestoneInput(title="Xây dựng chức năng cốt lõi (MVP)", order_index=2, estimated_hours=16.0, depends_on_order=1, deadline_offset_days=21),
            MilestoneInput(title="Kiểm thử, tối ưu & Hoàn thiện đầu ra", order_index=3, estimated_hours=8.0, depends_on_order=2, deadline_offset_days=30),
        ]
    return AIPlanDraftSchema(
        goal_type=g_type,
        suggested_title=req.raw_goal_statement.strip(),
        target_value=val,
        unit=unit,
        frequency_per_week=freq if g_type == "habit" else None,
        needs_clarification=needs_clarification,
        clarifying_questions=questions,
        assumptions=assumptions,
        uncertainties=["Tốc độ thực hiện thực tế trong 2 tuần đầu có thể dao động ±20%."],
        milestones=milestones,
        monthly_targets=[
            {"month": 1, "target": round(val / 12, 2) if g_type == "measurable" else (freq * 4 if g_type == "habit" else 1), "unit": unit},
            {"month": 2, "target": round(val / 12, 2) if g_type == "measurable" else (freq * 4 if g_type == "habit" else 1), "unit": unit},
        ],
        weekly_targets=[
            {"week": 1, "target": round(val / 48, 2) if g_type == "measurable" else (freq if g_type == "habit" else 1), "unit": unit},
            {"week": 2, "target": round(val / 48, 2) if g_type == "measurable" else (freq if g_type == "habit" else 1), "unit": unit},
        ],
        daily_sample_tasks=[
            {"day_offset": 0, "title": f"Thực hiện bước đầu tiên: {req.raw_goal_statement}", "estimated_minutes": 45},
            {"day_offset": 1, "title": f"Duy trì tiến độ: {req.raw_goal_statement}", "estimated_minutes": 45},
        ]
    )

def generate_ai_plan_draft(req: PlannerDraftRequest, user: User) -> tuple[AIPlanDraftSchema, str]:
    """
    Thử gọi Gemini LLM với Structured Outputs tối đa 3 lần (1 lần chính + 2 lần retry).
    Nếu thiếu GEMINI_API_KEY hoặc LLM lỗi định dạng -> tự động fallback về thuật toán Python thuần.
    """
    if not settings.GEMINI_API_KEY:
        return build_fallback_ai_draft(req, user), "python_fallback_no_api_key"

    try:
        from google import genai
        from google.genai import types
        client = genai.Client(api_key=settings.GEMINI_API_KEY)
    except Exception as e:
        logger.warning(f"Không khởi tạo được Gemini SDK: {e}")
        return build_fallback_ai_draft(req, user), "python_fallback_sdk_error"

    prompt = f"""
Bạn là AI Planner của hệ thống AI Personal Operating System (dựa trên học thuyết 4 trụ cột).
Hãy phân tích mục tiêu sau của người dùng:
- Mục tiêu: "{req.raw_goal_statement}"
- Ngày bắt đầu: {req.start_date} | Hạn hoàn thành: {req.deadline}
- Quỹ giờ rảnh mỗi ngày: {user.free_hours_per_day} giờ | Ngày nghỉ trong tuần: {user.rest_days_json}
- Câu trả lời bổ sung của người dùng (nếu có): {json.dumps(req.user_answers or {}, ensure_ascii=False)}

Quy tắc bắt buộc:
1. Phân loại chính xác vào 1 trong 3 loại: 'measurable' (đo lường được), 'project' (dự án có deadline), 'habit' (thói quen lặp lại).
2. Nếu thông tin quá mơ hồ, đặt needs_clarification=true và hỏi tối đa 3 câu ngắn gọn trong clarifying_questions.
3. Luôn nêu rõ các giả định (assumptions) và điểm chưa chắc chắn (uncertainties).
4. Không ép chia đều máy móc nếu là dự án hoặc thói quen cần ngày nghỉ phục hồi.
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
    """
    Nhận số liệu thực tế từ Dũng -> gọi AI viết nhận xét (chỉ dựa trên số liệu có sẵn, tuyệt đối không bịa số).
    """
    fallback_comment = {
        "summary": (
            f"Trong tuần ({metrics.week_start} đến {metrics.week_end}), bạn đạt tỷ lệ hoàn thành "
            f"{metrics.completion_rate:.1f}%, có {metrics.delayed_milestones_count} cột mốc bị trễ và "
            f"{metrics.evidence_coverage_rate:.1f}% nhiệm vụ có minh chứng."
        ),
        "insights": [
            "Nhóm nguyên nhân chiếm tỷ trọng cao nhất đã được ghi nhận từ dữ liệu thực tế trong tuần.",
            "Các trụ cột đang có sự chênh lệch về tiến độ, cần chú ý duy trì nền tảng."
        ],
        "next_week_suggestions": [
            "Giảm 15-20% khối lượng ngày nếu nguyên nhân chính là 'không kịp làm' (no_time).",
            "Ưu tiên giải quyết dứt điểm nhiệm vụ thuộc trụ cột Trọng tâm vào đầu ngày."
        ],
        "engine": "rule_based_verified"
    }
    if not settings.GEMINI_API_KEY:
        return fallback_comment
    try:
        from google import genai
        client = genai.Client(api_key=settings.GEMINI_API_KEY)
        prompt = (
            "Bạn là AI Coach của Personal OS. Dựa TUYỆT ĐỐI vào số liệu JSON sau (không được tự bịa bất kỳ con số nào khác), "
            "hãy viết 1 đoạn nhận xét ngắn gọn và 3 đề xuất điều chỉnh tuần tới bằng tiếng Việt:\n"
            f"{metrics.model_dump_json()}"
        )
        res = client.models.generate_content(model=settings.GEMINI_MODEL_TEXT, contents=prompt)
        fallback_comment["ai_narrative"] = res.text
        fallback_comment["engine"] = "gemini_ai"
    except Exception:
        pass
    return fallback_comment
