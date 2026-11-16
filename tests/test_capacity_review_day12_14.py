import json
import uuid
from datetime import date, timedelta
import pytest
from sqlalchemy import inspect
from sqlmodel import Session

from app import crud
from app.core.db import engine
from app.models import Evidence, Goal, Milestone, Pillar, Task, User
from app.schemas import WeeklyMetricsInput
from app.services.capacity import check_user_capacity
from app.services.review import (
    build_weekly_metrics_input,
    generate_and_save_weekly_review,
)
from db.migrations.versions.d4f9a2b7c8e1_v4_capacity_and_weekly_review import (
    V4_REVIEW_INDEXES,
)


@pytest.fixture
def db_session():
    """Khởi tạo Session kết nối thẳng vào personal_os_test cho từng bài test."""
    with Session(engine) as session:
        yield session


def _ensure_default_pillars(session: Session) -> dict[str, Pillar]:
    pillars_data = [
        ("CAREER", "Sự nghiệp & Học tập"),
        ("HEALTH", "Sức khỏe & Thể chất"),
        ("FINANCE", "Tài chính cá nhân"),
        ("PERSONAL", "Phát triển bản thân"),
    ]
    existing = {p.code: p for p in crud.pillar.get_for_user(session, user_id=None)}
    result: dict[str, Pillar] = {}
    for code, name in pillars_data:
        if code in existing:
            result[code] = existing[code]
        else:
            result[code] = crud.pillar.create(
                session, obj_in=Pillar(user_id=None, code=code, name=name)
            )
    return result


def test_v4_migration_columns_and_indexes():
    """
    Kiểm thử 1: Đảm bảo bản migration v4 (Ngày 12 - 14) tạo đầy đủ cột lý do chưa hoàn thành
    trên bảng `tasks` và 3 Composite Indexes phục vụ Weekly Review & Capacity.
    """
    inspector = inspect(engine)
    task_cols = {col["name"] for col in inspector.get_columns("tasks")}
    assert "incomplete_reason_type" in task_cols
    assert "incomplete_reason_note" in task_cols

    for idx_name, table_name, expected_cols in V4_REVIEW_INDEXES:
        indexes = {
            idx["name"]: idx["column_names"] for idx in inspector.get_indexes(table_name)
        }
        assert idx_name in indexes, f"Thiếu index {idx_name} trên bảng {table_name}"
        assert indexes[idx_name] == expected_cols


def test_capacity_planning_workload_and_service_integration(db_session: Session):
    """
    Kiểm thử 2: Truy vấn Capacity Planning và tích hợp trực tiếp với `app/services/capacity.py`
    (tính tổng thời lượng dự kiến theo ngày/tuần, tách Hard Habit, đối chiếu ngày nghỉ).
    """
    suffix = uuid.uuid4().hex[:8]
    u = crud.user.create(
        db_session,
        obj_in=User(
            email=f"cap_day12_{suffix}@personalos.vn",
            full_name="Capacity Test User",
            hashed_password="pw",
            free_hours_per_day=3.0,
            rest_days_json="[6]",
        ),
    )
    pillars = _ensure_default_pillars(db_session)

    today = date.today()
    monday = today - timedelta(days=today.weekday())
    sunday = monday + timedelta(days=6)
    tuesday = monday + timedelta(days=1)

    g = crud.goal.create(
        db_session,
        obj_in=Goal(
            user_id=u.id,
            pillar_id=pillars["CAREER"].id,
            title="Dự án Backend 30 ngày",
            level="week",
            start_date=monday,
            deadline=sunday,
        ),
    )

    # Thứ Hai: 60p Hard Habit + 90p Task thường = 150p (<= 180p: Không quá tải)
    crud.task.create(
        db_session,
        obj_in=Task(
            user_id=u.id,
            goal_id=g.id,
            title="Hard Habit: Đọc tài liệu 60p",
            due_date=monday,
            estimated_minutes=60,
            is_hard_habit=True,
            priority_rank=1,
            status="pending",
        ),
    )
    crud.task.create(
        db_session,
        obj_in=Task(
            user_id=u.id,
            goal_id=g.id,
            title="Code module Auth 90p",
            due_date=monday,
            estimated_minutes=90,
            is_hard_habit=False,
            priority_rank=2,
            status="pending",
        ),
    )
    # Task đã completed không tính vào tải pending
    crud.task.create(
        db_session,
        obj_in=Task(
            user_id=u.id,
            goal_id=g.id,
            title="Task đã xong",
            due_date=monday,
            estimated_minutes=120,
            status="completed",
        ),
    )

    # Thứ Ba: 60p Hard Habit + 150p Task thường = 210p (> 180p: Quá tải 30p)
    crud.task.create(
        db_session,
        obj_in=Task(
            user_id=u.id,
            goal_id=g.id,
            title="Hard Habit: Tập Gym 60p",
            due_date=tuesday,
            estimated_minutes=60,
            is_hard_habit=True,
            priority_rank=1,
            status="pending",
        ),
    )
    crud.task.create(
        db_session,
        obj_in=Task(
            user_id=u.id,
            goal_id=g.id,
            title="Thiết kế Database & Migration 150p",
            due_date=tuesday,
            estimated_minutes=150,
            is_hard_habit=False,
            priority_rank=2,
            status="pending",
        ),
    )

    # Chủ Nhật (Ngày nghỉ, limit = 0): Có 45p task pending -> Quá tải 45p
    crud.task.create(
        db_session,
        obj_in=Task(
            user_id=u.id,
            goal_id=g.id,
            title="Việc phát sinh Chủ nhật",
            due_date=sunday,
            estimated_minutes=45,
            is_hard_habit=False,
            priority_rank=3,
            status="pending",
        ),
    )

    # Gọi qua service `check_user_capacity`
    cap = check_user_capacity(
        db_session,
        user=u,
        start_date=monday,
        end_date=sunday,
    )

    assert cap["is_overloaded"] is True
    assert cap["daily_limit_minutes"] == 180
    assert cap["total_available_minutes"] == 6 * 180
    assert cap["total_planned_minutes"] == 405
    assert cap["total_hard_habit_minutes"] == 120
    assert cap["total_standard_minutes"] == 285
    assert cap["overloaded_days_count"] == 2

    overloaded_map = {d["date"]: d for d in cap["overloaded_days"]}
    assert str(tuesday) in overloaded_map
    assert overloaded_map[str(tuesday)]["exceeded_by_minutes"] == 30
    assert overloaded_map[str(tuesday)]["hard_habit_minutes"] == 60
    assert overloaded_map[str(tuesday)]["standard_minutes"] == 150

    assert str(sunday) in overloaded_map
    assert overloaded_map[str(sunday)]["is_rest_day"] is True
    assert overloaded_map[str(sunday)]["available_minutes"] == 0
    assert overloaded_map[str(sunday)]["exceeded_by_minutes"] == 45

    # Cộng thêm 60p/ngày dự kiến -> Thứ Hai (150 + 60 = 210 > 180) thành ngày quá tải thứ 3
    cap_with_extra = check_user_capacity(
        db_session,
        user=u,
        start_date=monday,
        end_date=sunday,
        additional_daily_minutes=60,
    )
    assert cap_with_extra["overloaded_days_count"] == 3


def test_weekly_review_metrics_and_service_integration(db_session: Session):
    """
    Kiểm thử 3: Tổng hợp số liệu Weekly Review qua cả `crud.review` và `app/services/review.py`
    (tỷ lệ hoàn thành, milestone trễ hạn, tỷ lệ task có bằng chứng, nhóm nguyên nhân
    chưa hoàn thành unwilling/no_time/unable, tiến độ 4 trụ cột).
    """
    suffix = uuid.uuid4().hex[:8]
    u = crud.user.create(
        db_session,
        obj_in=User(
            email=f"review_day12_{suffix}@personalos.vn",
            full_name="Weekly Review User",
            hashed_password="pw",
        ),
    )
    pillars = _ensure_default_pillars(db_session)

    today = date.today()
    week_start = today - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=6)

    g_career = crud.goal.create(
        db_session,
        obj_in=Goal(
            user_id=u.id,
            pillar_id=pillars["CAREER"].id,
            title="Hoàn thành khóa học AI Engineering",
            level="year",
            goal_type="project",
            target_value=100.0,
            current_value=60.0,
            start_date=week_start - timedelta(days=10),
            deadline=week_end + timedelta(days=60),
        ),
    )
    g_health = crud.goal.create(
        db_session,
        obj_in=Goal(
            user_id=u.id,
            pillar_id=pillars["HEALTH"].id,
            title="Chạy bộ 20km mỗi tuần",
            level="week",
            goal_type="habit",
            target_value=20.0,
            current_value=10.0,
            is_hard_habit=True,
            start_date=week_start,
            deadline=week_end,
        ),
    )

    crud.milestone.create(
        db_session,
        obj_in=Milestone(
            goal_id=g_career.id,
            title="Milestone 1: Xong phần Python",
            order_index=1,
            deadline=week_start + timedelta(days=1),
            is_completed=True,
        ),
    )
    ms_delayed = crud.milestone.create(
        db_session,
        obj_in=Milestone(
            goal_id=g_career.id,
            title="Milestone 2: Xong phần FastAPI & SQLModel",
            order_index=2,
            deadline=week_start + timedelta(days=3),
            is_completed=False,
        ),
    )
    crud.milestone.create(
        db_session,
        obj_in=Milestone(
            goal_id=g_career.id,
            title="Milestone 3: Triển khai Docker",
            order_index=3,
            deadline=week_end + timedelta(days=14),
            is_completed=False,
        ),
    )

    t_done_1 = crud.task.create(
        db_session,
        obj_in=Task(
            user_id=u.id,
            goal_id=g_career.id,
            title="Làm bài tập SQL CTE",
            due_date=week_start,
            status="completed",
            completed_value=1.0,
        ),
    )
    crud.task.create(
        db_session,
        obj_in=Task(
            user_id=u.id,
            goal_id=g_health.id,
            title="Chạy bộ 5km sáng Thứ Ba",
            due_date=week_start + timedelta(days=1),
            is_hard_habit=True,
            status="completed",
            completed_value=1.0,
        ),
    )
    t_miss_no_time = crud.task.create(
        db_session,
        obj_in=Task(
            user_id=u.id,
            goal_id=g_career.id,
            title="Viết tài liệu API",
            due_date=week_start + timedelta(days=2),
            status="pending",
        ),
    )
    t_miss_unwilling = crud.task.create(
        db_session,
        obj_in=Task(
            user_id=u.id,
            goal_id=g_health.id,
            title="Chạy bộ 5km sáng Thứ Năm",
            due_date=week_start + timedelta(days=3),
            is_hard_habit=True,
            status="pending",
        ),
    )
    t_miss_unable = crud.task.create(
        db_session,
        obj_in=Task(
            user_id=u.id,
            goal_id=g_career.id,
            title="Chạy benchmark trên server GPU",
            due_date=week_start + timedelta(days=4),
            status="pending",
        ),
    )

    crud.task.record_incomplete_reason(
        db_session,
        task_id=t_miss_no_time.id,
        user_id=u.id,
        reason_type="no_time",
        reason_note="Lịch họp nhóm kéo dài cả tối",
        new_status="delayed",
    )
    crud.task.record_incomplete_reason(
        db_session,
        task_id=t_miss_unwilling.id,
        user_id=u.id,
        reason_type="unwilling",
        reason_note="Mệt, thiếu động lực dậy sớm",
        new_status="missed",
    )
    crud.task.record_incomplete_reason(
        db_session,
        task_id=t_miss_unable.id,
        user_id=u.id,
        reason_type="unable",
        reason_note="Server phòng lab đang bảo trì",
        new_status="delayed",
    )

    crud.evidence.create(
        db_session,
        obj_in=Evidence(
            user_id=u.id,
            task_id=t_done_1.id,
            evidence_type="image",
            file_path_or_url="uploads/sql_cte_result.png",
            file_hash=f"hash_{suffix}",
            ai_confidence=0.92,
            status="accepted",
        ),
    )

    metrics = crud.review.get_weekly_review_metrics(
        db_session,
        user_id=u.id,
        period_start=week_start,
        period_end=week_end,
    )

    assert metrics["total_tasks"] == 5
    assert metrics["completed_tasks"] == 2
    assert metrics["incomplete_tasks"] == 3
    assert metrics["completion_rate"] == 40.0
    assert metrics["delayed_milestones_count"] == 1
    assert metrics["delayed_milestones"][0]["milestone_id"] == ms_delayed.id
    assert metrics["evidence_coverage_rate"] == 50.0
    assert metrics["reasons_breakdown"] == {
        "unwilling": 1,
        "no_time": 1,
        "unable": 1,
    }
    assert metrics["pillar_progress"]["CAREER"] == 33.3
    assert metrics["pillar_progress"]["HEALTH"] == 50.0

    # Kiểm tra hàm service build_weekly_metrics_input trả về đúng WeeklyMetricsInput
    schema_obj: WeeklyMetricsInput = build_weekly_metrics_input(
        db_session,
        user_id=u.id,
        week_start=week_start,
        week_end=week_end,
    )
    assert schema_obj.completion_rate == 40.0
    assert schema_obj.delayed_milestones_count == 1
    assert schema_obj.evidence_coverage_rate == 50.0


def test_upsert_weekly_review_persistence(db_session: Session):
    """
    Kiểm thử 4: Lưu và cập nhật bản ghi Weekly Review vào bảng `reviews` qua `generate_and_save_weekly_review`.
    """
    suffix = uuid.uuid4().hex[:8]
    u = crud.user.create(
        db_session,
        obj_in=User(
            email=f"upsert_rev_{suffix}@personalos.vn",
            full_name="Upsert Review User",
            hashed_password="pw",
        ),
    )
    pillars = _ensure_default_pillars(db_session)
    today = date.today()
    week_start = today - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=6)

    g = crud.goal.create(
        db_session,
        obj_in=Goal(
            user_id=u.id,
            pillar_id=pillars["PERSONAL"].id,
            title="Đọc sách mỗi tuần",
            level="week",
            start_date=week_start,
            deadline=week_end,
        ),
    )
    crud.task.create(
        db_session,
        obj_in=Task(
            user_id=u.id,
            goal_id=g.id,
            title="Đọc 50 trang",
            due_date=week_start,
            status="completed",
            completed_value=1.0,
        ),
    )

    res1 = generate_and_save_weekly_review(
        db_session,
        user_id=u.id,
        week_start=week_start,
        week_end=week_end,
    )
    assert res1["review_id"] is not None
    assert res1["completion_rate"] == 100.0
    assert res1["ai_feedback"] is None

    res2 = generate_and_save_weekly_review(
        db_session,
        user_id=u.id,
        week_start=week_start,
        week_end=week_end,
        ai_feedback="Tuần này bạn duy trì kỷ luật rất tốt (100%).",
    )
    assert res2["review_id"] == res1["review_id"]
    assert res2["ai_feedback"] == "Tuần này bạn duy trì kỷ luật rất tốt (100%)."

    all_reviews = crud.review.get_by_user(db_session, user_id=u.id, review_type="weekly")
    assert len(all_reviews) == 1