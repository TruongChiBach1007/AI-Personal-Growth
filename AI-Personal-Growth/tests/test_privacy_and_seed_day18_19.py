import json
from datetime import date, timedelta
from pathlib import Path
import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app import crud
from app.core.db import engine
from app.models import (
    Evidence,
    Goal,
    LifeAudit,
    Milestone,
    Notification,
    Pillar,
    PlanRevision,
    Progress,
    Review,
    Task,
)

SEED_TEST_SQL_PATH = Path(__file__).resolve().parent.parent / "db" / "seed_test.sql"

USER_A_ID = 900101
USER_B_ID = 900102


def _load_seed_test_sql(session: Session) -> None:
    """Đọc và thực thi toàn bộ câu lệnh SQL trong `db/seed_test.sql`."""
    assert SEED_TEST_SQL_PATH.is_file(), f"Không tìm thấy file {SEED_TEST_SQL_PATH}"
    raw_sql = SEED_TEST_SQL_PATH.read_text(encoding="utf-8")

    cleaned_lines = [
        line for line in raw_sql.splitlines() if not line.strip().startswith("--")
    ]
    cleaned_sql = "\n".join(cleaned_lines)

    for statement in cleaned_sql.split(";"):
        stmt = statement.strip()
        if stmt:
            session.execute(text(stmt))
    session.commit()


def test_seed_7_acceptance_scenarios_end_to_end():
    """
    Test 1 (Ngày 18 - 19): Nạp `db/seed_test.sql` trên DB đã chạy migration `head`
    và kiểm chứng đầy đủ cả 7 kịch bản nghiệm thu quan trọng trong `plan_v2`.
    """
    with Session(engine) as session:
        _load_seed_test_sql(session)
        today = date.today()

        # ---------------------------------------------------------------------
        # KỊCH BẢN 1: Đăng ký -> Life Audit -> Cây mục tiêu 4 cấp -> Cộng dồn tiến độ
        # ---------------------------------------------------------------------
        user_a = crud.user.get(session, USER_A_ID)
        assert user_a is not None
        assert user_a.email == "duy.acceptance@uet.vnu.edu.vn"

        audits_a = crud.life_audit.get_by_user(session, USER_A_ID)
        assert len(audits_a) == 4
        assert {a.priority_group for a in audits_a} == {"focus", "maintain", "develop"}

        tree_year = crud.goal.get_goal_tree_cte(session, 901001)
        assert tree_year is not None
        assert tree_year["level"] == "year"
        assert tree_year["is_locked"] is True
        month_node = tree_year["children"][0]
        week_node = month_node["children"][0]
        day_node = week_node["children"][0]
        assert (month_node["level"], week_node["level"], day_node["level"]) == (
            "month",
            "week",
            "day",
        )
        assert len(day_node["tasks"]) == 2

        # Tick hoàn thành nốt task 902002 (50/50 trang) -> Cộng dồn từ lá (901004) lên năm (901001)
        task_part2 = crud.task.get(session, 902002)
        assert task_part2 is not None
        task_part2.status = "completed"
        task_part2.completed_value = 50.0
        session.add(task_part2)
        session.commit()

        rollup = crud.progress.recalculate_and_log_bottom_up(
            session, 901004, task_id=902002, source="web", note="Hoàn thành 100/100 trang ngày"
        )
        assert rollup["goal_901004_day"] == 100.0
        assert rollup["goal_901003_week"] == 100.0
        assert rollup["goal_901002_month"] == 100.0
        assert rollup["goal_901001_year"] == 100.0

        # Trả lại trạng thái pending cho task_part2 để kiểm chứng Kịch bản 3 & 6
        task_part2.status = "pending"
        task_part2.completed_value = 0.0
        session.add(task_part2)
        session.commit()

        # ---------------------------------------------------------------------
        # KỊCH BẢN 2: Sửa mục tiêu đã khóa có lý do -> Lưu lịch sử Plan_Revisions
        # ---------------------------------------------------------------------
        revisions = crud.plan_revision.get_by_goal(session, 901001)
        assert len(revisions) >= 2
        assert revisions[0].version == 2
        assert "36 lên 48" in revisions[0].reason
        prev_snap = json.loads(revisions[0].previous_snapshot_json)
        new_snap = json.loads(revisions[0].new_snapshot_json)
        assert prev_snap["target_value"] == 36.0
        assert new_snap["target_value"] == 48.0

        # ---------------------------------------------------------------------
        # KỊCH BẢN 3: Capacity Planning phát hiện quá tải & bảo vệ Hard Habit
        # ---------------------------------------------------------------------
        cap = crud.task.get_capacity_summary(
            session, user_id=USER_A_ID, start_date=today, end_date=today
        )
        assert cap["is_overloaded"] is True
        assert cap["total_planned_minutes"] == 270  # 60 + 90 (Hard Habit) + 120
        assert cap["total_hard_habit_minutes"] == 90
        assert cap["total_standard_minutes"] == 180
        assert len(cap["recommendations"]) >= 1

        today_dashboard_tasks = crud.task.get_today_tasks_with_lineage(
            session, user_id=USER_A_ID, target_date=today
        )
        assert len(today_dashboard_tasks) >= 3
        assert today_dashboard_tasks[0]["id"] == 902003
        assert today_dashboard_tasks[0]["pinned_top"] is True

        # ---------------------------------------------------------------------
        # KỊCH BẢN 4: AI Vision Evidence (accepted / needs_supplement / appeal / chống trùng hash)
        # ---------------------------------------------------------------------
        accepted_evs = crud.evidence.get_by_user(session, USER_A_ID, status="accepted")
        assert any(e.id == 906001 and e.ai_confidence >= 0.8 for e in accepted_evs)

        appealed_evs = crud.evidence.get_by_user(session, USER_A_ID, appeal_only=True)
        assert any(
            e.id == 906002 and e.status == "needs_supplement" and e.appeal_flag is True
            for e in appealed_evs
        )

        with pytest.raises(IntegrityError):
            session.add(
                Evidence(
                    user_id=USER_A_ID,
                    task_id=902003,
                    evidence_type="image",
                    file_path_or_url="uploads/reused.jpg",
                    file_hash="sha256_duy_valid_ddia_page_50_hash_001",
                    status="accepted",
                )
            )
            session.commit()
        session.rollback()

        # ---------------------------------------------------------------------
        # KỊCH BẢN 5: Liên kết Telegram Bot & Hàng đợi Notifications (dedup + retry 3 lần)
        # ---------------------------------------------------------------------
        tg_user = crud.user.get_by_telegram_chat_id(session, "tg_duy_101")
        assert tg_user is not None and tg_user.id == USER_A_ID

        dup_notif, created = crud.notification.enqueue_if_not_exists(
            session,
            user_id=USER_A_ID,
            notification_type="morning_digest",
            dedup_key=f"morning_digest:{USER_A_ID}:seed_today",
            message_text="Bản tin trùng",
        )
        assert created is False
        assert dup_notif.id == 907001

        retryable_ids = {
            n.id for n in crud.notification.get_retryable_pending(session, max_retries=3)
        }
        assert 907002 in retryable_ids
        assert 907003 not in retryable_ids

        # ---------------------------------------------------------------------
        # KỊCH BẢN 6: Lý do chưa hoàn thành (unwilling/no_time/unable) & Weekly Review
        # ---------------------------------------------------------------------
        metrics = crud.review.get_weekly_review_metrics(
            session,
            user_id=USER_A_ID,
            period_start=today - timedelta(days=6),
            period_end=today,
        )
        assert metrics["reasons_breakdown"] == {
            "no_time": 1,
            "unable": 1,
            "unwilling": 1,
        }
        assert metrics["delayed_milestones_count"] == 1
        assert metrics["delayed_milestones"][0]["milestone_id"] == 903002
        assert metrics["tasks_with_evidence_count"] >= 1

        # ---------------------------------------------------------------------
        # KỊCH BẢN 7: Cô lập dữ liệu hoàn toàn giữa User A và User B
        # ---------------------------------------------------------------------
        goals_a_ids = {g.id for g in crud.goal.get_by_user(session, USER_A_ID)}
        goals_b_ids = {g.id for g in crud.goal.get_by_user(session, USER_B_ID)}
        assert 901020 not in goals_a_ids
        assert goals_b_ids == {901020}

        pillars_for_a = {p.code for p in crud.pillar.get_for_user(session, USER_A_ID)}
        assert "cybersec" in pillars_for_a
        assert "ai_research" not in pillars_for_a


def test_export_and_delete_user_data_privacy_compliance():
    """
    Test 2 (Ngày 18 - 19): Kiểm chứng xuất (Export JSON) và xóa sạch (Delete)
    toàn bộ dữ liệu cá nhân của 1 User (xử lý an toàn khóa tự tham chiếu `goals.parent_id`
    và `ON DELETE RESTRICT` của `goals.pillar_id`), không ảnh hưởng User khác và trụ cột gốc.
    """
    with Session(engine) as session:
        _load_seed_test_sql(session)

        # 1. Kiểm tra Export dữ liệu của User A
        exported = crud.user.export_user_data(session, USER_A_ID)
        assert exported is not None
        assert exported["export_metadata"]["user_id"] == USER_A_ID
        assert exported["user"]["email"] == "duy.acceptance@uet.vnu.edu.vn"
        assert "hashed_password" not in exported["user"]

        assert len(exported["custom_pillars"]) == 1
        assert len(exported["life_audits"]) == 4
        assert len(exported["goals"]) == 6
        assert len(exported["milestones"]) == 2
        assert len(exported["tasks"]) == 8
        assert len(exported["plan_revisions"]) == 2
        assert len(exported["evidence"]) == 2
        assert len(exported["notifications"]) == 3
        assert len(exported["reviews"]) == 1

        exported_json_str = json.dumps(exported, ensure_ascii=False)
        assert "Phan Minh Duy" in exported_json_str

        assert all(g["user_id"] == USER_A_ID for g in exported["goals"])
        assert all(t["user_id"] == USER_A_ID for t in exported["tasks"])

        # 2. Thực hiện xóa sạch toàn bộ dữ liệu của User A
        deleted_summary = crud.user.delete_user_data(session, USER_A_ID)
        assert deleted_summary is not None
        assert deleted_summary["users"] == 1
        assert deleted_summary["custom_pillars"] == 1
        assert deleted_summary["goals"] == 6
        assert deleted_summary["milestones"] == 2
        assert deleted_summary["tasks"] == 8

        # 3. Xác minh User A đã biến mất hoàn toàn trên tất cả 11 bảng
        assert crud.user.get(session, USER_A_ID) is None
        assert crud.user.export_user_data(session, USER_A_ID) is None
        assert session.exec(select(Pillar).where(Pillar.user_id == USER_A_ID)).all() == []
        assert session.exec(select(LifeAudit).where(LifeAudit.user_id == USER_A_ID)).all() == []
        assert session.exec(select(Goal).where(Goal.user_id == USER_A_ID)).all() == []
        assert session.exec(select(Milestone).where(Milestone.goal_id == 901006)).all() == []
        assert session.exec(select(Task).where(Task.user_id == USER_A_ID)).all() == []
        assert session.exec(select(Progress).where(Progress.user_id == USER_A_ID)).all() == []
        assert session.exec(select(PlanRevision).where(PlanRevision.user_id == USER_A_ID)).all() == []
        assert session.exec(select(Evidence).where(Evidence.user_id == USER_A_ID)).all() == []
        assert session.exec(select(Notification).where(Notification.user_id == USER_A_ID)).all() == []
        assert session.exec(select(Review).where(Review.user_id == USER_A_ID)).all() == []

        # 4. Xác minh 4 trụ cột mặc định hệ thống (id 1..4) và dữ liệu của User B còn nguyên vẹn
        system_pillars = session.exec(
            select(Pillar).where(Pillar.user_id == None)  # noqa: E711
        ).all()
        assert len(system_pillars) >= 4

        user_b = crud.user.get(session, USER_B_ID)
        assert user_b is not None
        assert len(crud.goal.get_by_user(session, USER_B_ID)) == 1
        assert len(session.exec(select(Task).where(Task.user_id == USER_B_ID)).all()) == 1