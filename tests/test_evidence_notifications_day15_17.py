import uuid
from datetime import date, timedelta
import pytest
import sqlalchemy as sa
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app import crud
from app.core.db import engine
from app.models import Evidence, Goal, Pillar, Task, User


def _create_isolated_user_and_two_tasks(session: Session):
    """Helper tạo User, Goal và 2 Task độc lập phục vụ kiểm thử Ngày 15 - 17."""
    suffix = uuid.uuid4().hex[:8]
    user = crud.user.create(
        session,
        obj_in=User(
            email=f"duy_day15_17_{suffix}@example.com",
            full_name="Duy Test Day 15-17",
            hashed_password="hashed_pw_test",
            telegram_chat_id=f"tg_{suffix}",
        ),
    )
    pillar = session.exec(select(Pillar)).first()
    if not pillar:
        pillar = crud.pillar.create(
            session,
            obj_in=Pillar(code=f"CAREER_{suffix}", name="Sự nghiệp"),
        )

    goal = crud.goal.create(
        session,
        obj_in=Goal(
            user_id=user.id,
            pillar_id=pillar.id,
            title="Đọc 12 cuốn sách chuyên ngành",
            level="week",
            goal_type="measurable",
            target_value=100.0,
            current_value=0.0,
            unit="trang",
            start_date=date.today(),
            deadline=date.today() + timedelta(days=7),
        ),
    )
    task1 = crud.task.create(
        session,
        obj_in=Task(
            user_id=user.id,
            goal_id=goal.id,
            title="Đọc 50 trang phần 1",
            due_date=date.today(),
            target_value=50.0,
            completed_value=0.0,
            unit="trang",
            requires_evidence=True,
        ),
    )
    task2 = crud.task.create(
        session,
        obj_in=Task(
            user_id=user.id,
            goal_id=goal.id,
            title="Đọc 50 trang phần 2",
            due_date=date.today() + timedelta(days=1),
            target_value=50.0,
            completed_value=0.0,
            unit="trang",
            requires_evidence=True,
        ),
    )
    return user, goal, task1, task2


def test_v5_migration_constraints_and_indexes():
    """
    Test 1: Xác minh Migration v5 đã tạo đầy đủ UniqueConstraint chống trùng ảnh cấp User
    (`uq_evidence_user_hash`) và các Composite Indexes cho `evidence` & `notifications`.
    """
    inspector = sa.inspect(engine)

    ev_indexes = {idx["name"] for idx in inspector.get_indexes("evidence")}
    ev_uqs = {uc["name"] for uc in inspector.get_unique_constraints("evidence")} | ev_indexes
    assert "uq_evidence_user_hash" in ev_uqs
    assert "ix_evidence_user_status" in ev_indexes

    notif_indexes = {idx["name"] for idx in inspector.get_indexes("notifications")}
    assert "ix_notifications_status_scheduled" in notif_indexes
    assert "ix_notifications_user_type_created" in notif_indexes


def test_user_wide_evidence_anti_duplicate_across_different_tasks():
    """
    Test 2: Kiểm chứng 1 User KHÔNG THỂ dùng lại cùng 1 bức ảnh (cùng `file_hash`)
    cho 2 Task khác nhau (chống fake tiến độ cả ở tầng CRUD lẫn tầng MySQL UniqueConstraint).
    """
    with Session(engine) as session:
        user, _, task1, task2 = _create_isolated_user_and_two_tasks(session)
        shared_hash = f"sha256_{uuid.uuid4().hex}"

        ev1 = crud.evidence.create_evidence_record(
            session,
            user_id=user.id,
            task_id=task1.id,
            evidence_type="image",
            file_path_or_url="gym_day1.jpg",
            file_hash=shared_hash,
            ai_extracted={"pages": 50},
            ai_confidence=0.92,
            status="accepted",
        )
        assert ev1.id is not None

        # Kiểm tra qua hàm CRUD get_by_user_and_hash phát hiện ngay ảnh đã dùng ở task1
        dup_check = crud.evidence.get_by_user_and_hash(session, user.id, shared_hash)
        assert dup_check is not None
        assert dup_check.id == ev1.id
        assert dup_check.task_id == task1.id

        # Cố tình chèn trực tiếp xuống DB cho task2 với cùng file_hash của user đó -> MySQL chặn ngay
        with pytest.raises(IntegrityError):
            session.add(
                Evidence(
                    user_id=user.id,
                    task_id=task2.id,
                    evidence_type="image",
                    file_path_or_url="gym_day2_reused.jpg",
                    file_hash=shared_hash,
                    status="accepted",
                )
            )
            session.commit()
        session.rollback()


def test_evidence_appeal_workflow_and_progress_audit_log():
    """
    Test 3: Kiểm chứng luồng trạng thái bằng chứng (needs_supplement -> appeal -> accepted)
    và ghi nhận nhật ký bảng `progress` có đầy đủ `task_id` và `source='ai_vision'`.
    """
    from app.services.progress import recalculate_goal_tree_progress

    with Session(engine) as session:
        user, goal, task1, _ = _create_isolated_user_and_two_tasks(session)

        # Ban đầu nộp ảnh hơi mờ -> needs_supplement
        ev = crud.evidence.create_evidence_record(
            session,
            user_id=user.id,
            task_id=task1.id,
            evidence_type="image",
            file_path_or_url="blurry_page.jpg",
            file_hash=f"sha256_{uuid.uuid4().hex}",
            ai_extracted={"warning": "blurry"},
            ai_confidence=0.35,
            status="needs_supplement",
        )
        assert ev.status == "needs_supplement"
        assert ev.appeal_flag is False

        # Người dùng khiếu nại / bổ sung giải trình -> chuyển sang accepted
        appealed = crud.evidence.submit_appeal(
            session,
            evidence_id=ev.id,
            user_id=user.id,
            appeal_note="Ảnh chụp ban đêm hơi tối nhưng đủ 50 trang sách",
            new_status="accepted",
        )
        assert appealed is not None
        assert appealed.appeal_flag is True
        assert appealed.status == "accepted"

        # Cập nhật task và gọi recalculate_goal_tree_progress với source='ai_vision'
        task1.status = "completed"
        task1.completed_value = 50.0
        session.add(task1)
        session.commit()

        updated = recalculate_goal_tree_progress(
            session,
            goal.id,
            task_id=task1.id,
            source="ai_vision",
            note=f"Appeal evidence #{appealed.id} accepted",
        )
        assert updated[f"goal_{goal.id}_{goal.level}"] == 50.0

        # Kiểm tra bảng progress đã lưu đúng task_id và source='ai_vision'
        logs = crud.progress.get_by_goal(session, goal.id)
        assert len(logs) >= 1
        assert logs[0].task_id == task1.id
        assert logs[0].source == "ai_vision"
        assert logs[0].delta_value == 50.0


def test_notification_dedup_and_retry_state_machine():
    """
    Test 4: Kiểm chứng chống gửi trùng bằng `dedup_key` và vòng đời thử lại 3 lần
    (`pending` -> lỗi lần 1, 2 vẫn `pending` -> lỗi lần 3 chuyển sang `failed`).
    """
    with Session(engine) as session:
        user, _, _, _ = _create_isolated_user_and_two_tasks(session)
        dedup_key = f"morning_digest:{user.id}:{uuid.uuid4().hex[:8]}"

        # Lần 1: tạo mới thành công
        notif1, created1 = crud.notification.enqueue_if_not_exists(
            session,
            user_id=user.id,
            notification_type="morning_digest",
            dedup_key=dedup_key,
            message_text="Nhắc việc buổi sáng",
        )
        assert created1 is True
        assert notif1.status == "pending"
        assert notif1.retry_count == 0

        # Lần 2: cùng dedup_key -> không tạo mới, trả về đúng bản ghi cũ
        notif2, created2 = crud.notification.enqueue_if_not_exists(
            session,
            user_id=user.id,
            notification_type="morning_digest",
            dedup_key=dedup_key,
            message_text="Tin nhắn bị gọi lặp",
        )
        assert created2 is False
        assert notif2.id == notif1.id

        # Giả lập lỗi lần 1 & lần 2 -> vẫn nằm trong danh sách retryable (status == 'pending')
        after_err1 = crud.notification.record_failed_attempt(
            session, notif1.id, "Timeout lần 1", max_retries=3
        )
        assert after_err1.retry_count == 1
        assert after_err1.status == "pending"

        after_err2 = crud.notification.record_failed_attempt(
            session, notif1.id, "Timeout lần 2", max_retries=3
        )
        assert after_err2.retry_count == 2
        assert after_err2.status == "pending"

        retryable_ids = {
            n.id for n in crud.notification.get_retryable_pending(session, max_retries=3)
        }
        assert notif1.id in retryable_ids

        # Giả lập lỗi lần 3 -> chạm ngưỡng max_retries=3, chuyển sang 'failed' và rút khỏi hàng đợi
        after_err3 = crud.notification.record_failed_attempt(
            session, notif1.id, "Timeout lần 3", max_retries=3
        )
        assert after_err3.retry_count == 3
        assert after_err3.status == "failed"
        assert after_err3.last_error == "Timeout lần 3"

        retryable_ids_after = {
            n.id for n in crud.notification.get_retryable_pending(session, max_retries=3)
        }
        assert notif1.id not in retryable_ids_after

        # Kiểm tra đánh dấu gửi thành công cho 1 thông báo khác
        notif_ok, _ = crud.notification.enqueue_if_not_exists(
            session,
            user_id=user.id,
            notification_type="evening_summary",
            dedup_key=f"evening_summary:{user.id}:{uuid.uuid4().hex[:8]}",
            message_text="Tổng kết cuối ngày",
        )
        sent = crud.notification.mark_sent(session, notif_ok.id)
        assert sent.status == "sent"
        assert sent.sent_at is not None
        assert sent.last_error is None