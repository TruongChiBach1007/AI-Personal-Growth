import json
from datetime import date, timedelta
from typing import Any
from sqlmodel import Session, select
from app.models import User, Task

def check_user_capacity(
    session: Session,
    user: User,
    start_date: date,
    end_date: date,
    additional_daily_minutes: int = 0
) -> dict[str, Any]:
    """
    Kiểm tra tổng thời lượng dự kiến theo ngày/tuần so với quỹ giờ rảnh của người dùng.
    Cảnh báo trước khi xác nhận kế hoạch nếu vượt tải.
    """
    rest_days = json.loads(user.rest_days_json or "[6]")
    daily_limit_minutes = int(user.free_hours_per_day * 60)

    tasks = session.exec(
        select(Task).where(
            Task.user_id == user.id,
            Task.due_date >= start_date,
            Task.due_date <= end_date,
            Task.status == "pending"
        )
    ).all()

    minutes_by_day: dict[str, int] = {}
    curr = start_date
    while curr <= end_date:
        d_str = str(curr)
        minutes_by_day[d_str] = additional_daily_minutes if curr.weekday() not in rest_days else 0
        curr += timedelta(days=1)

    for t in tasks:
        d_str = str(t.due_date)
        minutes_by_day[d_str] = minutes_by_day.get(d_str, 0) + t.estimated_minutes

    overloaded_days = []
    for d_str, total_min in minutes_by_day.items():
        d_obj = date.fromisoformat(d_str)
        limit = 0 if d_obj.weekday() in rest_days else daily_limit_minutes
        if total_min > limit:
            overloaded_days.append({
                "date": d_str,
                "planned_minutes": total_min,
                "available_minutes": limit,
                "exceeded_by_minutes": total_min - limit
            })

    is_overloaded = len(overloaded_days) > 0
    recommendations = []
    if is_overloaded:
        recommendations = [
            "Giảm phạm vi (Reduce Scope): Giảm khối lượng mục tiêu ngày khoảng 20-30%.",
            "Đổi thứ tự ưu tiên (Reprioritize): Tạm hoãn các mục tiêu thuộc nhóm 'Phát triển' (Develop), tập trung cho nhóm 'Trọng tâm' (Focus).",
            "Kéo giãn deadline (Extend Deadline): Dời hạn hoàn thành thêm 2-4 tuần để giảm áp lực mỗi ngày."
        ]

    return {
        "is_overloaded": is_overloaded,
        "free_hours_per_day": user.free_hours_per_day,
        "daily_limit_minutes": daily_limit_minutes,
        "overloaded_days_count": len(overloaded_days),
        "overloaded_days": overloaded_days[:7],
        "recommendations": recommendations
    }
