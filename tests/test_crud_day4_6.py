import uuid
import json
from datetime import date
import pytest
from sqlmodel import Session

from app.core.db import engine, init_db
from app import crud


@pytest.fixture(name="session", scope="module")
def session_fixture():
    init_db()
    with Session(engine) as session:
        yield session


def test_1_crud_user_and_profile(session: Session):
    """Kiểm thử CRUD User: tạo, tìm theo email, cập nhật profile (rest_days) và xóa."""
    email = f"duy_day4_{uuid.uuid4().hex[:6]}@uet.vnu.edu.vn"
    new_user = crud.user.create(
        session,
        obj_in={
            "email": email,
            "full_name": "Phan Minh Duy",
            "hashed_password": "hashed_password_123",
            "free_hours_per_day": 4.0,
        },
    )
    assert new_user.id is not None

    # Tìm theo email
    found = crud.user.get_by_email(session, email=email)
    assert found is not None
    assert found.id == new_user.id

    # Cập nhật profile qua hàm chuyên biệt
    updated = crud.user.update_profile(
        session,
        db_obj=found,
        full_name="Phan Minh Duy (Updated)",
        free_hours_per_day=5.5,
        rest_days=[0, 6],
    )
    assert updated.full_name == "Phan Minh Duy (Updated)"
    assert updated.free_hours_per_day == 5.5
    assert json.loads(updated.rest_days_json) == [0, 6]

    # Xóa user test
    crud.user.remove(session, id=new_user.id)
    assert crud.user.get(session, new_user.id) is None


def test_2_crud_pillars_and_life_audit(session: Session):
    """Kiểm thử CRUD Pillars (4 trụ cột mặc định + tự tạo) và Life Audit."""
    temp_user = crud.user.create(
        session,
        obj_in={
            "email": f"audit_{uuid.uuid4().hex[:6]}@test.com",
            "full_name": "Audit User",
            "hashed_password": "pwd",
        },
    )
    try:
        # Lấy danh sách pillar của user (gồm 4 mặc định)
        pillars = crud.pillar.get_for_user(session, user_id=temp_user.id)
        assert len(pillars) >= 4

        # Tạo thêm 1 pillar tùy chỉnh
        custom_pillar = crud.pillar.create(
            session,
            obj_in={
                "user_id": temp_user.id,
                "code": "networking",
                "name": "Mạng máy tính & Security",
                "description": "Catalog học tập chuyên ngành",
            },
        )
        assert custom_pillar.id is not None

        # Tạo bản ghi Life Audit
        audit = crud.life_audit.create(
            session,
            obj_in={
                "user_id": temp_user.id,
                "pillar_id": custom_pillar.id,
                "score": 8,
                "current_state": "Đã nắm vững TCP/IP & Wireshark",
                "gap": "Cần đào sâu thêm Web Security",
                "priority_group": "focus",
            },
        )
        assert audit.id is not None

        fetched_audit = crud.life_audit.get_by_user_and_pillar(
            session, user_id=temp_user.id, pillar_id=custom_pillar.id
        )
        assert fetched_audit is not None
        assert fetched_audit.score == 8

        # Dọn dẹp
        crud.life_audit.remove(session, id=audit.id)
        crud.pillar.remove(session, id=custom_pillar.id)
    finally:
        crud.user.remove(session, id=temp_user.id)


def test_3_crud_goals_milestones_tasks(session: Session):
    """Kiểm thử CRUD cây Goal, Milestone và sắp xếp Task ưu tiên Hard Habit."""
    temp_user = crud.user.create(
        session,
        obj_in={
            "email": f"goal_{uuid.uuid4().hex[:6]}@test.com",
            "full_name": "Goal User",
            "hashed_password": "pwd",
        },
    )
    pillars = crud.pillar.get_for_user(session)
    pillar_id = pillars[0].id
    today = date.today()

    try:
        # 1. Tạo Goal
        goal = crud.goal.create(
            session,
            obj_in={
                "user_id": temp_user.id,
                "pillar_id": pillar_id,
                "title": "Hoàn thành đồ án AI Personal Growth",
                "level": "year",
                "goal_type": "project",
                "target_value": 100.0,
                "start_date": today,
                "deadline": today,
            },
        )

        # 2. Tạo Milestone
        ms = crud.milestone.create(
            session,
            obj_in={
                "goal_id": goal.id,
                "title": "Xong Database & CRUD Ngày 4-6",
                "order_index": 1,
                "estimated_hours": 4.0,
                "deadline": today,
            },
        )
        assert len(crud.milestone.get_by_goal(session, goal_id=goal.id)) == 1

        # 3. Tạo 1 Task thường (priority_rank=3) và 1 Task Hard Habit (priority_rank=1)
        t_normal = crud.task.create(
            session,
            obj_in={
                "user_id": temp_user.id,
                "goal_id": goal.id,
                "title": "Đọc thêm tài liệu phụ",
                "due_date": today,
                "is_hard_habit": False,
                "priority_rank": 3,
            },
        )
        t_hard = crud.task.create(
            session,
            obj_in={
                "user_id": temp_user.id,
                "goal_id": goal.id,
                "milestone_id": ms.id,
                "title": "Code CRUD & Alembic (Hard Habit)",
                "due_date": today,
                "is_hard_habit": True,
                "priority_rank": 1,
            },
        )

        # Kiểm tra hàm lấy task trong ngày phải ghim Hard Habit lên đầu
        today_tasks = crud.task.get_by_user_and_date(
            session, user_id=temp_user.id, target_date=today
        )
        assert len(today_tasks) == 2
        assert today_tasks[0].id == t_hard.id
        assert today_tasks[0].is_hard_habit is True

        # Dọn dẹp
        crud.task.remove(session, id=t_normal.id)
        crud.task.remove(session, id=t_hard.id)
        crud.milestone.remove(session, id=ms.id)
        crud.goal.remove(session, id=goal.id)
    finally:
        crud.user.remove(session, id=temp_user.id)


def test_4_crud_evidence_and_notification_dedup(session: Session):
    """Kiểm thử CRUD tra cứu file_hash của Evidence và dedup_key của Notification."""
    temp_user = crud.user.create(
        session,
        obj_in={
            "email": f"ev_{uuid.uuid4().hex[:6]}@test.com",
            "full_name": "Evidence User",
            "hashed_password": "pwd",
        },
    )
    pillars = crud.pillar.get_for_user(session)
    try:
        goal = crud.goal.create(
            session,
            obj_in={
                "user_id": temp_user.id,
                "pillar_id": pillars[0].id,
                "title": "Mục tiêu kiểm thử",
            },
        )
        task = crud.task.create(
            session,
            obj_in={
                "user_id": temp_user.id,
                "goal_id": goal.id,
                "title": "Nộp minh chứng",
            },
        )

        # Tạo Evidence và tra cứu lại bằng hash
        ev = crud.evidence.create(
            session,
            obj_in={
                "user_id": temp_user.id,
                "task_id": task.id,
                "file_path_or_url": "/uploads/test_crud.png",
                "file_hash": "sha256_crud_unique_hash",
                "status": "accepted",
            },
        )
        found_ev = crud.evidence.get_by_hash(
            session,
            user_id=temp_user.id,
            task_id=task.id,
            file_hash="sha256_crud_unique_hash",
        )
        assert found_ev is not None
        assert found_ev.id == ev.id

        # Tạo Notification và tra cứu theo dedup_key
        dedup_key = f"morning_{temp_user.id}_{date.today()}"
        notif = crud.notification.create(
            session,
            obj_in={
                "user_id": temp_user.id,
                "notification_type": "morning_digest",
                "dedup_key": dedup_key,
                "message_text": "Chào buổi sáng!",
            },
        )
        found_notif = crud.notification.get_by_dedup_key(session, dedup_key=dedup_key)
        assert found_notif is not None
        assert found_notif.id == notif.id

        # Dọn dẹp
        crud.notification.remove(session, id=notif.id)
        crud.evidence.remove(session, id=ev.id)
        crud.task.remove(session, id=task.id)
        crud.goal.remove(session, id=goal.id)
    finally:
        crud.user.remove(session, id=temp_user.id)


def test_5_update_can_set_none(session: Session):
    """update() phải cho phép gán NULL (vd: xóa mã liên kết Telegram sau khi liên kết)."""
    user = crud.user.create(
        session,
        obj_in={
            "email": f"none_{uuid.uuid4().hex[:6]}@test.com",
            "full_name": "None User",
            "hashed_password": "pwd",
            "telegram_link_code": "ABC123",
        },
    )
    try:
        user = crud.user.update(
            session, db_obj=user, obj_in={"telegram_link_code": None, "telegram_chat_id": "99"}
        )
        assert user.telegram_link_code is None
        assert user.telegram_chat_id == "99"
    finally:
        crud.user.remove(session, id=user.id)


def test_6_duplicate_pillar_code_rejected(session: Session):
    """Một user không được có 2 trụ cột trùng code."""
    from sqlalchemy.exc import IntegrityError

    user = crud.user.create(
        session,
        obj_in={
            "email": f"dup_{uuid.uuid4().hex[:6]}@test.com",
            "full_name": "Dup User",
            "hashed_password": "pwd",
        },
    )
    try:
        crud.pillar.create(session, obj_in={"user_id": user.id, "code": "dup", "name": "A"})
        with pytest.raises(IntegrityError):
            crud.pillar.create(session, obj_in={"user_id": user.id, "code": "dup", "name": "B"})
        session.rollback()
    finally:
        crud.user.remove(session, id=user.id)


def test_7_delete_user_cascades(session: Session):
    """Xóa user phải xóa luôn goal/task liên quan (ON DELETE CASCADE)."""
    user = crud.user.create(
        session,
        obj_in={
            "email": f"cas_{uuid.uuid4().hex[:6]}@test.com",
            "full_name": "Cascade User",
            "hashed_password": "pwd",
        },
    )
    pillar_id = crud.pillar.get_for_user(session)[0].id
    goal = crud.goal.create(
        session, obj_in={"user_id": user.id, "pillar_id": pillar_id, "title": "G"}
    )
    task = crud.task.create(
        session, obj_in={"user_id": user.id, "goal_id": goal.id, "title": "T"}
    )
    goal_id, task_id = goal.id, task.id
    crud.user.remove(session, id=user.id)
    session.expire_all()
    assert crud.goal.get(session, goal_id) is None
    assert crud.task.get(session, task_id) is None