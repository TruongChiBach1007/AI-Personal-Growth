import time
from datetime import date, timedelta
from typing import List
import pytest
from sqlalchemy import inspect, text
from sqlmodel import Session

from app import crud
from app.core.db import engine
from app.models import Goal, Pillar, Task, User
from db.backup_restore import (
    build_mysql_restore_cmd,
    build_mysqldump_cmd,
    parse_mysql_url,
)
from db.migrations.versions.c3e8b9a1d4f2_v3_performance_indexes import COMPOSITE_INDEXES


@pytest.fixture
def db_session():
    with Session(engine) as session:
        yield session


def test_v3_composite_indexes_exist():
    """
    Kiểm thử 1: Đảm bảo toàn bộ 7 Composite Indexes của bản migration v3
    được khởi tạo đầy đủ trên MySQL 8.
    """
    inspector = inspect(engine)
    for idx_name, table_name, expected_cols in COMPOSITE_INDEXES:
        indexes = {idx["name"]: idx["column_names"] for idx in inspector.get_indexes(table_name)}
        assert idx_name in indexes, f"Thiếu index {idx_name} trên bảng {table_name}"
        assert indexes[idx_name] == expected_cols


def test_dashboard_performance_and_explain_with_5000_tasks(db_session: Session):
    """
    Kiểm thử 2: Nạp 5.000 tasks trên cây mục tiêu 4 cấp (đa người dùng), kiểm tra EXPLAIN
    chọn đúng Composite Index và thời gian truy vấn Dashboard đạt hiệu năng cao (< 150ms).
    """
    u = crud.user.create(
        db_session,
        obj_in=User(
            email="perf_test_5000@personalos.vn",
            full_name="Perf User 5000",
            hashed_password="pw",
        ),
    )
    other_u = crud.user.create(
        db_session,
        obj_in=User(
            email="perf_other_user@personalos.vn",
            full_name="Other User",
            hashed_password="pw",
        ),
    )
    pillar_obj = crud.pillar.get_for_user(db_session, user_id=None)
    p_id = pillar_obj[0].id if pillar_obj else crud.pillar.create(
        db_session, obj_in=Pillar(user_id=None, code="CAREER", name="Sự nghiệp")
    ).id

    today = date.today()
    g_year = crud.goal.create(
        db_session,
        obj_in=Goal(user_id=u.id, pillar_id=p_id, title="Goal Năm", level="year"),
    )
    g_month = crud.goal.create(
        db_session,
        obj_in=Goal(user_id=u.id, pillar_id=p_id, parent_id=g_year.id, title="Goal Tháng", level="month"),
    )
    g_week = crud.goal.create(
        db_session,
        obj_in=Goal(user_id=u.id, pillar_id=p_id, parent_id=g_month.id, title="Goal Tuần", level="week"),
    )
    g_day = crud.goal.create(
        db_session,
        obj_in=Goal(user_id=u.id, pillar_id=p_id, parent_id=g_week.id, title="Goal Ngày", level="day"),
    )
    other_goal = crud.goal.create(
        db_session,
        obj_in=Goal(user_id=other_u.id, pillar_id=p_id, title="Other Goal", level="day"),
    )

    bulk_tasks: List[Task] = []
    # Tạo 300 tasks của user khác trùng ngày hôm nay để phản ánh đúng môi trường nhiều user
    for i in range(300):
        bulk_tasks.append(
            Task(
                user_id=other_u.id,
                goal_id=other_goal.id,
                title=f"Other Task #{i}",
                due_date=today,
                estimated_minutes=30,
                status="pending",
            )
        )

    # Tạo 5.000 tasks của user chính
    for i in range(5000):
        due = today if i < 25 else today + timedelta(days=(i % 120) + 1)
        is_hard = (i % 5 == 0)
        bulk_tasks.append(
            Task(
                user_id=u.id,
                goal_id=g_day.id,
                title=f"Task Perf #{i}",
                due_date=due,
                estimated_minutes=30,
                target_value=1.0,
                completed_value=0.0,
                is_hard_habit=is_hard,
                priority_rank=1 if is_hard else 2,
                status="pending" if i % 2 == 0 else "completed",
            )
        )
    db_session.bulk_save_objects(bulk_tasks)
    db_session.commit()

    if engine.dialect.name == "mysql":
        db_session.execute(text("ANALYZE TABLE goals, tasks"))
        db_session.commit()

        explain_rows = (
            db_session.execute(
                text(
                    """
                    EXPLAIN SELECT id, title FROM tasks
                    WHERE user_id = :uid AND due_date = :dt
                    ORDER BY is_hard_habit DESC, priority_rank ASC, id ASC
                    """
                ),
                {"uid": u.id, "dt": today},
            )
            .mappings()
            .all()
        )
        possible_keys = explain_rows[0].get("possible_keys") or ""
        chosen_key = explain_rows[0].get("key") or ""
        assert "ix_tasks_user_due_priority" in possible_keys
        assert chosen_key in (
            "ix_tasks_user_due_priority",
            "ix_tasks_user_due_status",
            "ix_tasks_user_due_reason",
        )
        assert int(explain_rows[0].get("rows") or 0) <= 50

    t0 = time.perf_counter()
    today_tasks = crud.task.get_today_tasks_with_lineage(
        db_session, user_id=u.id, target_date=today
    )
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    assert len(today_tasks) == 25
    assert today_tasks[0]["is_hard_habit"] is True
    assert elapsed_ms < 150.0


def test_backup_restore_command_builders():
    """
    Kiểm thử 3: Kiểm tra hàm phân tách DATABASE_URL và tạo câu lệnh mysqldump / mysql.
    """
    sample_url = "mysql+pymysql://posuser:pos_pass_123@localhost:3306/personal_os?charset=utf8mb4"
    info = parse_mysql_url(sample_url)
    assert info["user"] == "posuser"
    assert info["password"] == "pos_pass_123"
    assert info["database"] == "personal_os"
    assert info["port"] == "3306"

    docker_dump_cmd = build_mysqldump_cmd(info, use_docker=True, container_name="personal_os_mysql")
    assert docker_dump_cmd[:3] == ["docker", "exec", "-i"]
    assert "mysqldump" in docker_dump_cmd
    assert "--single-transaction" in docker_dump_cmd
    assert docker_dump_cmd[-1] == "personal_os"

    local_restore_cmd = build_mysql_restore_cmd(info, use_docker=False)
    assert local_restore_cmd[0] == "mysql"
    assert "-hlocalhost" in local_restore_cmd
    assert local_restore_cmd[-1] == "personal_os"