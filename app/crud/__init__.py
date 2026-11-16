import json
from datetime import date
from typing import Any, Dict, List, Optional
from sqlalchemy import text
from sqlmodel import Session, select

from app.crud.base import CRUDBase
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
    utc_now,
)


class CRUDUser(CRUDBase[User]):
    def get_by_email(self, session: Session, email: str) -> Optional[User]:
        statement = select(User).where(User.email == email)
        return session.exec(statement).first()

    def get_by_telegram_chat_id(self, session: Session, chat_id: str) -> Optional[User]:
        statement = select(User).where(User.telegram_chat_id == chat_id)
        return session.exec(statement).first()

    def get_by_telegram_link_code(self, session: Session, code: str) -> Optional[User]:
        statement = select(User).where(User.telegram_link_code == code)
        return session.exec(statement).first()

    def update_profile(
        self,
        session: Session,
        *,
        db_obj: User,
        full_name: Optional[str] = None,
        timezone: Optional[str] = None,
        free_hours_per_day: Optional[float] = None,
        rest_days: Optional[List[int]] = None,
    ) -> User:
        update_data: Dict[str, Any] = {}
        if full_name is not None:
            update_data["full_name"] = full_name
        if timezone is not None:
            update_data["timezone"] = timezone
        if free_hours_per_day is not None:
            update_data["free_hours_per_day"] = free_hours_per_day
        if rest_days is not None:
            update_data["rest_days_json"] = json.dumps(rest_days)
        return self.update(session, db_obj=db_obj, obj_in=update_data)


class CRUDPillar(CRUDBase[Pillar]):
    def get_for_user(self, session: Session, user_id: Optional[int] = None) -> List[Pillar]:
        statement = select(Pillar).where(
            (Pillar.user_id == None) | (Pillar.user_id == user_id)  # noqa: E711
        )
        return list(session.exec(statement).all())


class CRUDLifeAudit(CRUDBase[LifeAudit]):
    def get_by_user(self, session: Session, user_id: int) -> List[LifeAudit]:
        statement = select(LifeAudit).where(LifeAudit.user_id == user_id)
        return list(session.exec(statement).all())

    def get_by_user_and_pillar(
        self, session: Session, user_id: int, pillar_id: int
    ) -> Optional[LifeAudit]:
        statement = (
            select(LifeAudit)
            .where(LifeAudit.user_id == user_id)
            .where(LifeAudit.pillar_id == pillar_id)
            .order_by(LifeAudit.created_at.desc(), LifeAudit.id.desc())
        )
        return session.exec(statement).first()


class CRUDGoal(CRUDBase[Goal]):
    def get_by_user(
        self,
        session: Session,
        user_id: int,
        level: Optional[str] = None,
        parent_id: Optional[int] = None,
    ) -> List[Goal]:
        statement = select(Goal).where(Goal.user_id == user_id)
        if level is not None:
            statement = statement.where(Goal.level == level)
        if parent_id is not None:
            statement = statement.where(Goal.parent_id == parent_id)
        return list(session.exec(statement).all())

    # -------------------------------------------------------------------------
    # NGÀY 7 - 9: TRUY VẤN ĐỆ QUY (RECURSIVE CTE) CÂY MỤC TIÊU 4 TẦNG
    # -------------------------------------------------------------------------
    def get_descendant_ids_cte(self, session: Session, root_goal_id: int) -> List[int]:
        """
        Dùng Recursive CTE lấy toàn bộ ID của cây mục tiêu từ gốc xuống lá (Năm -> Tháng -> Tuần -> Ngày).
        """
        cte_sql = text("""
            WITH RECURSIVE goal_cte (id, parent_id, depth) AS (
                SELECT id, parent_id, 0 AS depth
                FROM goals
                WHERE id = :root_id
                UNION ALL
                SELECT g.id, g.parent_id, cte.depth + 1
                FROM goals g
                INNER JOIN goal_cte cte ON g.parent_id = cte.id
                WHERE cte.depth < 10
            )
            SELECT id FROM goal_cte ORDER BY depth ASC, id ASC
        """)
        rows = session.execute(cte_sql, {"root_id": root_goal_id}).fetchall()
        return [int(r[0]) for r in rows]

    def get_ancestor_chain_cte(self, session: Session, leaf_goal_id: int) -> List[Goal]:
        """
        Dùng Recursive CTE truy ngược từ Goal hiện tại lên Goal gốc (Ngày -> Tuần -> Tháng -> Năm).
        Trả về danh sách Goal theo thứ tự từ dưới lên (depth tăng dần: lá -> gốc).
        """
        cte_sql = text("""
            WITH RECURSIVE ancestor_cte (id, parent_id, depth) AS (
                SELECT id, parent_id, 0 AS depth
                FROM goals
                WHERE id = :leaf_id
                UNION ALL
                SELECT g.id, g.parent_id, cte.depth + 1
                FROM goals g
                INNER JOIN ancestor_cte cte ON g.id = cte.parent_id
                WHERE cte.depth < 10
            )
            SELECT id FROM ancestor_cte ORDER BY depth ASC
        """)
        rows = session.execute(cte_sql, {"leaf_id": leaf_goal_id}).fetchall()
        ordered_ids = [int(r[0]) for r in rows]
        if not ordered_ids:
            return []

        goals = session.exec(select(Goal).where(Goal.id.in_(ordered_ids))).all()
        goal_map = {g.id: g for g in goals}
        return [goal_map[gid] for gid in ordered_ids if gid in goal_map]

    def get_goal_tree_cte(
        self, session: Session, root_goal_id: int
    ) -> Optional[Dict[str, Any]]:
        """
        Lấy trọn vẹn cây mục tiêu đa cấp (Năm -> Tháng -> Tuần -> Ngày) + Tasks
        bằng Recursive CTE chỉ với 2 câu truy vấn thay vì đệ quy N+1.
        """
        cte_sql = text("""
            WITH RECURSIVE goal_cte (id, parent_id, depth) AS (
                SELECT id, parent_id, 0 AS depth
                FROM goals
                WHERE id = :root_id
                UNION ALL
                SELECT g.id, g.parent_id, cte.depth + 1
                FROM goals g
                INNER JOIN goal_cte cte ON g.parent_id = cte.id
                WHERE cte.depth < 10
            )
            SELECT g.id, g.parent_id, g.title, g.level, g.goal_type,
                   g.target_value, g.current_value, g.unit,
                   g.is_locked, g.version, g.deadline, cte.depth
            FROM goal_cte cte
            INNER JOIN goals g ON g.id = cte.id
            ORDER BY cte.depth ASC, g.id ASC
        """)
        goal_rows = session.execute(cte_sql, {"root_id": root_goal_id}).mappings().all()
        if not goal_rows:
            return None

        goal_ids = [int(r["id"]) for r in goal_rows]
        tasks = session.exec(
            select(Task).where(Task.goal_id.in_(goal_ids)).order_by(Task.due_date.asc(), Task.id.asc())
        ).all()

        tasks_by_goal: Dict[int, List[Dict[str, Any]]] = {}
        for t in tasks:
            tasks_by_goal.setdefault(t.goal_id, []).append(
                {
                    "id": t.id,
                    "title": t.title,
                    "due_date": str(t.due_date),
                    "status": t.status,
                    "target_value": t.target_value,
                    "completed_value": t.completed_value,
                    "unit": t.unit,
                }
            )

        node_map: Dict[int, Dict[str, Any]] = {}
        for r in goal_rows:
            gid = int(r["id"])
            t_val = float(r["target_value"] or 0.0)
            c_val = float(r["current_value"] or 0.0)
            pct = round((c_val / t_val) * 100.0, 1) if t_val > 0 else 0.0
            node_map[gid] = {
                "id": gid,
                "title": r["title"],
                "level": r["level"],
                "goal_type": r["goal_type"],
                "target_value": t_val,
                "current_value": c_val,
                "unit": r["unit"],
                "progress_percent": min(100.0, pct),
                "is_locked": bool(r["is_locked"]),
                "version": int(r["version"]),
                "deadline": str(r["deadline"]),
                "children": [],
                "tasks": tasks_by_goal.get(gid, []),
            }

        root_node: Optional[Dict[str, Any]] = None
        for r in goal_rows:
            gid = int(r["id"])
            pid = int(r["parent_id"]) if r["parent_id"] is not None else None
            if gid == root_goal_id:
                root_node = node_map[gid]
            elif pid in node_map:
                node_map[pid]["children"].append(node_map[gid])

        return root_node

    def get_all_user_goal_trees_cte(
        self, session: Session, user_id: int
    ) -> List[Dict[str, Any]]:
        """
        Lấy toàn bộ rừng cây mục tiêu của một user bằng Recursive CTE.
        """
        root_goals = session.exec(
            select(Goal)
            .where(Goal.user_id == user_id, Goal.parent_id == None)  # noqa: E711
            .order_by(Goal.id.asc())
        ).all()
        trees: List[Dict[str, Any]] = []
        for rg in root_goals:
            if rg.id is not None:
                tree = self.get_goal_tree_cte(session, rg.id)
                if tree:
                    trees.append(tree)
        return trees

    def get_pillar_progress_summary(
        self, session: Session, user_id: int, target_date: Optional[date] = None
    ) -> List[Dict[str, Any]]:
        """
        Truy vấn tổng hợp tiến độ theo từng Trụ cột (Pillars) phục vụ Dashboard.
        """
        target_d = target_date or date.today()
        pillars = session.exec(
            select(Pillar)
            .where((Pillar.user_id == None) | (Pillar.user_id == user_id))  # noqa: E711
            .order_by(Pillar.id.asc())
        ).all()

        root_goals = session.exec(
            select(Goal).where(
                Goal.user_id == user_id,
                Goal.parent_id == None,  # noqa: E711
            )
        ).all()

        goals_by_pillar: Dict[int, List[Goal]] = {}
        for g in root_goals:
            goals_by_pillar.setdefault(g.pillar_id, []).append(g)

        # Lấy tất cả goal của user để map nhanh task_id -> pillar_id
        all_user_goals = session.exec(
            select(Goal).where(Goal.user_id == user_id)
        ).all()
        goal_to_pillar = {g.id: g.pillar_id for g in all_user_goals if g.id is not None}

        today_tasks = session.exec(
            select(Task).where(Task.user_id == user_id, Task.due_date == target_d)
        ).all()

        hard_habits_count_by_pillar: Dict[int, int] = {}
        for t in today_tasks:
            if t.is_hard_habit:
                p_id = goal_to_pillar.get(t.goal_id, 1)
                hard_habits_count_by_pillar[p_id] = hard_habits_count_by_pillar.get(p_id, 0) + 1

        summary: List[Dict[str, Any]] = []
        for p in pillars:
            if p.id is None:
                continue
            p_goals = goals_by_pillar.get(p.id, [])
            if p_goals:
                pcts = [
                    min(100.0, (g.current_value / g.target_value) * 100.0)
                    if g.target_value > 0
                    else 0.0
                    for g in p_goals
                ]
                avg_pct = round(sum(pcts) / len(pcts), 1)
            else:
                avg_pct = 0.0

            summary.append(
                {
                    "pillar_id": p.id,
                    "pillar_code": p.code,
                    "pillar_name": p.name,
                    "goals_count": len(p_goals),
                    "progress_percent": avg_pct,
                    "hard_habits_today_count": hard_habits_count_by_pillar.get(p.id, 0),
                }
            )
        return summary


class CRUDMilestone(CRUDBase[Milestone]):
    def get_by_goal(self, session: Session, goal_id: int) -> List[Milestone]:
        statement = (
            select(Milestone)
            .where(Milestone.goal_id == goal_id)
            .order_by(Milestone.order_index.asc())
        )
        return list(session.exec(statement).all())


class CRUDTask(CRUDBase[Task]):
    def get_by_user_and_date(
        self, session: Session, user_id: int, target_date: date
    ) -> List[Task]:
        statement = (
            select(Task)
            .where(Task.user_id == user_id)
            .where(Task.due_date == target_date)
            .order_by(Task.is_hard_habit.desc(), Task.priority_rank.asc(), Task.id.asc())
        )
        return list(session.exec(statement).all())

    def get_by_goal(self, session: Session, goal_id: int) -> List[Task]:
        statement = select(Task).where(Task.goal_id == goal_id)
        return list(session.exec(statement).all())

    def build_lineage_breadcrumb(
        self,
        session: Session,
        task_obj: Task,
        goals_cache: Optional[Dict[int, Goal]] = None,
        pillars_cache: Optional[Dict[int, Pillar]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Truy ngược nguồn gốc từ Task -> (Goal Ngày) -> Goal Tuần -> Goal Tháng -> Goal Năm -> Trụ cột.
        Nếu truyền sẵn goals_cache và pillars_cache thì tốn 0 câu query phụ.
        """
        chain: List[Dict[str, Any]] = [
            {
                "type": "task",
                "id": task_obj.id,
                "title": task_obj.title,
                "status": task_obj.status,
            }
        ]
        curr_goal_id: Optional[int] = task_obj.goal_id
        pillar_id: Optional[int] = None
        visited: set[int] = set()

        while curr_goal_id is not None and curr_goal_id not in visited:
            visited.add(curr_goal_id)
            g = (
                goals_cache.get(curr_goal_id)
                if goals_cache is not None
                else session.get(Goal, curr_goal_id)
            )
            if not g:
                break
            pct = (
                round((g.current_value / g.target_value) * 100.0, 1)
                if g.target_value > 0
                else 0.0
            )
            chain.append(
                {
                    "type": f"goal_{g.level}",
                    "id": g.id,
                    "title": g.title,
                    "progress_percent": min(100.0, pct),
                }
            )
            pillar_id = g.pillar_id
            curr_goal_id = g.parent_id

        if pillar_id is not None:
            p = (
                pillars_cache.get(pillar_id)
                if pillars_cache is not None
                else session.get(Pillar, pillar_id)
            )
            if p:
                chain.append(
                    {
                        "type": "pillar",
                        "id": p.id,
                        "title": p.name,
                        "code": p.code,
                    }
                )

        chain.reverse()
        return chain

    def get_today_tasks_with_lineage(
        self,
        session: Session,
        user_id: int,
        target_date: date,
        catalog_id: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """
        Lấy danh sách Task hôm nay cho Dashboard kèm breadcrumb truy ngược mà không bị N+1 queries.
        """
        tasks = self.get_by_user_and_date(session, user_id=user_id, target_date=target_date)
        if not tasks:
            return []

        user_goals = session.exec(select(Goal).where(Goal.user_id == user_id)).all()
        goals_cache = {g.id: g for g in user_goals if g.id is not None}

        user_pillars = session.exec(
            select(Pillar).where((Pillar.user_id == None) | (Pillar.user_id == user_id))  # noqa: E711
        ).all()
        pillars_cache = {p.id: p for p in user_pillars if p.id is not None}

        results: List[Dict[str, Any]] = []
        for t in tasks:
            breadcrumb = self.build_lineage_breadcrumb(
                session, t, goals_cache=goals_cache, pillars_cache=pillars_cache
            )
            pillar_node = next((b for b in breadcrumb if b.get("type") == "pillar"), None)
            cat_id = pillar_node["id"] if pillar_node else 1
            if catalog_id is not None and cat_id != catalog_id:
                continue

            results.append(
                {
                    **t.model_dump(),
                    "catalog_id": cat_id,
                    "catalog_name": pillar_node["title"] if pillar_node else "Danh mục chung",
                    "pinned_top": t.is_hard_habit,
                    "lineage": breadcrumb,
                    "lineage_breadcrumb": breadcrumb,
                }
            )
        return results


class CRUDProgress(CRUDBase[Progress]):
    def get_by_goal(self, session: Session, goal_id: int) -> List[Progress]:
        statement = (
            select(Progress)
            .where(Progress.goal_id == goal_id)
            .order_by(Progress.created_at.desc(), Progress.id.desc())
        )
        return list(session.exec(statement).all())

    def recalculate_and_log_bottom_up(
        self,
        session: Session,
        leaf_goal_id: int,
        *,
        task_id: Optional[int] = None,
        source: str = "web",
        note: Optional[str] = None,
    ) -> Dict[str, float]:
        """
        Cộng dồn tiến độ tự động từ dưới lên (Task -> Ngày -> Tuần -> Tháng -> Năm)
        và ghi nhận lịch sử biến động vào bảng `progress`.
        """
        updated_map: Dict[str, float] = {}
        ancestors = goal.get_ancestor_chain_cte(session, leaf_goal_id)
        if not ancestors:
            return updated_map

        for idx, curr_goal in enumerate(ancestors):
            if curr_goal.id is None:
                continue
            old_val = float(curr_goal.current_value or 0.0)
            ratio: Optional[float] = None

            # Nếu là Goal lá trực tiếp gắn với Task (hoặc chưa có Goal con)
            child_goals = session.exec(
                select(Goal).where(Goal.parent_id == curr_goal.id)
            ).all()

            if idx == 0 and not child_goals:
                tasks = session.exec(
                    select(Task).where(Task.goal_id == curr_goal.id)
                ).all()
                if tasks:
                    total_target = sum(t.target_value for t in tasks) or 1.0
                    total_done = sum(
                        min(t.completed_value, t.target_value)
                        for t in tasks
                        if t.status == "completed" or t.completed_value > 0
                    )
                    ratio = min(1.0, total_done / total_target)
            elif child_goals:
                # Nếu có cả Task trực tiếp lẫn Goal con, ưu tiên tính trung bình từ Goal con
                ratios = [
                    min(1.0, (c.current_value / c.target_value) if c.target_value > 0 else 0.0)
                    for c in child_goals
                ]
                ratio = sum(ratios) / len(ratios)
            else:
                tasks = session.exec(
                    select(Task).where(Task.goal_id == curr_goal.id)
                ).all()
                if tasks:
                    total_target = sum(t.target_value for t in tasks) or 1.0
                    total_done = sum(
                        min(t.completed_value, t.target_value)
                        for t in tasks
                        if t.status == "completed" or t.completed_value > 0
                    )
                    ratio = min(1.0, total_done / total_target)

            if ratio is not None:
                new_val = round(curr_goal.target_value * ratio, 2)
                delta = round(new_val - old_val, 2)
                curr_goal.current_value = new_val
                if ratio >= 1.0:
                    curr_goal.status = "completed"
                session.add(curr_goal)
                session.flush()

                updated_map[f"goal_{curr_goal.id}_{curr_goal.level}"] = round(ratio * 100.0, 1)

                # Ghi log vào bảng progress khi là nút lá vừa cập nhật hoặc khi có sự thay đổi giá trị
                if idx == 0 or abs(delta) > 1e-6:
                    prog_log = Progress(
                        user_id=curr_goal.user_id,
                        goal_id=curr_goal.id,
                        task_id=task_id if idx == 0 else None,
                        delta_value=delta,
                        new_value=new_val,
                        source=source,
                        note=note or f"Auto rollup ({curr_goal.level}): {round(ratio * 100.0, 1)}%",
                    )
                    session.add(prog_log)

        session.commit()
        return updated_map


class CRUDPlanRevision(CRUDBase[PlanRevision]):
    def get_by_goal(self, session: Session, goal_id: int) -> List[PlanRevision]:
        statement = (
            select(PlanRevision)
            .where(PlanRevision.goal_id == goal_id)
            .order_by(PlanRevision.version.desc(), PlanRevision.id.desc())
        )
        return list(session.exec(statement).all())

    def lock_goal_tree(
        self,
        session: Session,
        *,
        db_goal: Goal,
        reason: str = "Khởi tạo và khóa phiên bản mục tiêu gốc",
    ) -> PlanRevision:
        """
        Khóa toàn bộ cây mục tiêu 4 cấp (dùng Recursive CTE) và ghi phiên bản gốc (v1) vào Plan_Revisions.
        """
        assert db_goal.id is not None
        snapshot = goal.get_goal_tree_cte(session, db_goal.id) or {}

        descendant_ids = goal.get_descendant_ids_cte(session, db_goal.id)
        all_tree_goals = session.exec(
            select(Goal).where(Goal.id.in_(descendant_ids))
        ).all()
        for g in all_tree_goals:
            g.is_locked = True
            session.add(g)

        if snapshot:
            snapshot["is_locked"] = True

        revision = PlanRevision(
            goal_id=db_goal.id,
            user_id=db_goal.user_id,
            version=db_goal.version,
            reason=reason,
            previous_snapshot_json="{}",
            new_snapshot_json=json.dumps(snapshot, ensure_ascii=False),
            confirmed_at=utc_now(),
        )
        session.add(revision)
        session.commit()
        session.refresh(db_goal)
        session.refresh(revision)
        return revision

    def record_goal_revision(
        self,
        session: Session,
        *,
        db_goal: Goal,
        reason: str,
        new_title: Optional[str] = None,
        new_target_value: Optional[float] = None,
        new_deadline: Optional[date] = None,
    ) -> PlanRevision:
        """
        Ghi lại Plan_Revisions mỗi khi chỉnh sửa mục tiêu đã khóa (lưu snapshot cũ, lý do, snapshot mới, tăng version).
        """
        assert db_goal.id is not None
        old_snapshot = goal.get_goal_tree_cte(session, db_goal.id) or {}

        if new_title is not None:
            db_goal.title = new_title
        if new_target_value is not None:
            db_goal.target_value = new_target_value
        if new_deadline is not None:
            db_goal.deadline = new_deadline

        db_goal.version += 1
        session.add(db_goal)
        session.flush()

        new_snapshot = goal.get_goal_tree_cte(session, db_goal.id) or {}
        revision = PlanRevision(
            goal_id=db_goal.id,
            user_id=db_goal.user_id,
            version=db_goal.version,
            reason=reason,
            previous_snapshot_json=json.dumps(old_snapshot, ensure_ascii=False),
            new_snapshot_json=json.dumps(new_snapshot, ensure_ascii=False),
            confirmed_at=utc_now(),
        )
        session.add(revision)
        session.commit()
        session.refresh(db_goal)
        session.refresh(revision)
        return revision


class CRUDEvidence(CRUDBase[Evidence]):
    def get_by_hash(
        self, session: Session, user_id: int, task_id: int, file_hash: str
    ) -> Optional[Evidence]:
        statement = (
            select(Evidence)
            .where(Evidence.user_id == user_id)
            .where(Evidence.task_id == task_id)
            .where(Evidence.file_hash == file_hash)
        )
        return session.exec(statement).first()

    def get_by_task(self, session: Session, task_id: int) -> List[Evidence]:
        statement = select(Evidence).where(Evidence.task_id == task_id)
        return list(session.exec(statement).all())


class CRUDNotification(CRUDBase[Notification]):
    def get_by_dedup_key(self, session: Session, dedup_key: str) -> Optional[Notification]:
        statement = select(Notification).where(Notification.dedup_key == dedup_key)
        return session.exec(statement).first()

    def get_pending(self, session: Session) -> List[Notification]:
        statement = select(Notification).where(Notification.status == "pending")
        return list(session.exec(statement).all())


class CRUDReview(CRUDBase[Review]):
    def get_by_user(
        self, session: Session, user_id: int, review_type: str = "weekly"
    ) -> List[Review]:
        statement = (
            select(Review)
            .where(Review.user_id == user_id)
            .where(Review.review_type == review_type)
            .order_by(Review.period_start.desc())
        )
        return list(session.exec(statement).all())


# Khởi tạo sẵn 11 đối tượng CRUD tương ứng với 11 bảng
user = CRUDUser(User)
pillar = CRUDPillar(Pillar)
life_audit = CRUDLifeAudit(LifeAudit)
goal = CRUDGoal(Goal)
milestone = CRUDMilestone(Milestone)
task = CRUDTask(Task)
progress = CRUDProgress(Progress)
plan_revision = CRUDPlanRevision(PlanRevision)
evidence = CRUDEvidence(Evidence)
notification = CRUDNotification(Notification)
review = CRUDReview(Review)