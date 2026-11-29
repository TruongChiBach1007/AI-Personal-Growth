import json
import uuid
from datetime import date, timedelta
import pytest
from sqlmodel import Session

from app import crud
from app.core.db import engine
from app.models import User, Pillar, Goal, Task


@pytest.fixture
def db_session():
    """Khởi tạo Session kết nối thẳng vào personal_os_test cho từng bài test."""
    with Session(engine) as session:
        yield session


def _seed_four_level_hierarchy(session: Session):
    """
    Tạo dữ liệu mẫu chuẩn gồm:
    - 1 User + 4 Trụ cột mặc định (CAREER, HEALTH, FINANCE, PERSONAL)
    - Cây mục tiêu 4 cấp: Năm (48 quyển) -> Tháng (4 quyển) -> Tuần (1 quyển) -> Ngày (50 trang)
    - Tasks gắn với Goal Ngày
    """
    unique_suffix = uuid.uuid4().hex[:8]
    u = crud.user.create(
        session,
        obj_in=User(
            email=f"duy_day7_9_{unique_suffix}@personalos.vn",
            full_name="Duy Database Master",
            hashed_password="hashed_pw_123",
        ),
    )

    pillars_data = [
        ("CAREER", "Sự nghiệp & Học tập"),
        ("HEALTH", "Sức khỏe & Thể chất"),
        ("FINANCE", "Tài chính cá nhân"),
        ("PERSONAL", "Phát triển bản thân"),
    ]
    existing_pillars = {p.code: p for p in crud.pillar.get_for_user(session, user_id=None)}
    pillars = {}
    for code, name in pillars_data:
        if code in existing_pillars:
            pillars[code] = existing_pillars[code]
        else:
            pillars[code] = crud.pillar.create(
                session, obj_in=Pillar(user_id=None, code=code, name=name)
            )

    today = date.today()

    # Cấp 1: YEAR
    g_year = crud.goal.create(
        session,
        obj_in=Goal(
            user_id=u.id,
            pillar_id=pillars["CAREER"].id,
            parent_id=None,
            title="Đọc 48 quyển sách chuyên ngành trong năm",
            level="year",
            goal_type="measurable",
            target_value=48.0,
            current_value=0.0,
            unit="quyển",
            start_date=today,
            deadline=today + timedelta(days=365),
        ),
    )

    # Cấp 2: MONTH (2 tháng mẫu để kiểm tra trung bình cộng dồn)
    g_month_1 = crud.goal.create(
        session,
        obj_in=Goal(
            user_id=u.id,
            pillar_id=pillars["CAREER"].id,
            parent_id=g_year.id,
            title="Tháng 1: Đọc 4 quyển",
            level="month",
            goal_type="measurable",
            target_value=4.0,
            current_value=0.0,
            unit="quyển",
            start_date=today,
            deadline=today + timedelta(days=30),
        ),
    )
    g_month_2 = crud.goal.create(
        session,
        obj_in=Goal(
            user_id=u.id,
            pillar_id=pillars["CAREER"].id,
            parent_id=g_year.id,
            title="Tháng 2: Đọc 4 quyển",
            level="month",
            goal_type="measurable",
            target_value=4.0,
            current_value=0.0,
            unit="quyển",
            start_date=today + timedelta(days=31),
            deadline=today + timedelta(days=60),
        ),
    )

    # Cấp 3: WEEK (thuộc Tháng 1)
    g_week_1 = crud.goal.create(
        session,
        obj_in=Goal(
            user_id=u.id,
            pillar_id=pillars["CAREER"].id,
            parent_id=g_month_1.id,
            title="Tuần 1: Đọc xong 1 quyển (100 trang)",
            level="week",
            goal_type="measurable",
            target_value=100.0,
            current_value=0.0,
            unit="trang",
            start_date=today,
            deadline=today + timedelta(days=7),
        ),
    )

    # Cấp 4: DAY (2 ngày thuộc Tuần 1, mỗi ngày 50 trang)
    g_day_1 = crud.goal.create(
        session,
        obj_in=Goal(
            user_id=u.id,
            pillar_id=pillars["CAREER"].id,
            parent_id=g_week_1.id,
            title="Ngày 1: Đọc 50 trang đầu",
            level="day",
            goal_type="measurable",
            target_value=50.0,
            current_value=0.0,
            unit="trang",
            start_date=today,
            deadline=today,
        ),
    )
    g_day_2 = crud.goal.create(
        session,
        obj_in=Goal(
            user_id=u.id,
            pillar_id=pillars["CAREER"].id,
            parent_id=g_week_1.id,
            title="Ngày 2: Đọc 50 trang tiếp theo",
            level="day",
            goal_type="measurable",
            target_value=50.0,
            current_value=0.0,
            unit="trang",
            start_date=today + timedelta(days=1),
            deadline=today + timedelta(days=1),
        ),
    )

    # Tasks gắn với Goal Ngày 1
    t_day1_a = crud.task.create(
        session,
        obj_in=Task(
            user_id=u.id,
            goal_id=g_day_1.id,
            title="Đọc chương 1 (25 trang)",
            due_date=today,
            estimated_minutes=45,
            target_value=25.0,
            completed_value=0.0,
            unit="trang",
            is_hard_habit=False,
            priority_rank=2,
            status="pending",
        ),
    )
    t_day1_b = crud.task.create(
        session,
        obj_in=Task(
            user_id=u.id,
            goal_id=g_day_1.id,
            title="Đọc chương 2 (25 trang)",
            due_date=today,
            estimated_minutes=45,
            target_value=25.0,
            completed_value=0.0,
            unit="trang",
            is_hard_habit=False,
            priority_rank=3,
            status="pending",
        ),
    )

    return {
        "user": u,
        "pillars": pillars,
        "g_year": g_year,
        "g_month_1": g_month_1,
        "g_month_2": g_month_2,
        "g_week_1": g_week_1,
        "g_day_1": g_day_1,
        "g_day_2": g_day_2,
        "tasks_day_1": [t_day1_a, t_day1_b],
    }


def test_recursive_cte_4_level_goal_tree(db_session: Session):
    """
    Kiểm thử 1: Truy vấn đệ quy (Recursive CTE) lấy đúng cây mục tiêu 4 cấp (Năm -> Tháng -> Tuần -> Ngày).
    """
    data = _seed_four_level_hierarchy(db_session)
    g_year = data["g_year"]

    descendant_ids = crud.goal.get_descendant_ids_cte(db_session, g_year.id)
    assert len(descendant_ids) == 6  # 1 năm + 2 tháng + 1 tuần + 2 ngày

    tree = crud.goal.get_goal_tree_cte(db_session, g_year.id)
    assert tree is not None
    assert tree["level"] == "year"
    assert len(tree["children"]) == 2  # 2 tháng

    month_1_node = next(c for c in tree["children"] if c["id"] == data["g_month_1"].id)
    assert month_1_node["level"] == "month"
    assert len(month_1_node["children"]) == 1  # 1 tuần

    week_1_node = month_1_node["children"][0]
    assert week_1_node["level"] == "week"
    assert len(week_1_node["children"]) == 2  # 2 ngày

    day_1_node = next(d for d in week_1_node["children"] if d["id"] == data["g_day_1"].id)
    assert day_1_node["level"] == "day"
    assert len(day_1_node["tasks"]) == 2  # 2 task trong ngày 1


def test_bottom_up_progress_rollup_4_levels(db_session: Session):
    """
    Kiểm thử 2: Cộng dồn tiến độ tự động từ Task -> Goal Ngày -> Goal Tuần -> Goal Tháng -> Goal Năm
    và ghi nhận lịch sử vào bảng `progress`.
    """
    data = _seed_four_level_hierarchy(db_session)
    t1, t2 = data["tasks_day_1"]
    g_day_1 = data["g_day_1"]
    g_week_1 = data["g_week_1"]
    g_month_1 = data["g_month_1"]
    g_year = data["g_year"]

    t1.completed_value = 25.0
    t1.status = "completed"
    t2.completed_value = 25.0
    t2.status = "completed"
    db_session.add_all([t1, t2])
    db_session.commit()

    updated_map = crud.progress.recalculate_and_log_bottom_up(
        db_session,
        leaf_goal_id=g_day_1.id,
        task_id=t2.id,
        source="web",
        note="Hoàn thành đọc sách Ngày 1",
    )

    assert updated_map[f"goal_{g_day_1.id}_day"] == 100.0
    assert updated_map[f"goal_{g_week_1.id}_week"] == 50.0
    assert updated_map[f"goal_{g_month_1.id}_month"] == 50.0
    assert updated_map[f"goal_{g_year.id}_year"] == 25.0

    db_session.refresh(g_day_1)
    db_session.refresh(g_week_1)
    db_session.refresh(g_month_1)
    db_session.refresh(g_year)

    assert g_day_1.status == "completed"
    assert g_day_1.current_value == 50.0
    assert g_week_1.current_value == 50.0
    assert g_month_1.current_value == 2.0
    assert g_year.current_value == 12.0

    day_logs = crud.progress.get_by_goal(db_session, g_day_1.id)
    year_logs = crud.progress.get_by_goal(db_session, g_year.id)
    assert len(day_logs) >= 1
    assert day_logs[0].delta_value == 50.0
    assert len(year_logs) >= 1
    assert year_logs[0].new_value == 12.0


def test_dashboard_queries_and_lineage_breadcrumb(db_session: Session):
    """
    Kiểm thử 3: Truy vấn cho Dashboard (task hôm nay ghim Hard Habit lên đầu,
    truy ngược task -> mục tiêu cha 4 cấp -> trụ cột, và tiến độ theo từng trụ cột).
    """
    data = _seed_four_level_hierarchy(db_session)
    u = data["user"]
    health_pillar = data["pillars"]["HEALTH"]
    today = date.today()

    g_gym = crud.goal.create(
        session=db_session,
        obj_in=Goal(
            user_id=u.id,
            pillar_id=health_pillar.id,
            parent_id=None,
            title="Tập Gym 200 buổi/năm",
            level="year",
            goal_type="habit",
            target_value=200.0,
            current_value=100.0,
            unit="buổi",
            is_hard_habit=True,
            start_date=today,
            deadline=today + timedelta(days=365),
        ),
    )
    crud.task.create(
        session=db_session,
        obj_in=Task(
            user_id=u.id,
            goal_id=g_gym.id,
            title="📌 [HARD HABIT] Tập Gym buổi sáng",
            due_date=today,
            estimated_minutes=60,
            target_value=1.0,
            completed_value=0.0,
            unit="buổi",
            is_hard_habit=True,
            priority_rank=1,
            status="pending",
        ),
    )

    today_items = crud.task.get_today_tasks_with_lineage(
        db_session, user_id=u.id, target_date=today
    )
    assert len(today_items) == 3
    assert today_items[0]["is_hard_habit"] is True
    assert today_items[0]["catalog_id"] == health_pillar.id

    book_task_item = next(item for item in today_items if not item["is_hard_habit"])
    lineage_types = [node["type"] for node in book_task_item["lineage"]]
    assert lineage_types == [
        "pillar",
        "goal_year",
        "goal_month",
        "goal_week",
        "goal_day",
        "task",
    ]

    pillar_summary = crud.goal.get_pillar_progress_summary(
        db_session, user_id=u.id, target_date=today
    )
    assert len(pillar_summary) >= 4
    health_stat = next(p for p in pillar_summary if p["pillar_code"] == "HEALTH")
    assert health_stat["goals_count"] == 1
    assert health_stat["progress_percent"] == 50.0
    assert health_stat["hard_habits_today_count"] == 1


def test_lock_and_record_plan_revisions(db_session: Session):
    """
    Kiểm thử 4: Khóa cây mục tiêu 4 cấp và ghi Plan_Revisions mỗi khi sửa mục tiêu đã khóa.
    """
    data = _seed_four_level_hierarchy(db_session)
    g_year = data["g_year"]
    g_day_1 = data["g_day_1"]

    rev_v1 = crud.plan_revision.lock_goal_tree(
        db_session,
        db_goal=g_year,
        reason="Khởi tạo và khóa kế hoạch năm",
    )
    assert rev_v1.version == 1
    assert rev_v1.previous_snapshot_json == "{}"

    db_session.refresh(g_year)
    db_session.refresh(g_day_1)
    assert g_year.is_locked is True
    assert g_day_1.is_locked is True

    rev_v2 = crud.plan_revision.record_goal_revision(
        db_session,
        db_goal=g_year,
        reason="Giảm chỉ tiêu xuống 36 quyển do lịch thực tập dày",
        new_target_value=36.0,
    )
    assert rev_v2.version == 2
    assert g_year.version == 2
    assert g_year.target_value == 36.0

    prev_snap = json.loads(rev_v2.previous_snapshot_json)
    new_snap = json.loads(rev_v2.new_snapshot_json)
    assert prev_snap["target_value"] == 48.0
    assert new_snap["target_value"] == 36.0

    history = crud.plan_revision.get_by_goal(db_session, g_year.id)
    assert len(history) == 2
    assert [h.version for h in history] == [2, 1]