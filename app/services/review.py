from datetime import date, timedelta
from typing import Any, Optional, Tuple
from sqlmodel import Session

from app import crud
from app.models import Review
from app.schemas import WeeklyMetricsInput


def get_current_week_range(reference_date: Optional[date] = None) -> Tuple[date, date]:
    """Lấy ngày đầu tuần (Thứ Hai) và cuối tuần (Chủ Nhật) của tuần hiện tại."""
    ref = reference_date or date.today()
    week_start = ref - timedelta(days=ref.weekday())
    week_end = week_start + timedelta(days=6)
    return week_start, week_end


def calculate_weekly_metrics(
    session: Session,
    user_id: int,
    week_start: Optional[date] = None,
    week_end: Optional[date] = None,
) -> dict[str, Any]:
    """
    Tổng hợp toàn bộ số liệu Weekly Performance Review từ Database thông qua `crud.review`.
    """
    default_start, default_end = get_current_week_range()
    p_start = week_start or default_start
    p_end = week_end or default_end

    return crud.review.get_weekly_review_metrics(
        session=session,
        user_id=user_id,
        period_start=p_start,
        period_end=p_end,
    )


def build_weekly_metrics_input(
    session: Session,
    user_id: int,
    week_start: Optional[date] = None,
    week_end: Optional[date] = None,
) -> WeeklyMetricsInput:
    """
    Trả về đối tượng Pydantic `WeeklyMetricsInput` chuẩn xác để Bách truyền thẳng vào LLM viết nhận xét.
    """
    metrics = calculate_weekly_metrics(
        session=session,
        user_id=user_id,
        week_start=week_start,
        week_end=week_end,
    )
    return WeeklyMetricsInput(**metrics)


def generate_and_save_weekly_review(
    session: Session,
    user_id: int,
    week_start: Optional[date] = None,
    week_end: Optional[date] = None,
    ai_feedback: Optional[str] = None,
) -> dict[str, Any]:
    """
    Tính toán số liệu Weekly Review, lưu/cập nhật vào bảng `reviews` (chống trùng lặp theo kỳ)
    và trả về trọn bộ dữ liệu cho Web/Telegram Bot.
    """
    default_start, default_end = get_current_week_range()
    p_start = week_start or default_start
    p_end = week_end or default_end

    metrics = crud.review.get_weekly_review_metrics(
        session=session,
        user_id=user_id,
        period_start=p_start,
        period_end=p_end,
    )
    review_obj: Review = crud.review.upsert_weekly_review(
        session=session,
        user_id=user_id,
        period_start=p_start,
        period_end=p_end,
        ai_feedback=ai_feedback,
        review_type="weekly",
    )

    return {
        "review_id": review_obj.id,
        "user_id": user_id,
        "review_type": review_obj.review_type,
        "period_start": str(review_obj.period_start),
        "period_end": str(review_obj.period_end),
        "completion_rate": review_obj.completion_rate,
        "evidence_rate": review_obj.evidence_rate,
        "ai_feedback": review_obj.ai_feedback,
        "metrics": metrics,
    }