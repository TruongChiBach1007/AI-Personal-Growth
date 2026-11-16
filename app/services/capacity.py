from datetime import date
from typing import Any
from sqlmodel import Session

from app import crud
from app.models import User


def check_user_capacity(
    session: Session,
    user: User,
    start_date: date,
    end_date: date,
    additional_daily_minutes: int = 0,
) -> dict[str, Any]:
    """
    Kiểm tra tổng thời lượng dự kiến theo ngày/tuần so với quỹ giờ rảnh của người dùng.
    Sử dụng truy vấn tổng hợp SQL từ `crud.task.get_capacity_summary` (tách riêng Hard Habit & Task thường).
    Cảnh báo trước khi xác nhận kế hoạch nếu vượt tải.
    """
    assert user.id is not None, "User phải có id hợp lệ khi kiểm tra Capacity"

    summary = crud.task.get_capacity_summary(
        session=session,
        user_id=user.id,
        start_date=start_date,
        end_date=end_date,
        additional_daily_minutes=additional_daily_minutes,
        user_obj=user,
    )

    return {
        **summary,
        "overloaded_days": summary["overloaded_days"][:7],
        "all_overloaded_days": summary["overloaded_days"],
    }