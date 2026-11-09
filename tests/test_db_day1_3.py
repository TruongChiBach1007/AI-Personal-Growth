import os
import pytest
from datetime import date
from sqlmodel import SQLModel, Session, create_engine, select
from sqlalchemy.exc import IntegrityError

from app.models import (
    User,
    Pillar,
    LifeAudit,
    Goal,
    Milestone,
    Task,
    Progress,
    PlanRevision,
    Evidence,
    Notification,
    Review,
)


@pytest.fixture(name="session")
def session_fixture():
    # Sử dụng database URL cấu hình hoặc mặc định SQLite in-memory cho test
    test_db_url = os.getenv("TEST_DATABASE_URL", "sqlite:///:memory:")
    connect_args = {"check_same_thread": False} if test_db_url.startswith("sqlite") else {}
    engine = create_engine(test_db_url, echo=False, connect_args=connect_args)
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
    SQLModel.metadata.drop_all(engine)


def test_1_verify_all_11_tables_created(session: Session):
    tables = SQLModel.metadata.tables.keys()
    expected_tables = {
        "users",
        "pillars",
        "life_audits",
        "goals",
        "milestones",
        "tasks",
        "progress",
        "plan_revisions",
        "evidence",
        "notifications",
        "reviews",
    }
    assert expected_tables.issubset(tables)


def test_2_seed_4_pillars_and_user_life_audit(session: Session):
    user = User(
        email="test_user@example.com",
        full_name="Duy Tester",
        hashed_password="hashed_pwd_dummy",
    )
    session.add(user)
    session.commit()
    session.refresh(user)

    p1 = Pillar(code="finance", name="Tài chính & Sự nghiệp")
    p2 = Pillar(code="intellect", name="Trí tuệ & Tri thức")
    p3 = Pillar(code="health", name="Sức khỏe")
    p4 = Pillar(code="family", name="Gia đình & Quan hệ")
    session.add_all([p1, p2, p3, p4])
    session.commit()

    audit = LifeAudit(
        user_id=user.id,
        pillar_id=p1.id,
        score=8,
        priority_group="focus",
    )
    session.add(audit)
    session.commit()

    saved_pillars = session.exec(select(Pillar)).all()
    assert len(saved_pillars) == 4
    saved_audit = session.exec(select(LifeAudit).where(LifeAudit.user_id == user.id)).first()
    assert saved_audit is not None
    assert saved_audit.score == 8


def test_3_goal_hierarchy_4_levels_and_tasks(session: Session):
    user = User(email="tree_user@example.com", full_name="User Tree", hashed_password="pwd")
    pillar = Pillar(code="work", name="Công việc")
    session.add_all([user, pillar])
    session.commit()

    # Cây mục tiêu phân cấp: Year -> Month -> Week -> Day
    year_goal = Goal(user_id=user.id, pillar_id=pillar.id, title="Mục tiêu năm", level="year")
    session.add(year_goal)
    session.commit()

    month_goal = Goal(user_id=user.id, pillar_id=pillar.id, parent_id=year_goal.id, title="Mục tiêu tháng", level="month")
    session.add(month_goal)
    session.commit()

    week_goal = Goal(user_id=user.id, pillar_id=pillar.id, parent_id=month_goal.id, title="Mục tiêu tuần", level="week")
    session.add(week_goal)
    session.commit()

    day_goal = Goal(user_id=user.id, pillar_id=pillar.id, parent_id=week_goal.id, title="Mục tiêu ngày", level="day")
    session.add(day_goal)
    session.commit()

    task = Task(user_id=user.id, goal_id=day_goal.id, title="Nhiệm vụ kiểm tra")
    session.add(task)
    session.commit()

    assert day_goal.parent_id == week_goal.id
    assert week_goal.parent_id == month_goal.id
    assert month_goal.parent_id == year_goal.id
    assert task.goal_id == day_goal.id


def test_4_anti_duplicate_evidence_and_notification_dedup(session: Session):
    user = User(email="dedup_user@example.com", full_name="User Dedup", hashed_password="pwd")
    pillar = Pillar(code="study", name="Học tập")
    session.add_all([user, pillar])
    session.commit()

    goal = Goal(user_id=user.id, pillar_id=pillar.id, title="Mục tiêu học tập")
    session.add(goal)
    session.commit()

    task = Task(user_id=user.id, goal_id=goal.id, title="Làm bài tập")
    session.add(task)
    session.commit()

    # Kiểm tra ràng buộc chống nộp trùng file bằng file_hash
    ev1 = Evidence(
        user_id=user.id,
        task_id=task.id,
        file_path_or_url="/uploads/file1.png",
        file_hash="hash_abc123",
    )
    session.add(ev1)
    session.commit()