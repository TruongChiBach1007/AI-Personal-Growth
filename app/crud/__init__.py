import json
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional, Sequence, Tuple
from sqlalchemy import delete, func, text, update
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

VALID_INCOMPLETE_REASONS = ("unwilling", "no_time", "unable")
VALID_EVIDENCE_STATUSES = ("pending", "accepted", "needs_confirmation", "needs_supplement")
VALID_NOTIFICATION_STATUSES = ("pending", "sent", "failed")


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

    # -------------------------------------------------------------------------
    # NGÀY 18 - 19: XUẤT (EXPORT) & XÓA (DELETE) TOÀN BỘ DỮ LIỆU CÁ NHÂN USER
    # -------------------------------------------------------------------------
    @staticmethod
    def _serialize_row(obj: Any, exclude_fields: Sequence[str] = ()) -> Dict[str, Any]:
        raw = obj.model_dump()
        serialized: Dict[str, Any] = {}
        for k, v in raw.items():
            if k in exclude_fields:
                continue
            if isinstance(v, (datetime, date)):
                serialized[k] = v.isoformat()
            else:
                serialized[k] = v
        return serialized

    def export_user_data(
        self, session: Session, user_id: int
    ) -> Optional[Dict[str, Any]]:
        """
        Xuất toàn bộ dữ liệu cá nhân của 1 User trên cả 11 bảng ra định dạng Dict/JSON chuẩn
        (tự động loại bỏ trường nhạy cảm `hashed_password`).
        """
        db_user = session.get(User, user_id)
        if not db_user:
            return None

        custom_pillars = session.exec(
            select(Pillar).where(Pillar.user_id == user_id).order_by(Pillar.id.asc())
        ).all()
        audits = session.exec(
            select(LifeAudit).where(LifeAudit.user_id == user_id).order_by(LifeAudit.id.asc())
        ).all()
        user_goals = session.exec(
            select(Goal).where(Goal.user_id == user_id).order_by(Goal.id.asc())
        ).all()
        goal_ids = [g.id for g in user_goals if g.id is not None]

        user_milestones: List[Milestone] = []
        if goal_ids:
            user_milestones = list(
                session.exec(
                    select(Milestone)
                    .where(Milestone.goal_id.in_(goal_ids))
                    .order_by(
                        Milestone.goal_id.asc(),
                        Milestone.order_index.asc(),
                        Milestone.id.asc(),
                    )
                ).all()
            )

        user_tasks = session.exec(
            select(Task)
            .where(Task.user_id == user_id)
            .order_by(Task.due_date.asc(), Task.id.asc())
        ).all()
        user_progress = session.exec(
            select(Progress)
            .where(Progress.user_id == user_id)
            .order_by(Progress.id.asc())
        ).all()
        user_revisions = session.exec(
            select(PlanRevision)
            .where(PlanRevision.user_id == user_id)
            .order_by(PlanRevision.id.asc())
        ).all()
        user_evidence = session.exec(
            select(Evidence)
            .where(Evidence.user_id == user_id)
            .order_by(Evidence.id.asc())
        ).all()
        user_notifications = session.exec(
            select(Notification)
            .where(Notification.user_id == user_id)
            .order_by(Notification.id.asc())
        ).all()
        user_reviews = session.exec(
            select(Review)
            .where(Review.user_id == user_id)
            .order_by(Review.id.asc())
        ).all()

        return {
            "export_metadata": {
                "exported_at": utc_now().replace(microsecond=0).isoformat(),
                "schema_version": "e5a7c1d9f3b6",
                "user_id": user_id,
            },
            "user": self._serialize_row(db_user, exclude_fields=("hashed_password",)),
            "custom_pillars": [self._serialize_row(p) for p in custom_pillars],
            "life_audits": [self._serialize_row(a) for a in audits],
            "goals": [self._serialize_row(g) for g in user_goals],
            "milestones": [self._serialize_row(m) for m in user_milestones],
            "tasks": [self._serialize_row(t) for t in user_tasks],
            "progress": [self._serialize_row(pr) for pr in user_progress],
            "plan_revisions": [self._serialize_row(rev) for rev in user_revisions],
            "evidence": [self._serialize_row(ev) for ev in user_evidence],
            "notifications": [self._serialize_row(n) for n in user_notifications],
            "reviews": [self._serialize_row(r) for r in user_reviews],
        }

    def delete_user_data(
        self, session: Session, user_id: int
    ) -> Optional[Dict[str, int]]:
        """
        Xóa sạch toàn bộ dữ liệu của 1 User theo đúng thứ tự tô-pô khóa ngoại:
        1. Xóa các bảng lá (`evidence`, `progress`, `notifications`, `reviews`, `plan_revisions`, `life_audits`).
        2. Xóa `tasks` và gỡ tự tham chiếu `depends_on_id` trước khi xóa `milestones`.
        3. Gỡ khóa ngoại tự tham chiếu `goals.parent_id` rồi xóa `goals` TRƯỚC khi xóa `pillars` tùy chỉnh
           (tránh lỗi `ON DELETE RESTRICT` trên `goals.pillar_id`).
        4. Xóa `pillars` tùy chỉnh của user (bảo toàn 4 trụ cột hệ thống `user_id IS NULL`) và xóa `users`.
        """
        db_user = session.get(User, user_id)
        if not db_user:
            return None

        goal_ids = [
            int(gid)
            for gid in session.exec(select(Goal.id).where(Goal.user_id == user_id)).all()
            if gid is not None
        ]

        deleted_counts: Dict[str, int] = {}

        deleted_counts["evidence"] = int(
            session.execute(delete(Evidence).where(Evidence.user_id == user_id)).rowcount or 0
        )
        deleted_counts["progress"] = int(
            session.execute(delete(Progress).where(Progress.user_id == user_id)).rowcount or 0
        )
        deleted_counts["notifications"] = int(
            session.execute(
                delete(Notification).where(Notification.user_id == user_id)
            ).rowcount
            or 0
        )
        deleted_counts["reviews"] = int(
            session.execute(delete(Review).where(Review.user_id == user_id)).rowcount or 0
        )
        deleted_counts["plan_revisions"] = int(
            session.execute(
                delete(PlanRevision).where(PlanRevision.user_id == user_id)
            ).rowcount
            or 0
        )
        deleted_counts["life_audits"] = int(
            session.execute(
                delete(LifeAudit).where(LifeAudit.user_id == user_id)
            ).rowcount
            or 0
        )
        deleted_counts["tasks"] = int(
            session.execute(delete(Task).where(Task.user_id == user_id)).rowcount or 0
        )

        if goal_ids:
            session.execute(
                update(Milestone)
                .where(Milestone.goal_id.in_(goal_ids))
                .values(depends_on_id=None)
            )
            deleted_counts["milestones"] = int(
                session.execute(
                    delete(Milestone).where(Milestone.goal_id.in_(goal_ids))
                ).rowcount
                or 0
            )
            session.execute(
                update(Goal)
                .where(Goal.user_id == user_id)
                .values(parent_id=None)
            )
            deleted_counts["goals"] = int(
                session.execute(delete(Goal).where(Goal.user_id == user_id)).rowcount or 0
            )
        else:
            deleted_counts["milestones"] = 0
            deleted_counts["goals"] = 0

        deleted_counts["custom_pillars"] = int(
            session.execute(delete(Pillar).where(Pillar.user_id == user_id)).rowcount or 0
        )
        deleted_counts["users"] = int(
            session.execute(delete(User).where(User.id == user_id)).rowcount or 0
        )

        session.commit()
        return deleted_counts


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

    def get_delayed_by_user(
        self,
        session: Session,
        user_id: int,
        as_of_date: Optional[date] = None,
    ) -> List[Dict[str, Any]]:
        """
        NGÀY 12 - 14: Lấy danh sách các Milestone chưa hoàn thành bị trễ hạn
        (is_completed == False và deadline <= as_of_date) thuộc các mục tiêu của user.
        """
        cutoff_date = as_of_date or date.today()
        statement = (
            select(Milestone, Goal)
            .join(Goal, Milestone.goal_id == Goal.id)
            .where(Goal.user_id == user_id)
            .where(Milestone.is_completed == False)  # noqa: E712
            .where(Milestone.deadline <= cutoff_date)
            .order_by(Milestone.deadline.asc(), Milestone.order_index.asc(), Milestone.id.asc())
        )
        rows = session.exec(statement).all()
        delayed_list: List[Dict[str, Any]] = []
        for ms, g in rows:
            days_overdue = max(0, (cutoff_date - ms.deadline).days)
            delayed_list.append(
                {
                    "milestone_id": ms.id,
                    "title": ms.title,
                    "goal_id": g.id,
                    "goal_title": g.title,
                    "pillar_id": g.pillar_id,
                    "order_index": ms.order_index,
                    "estimated_hours": float(ms.estimated_hours or 0.0),
                    "deadline": str(ms.deadline),
                    "days_overdue": days_overdue,
                }
            )
        return delayed_list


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

    # -------------------------------------------------------------------------
    # NGÀY 12 - 14: TRUY VẤN CAPACITY PLANNING & GHI NHẬN LÝ DO CHƯA HOÀN THÀNH
    # -------------------------------------------------------------------------
    def record_incomplete_reason(
        self,
        session: Session,
        *,
        task_id: int,
        user_id: int,
        reason_type: str,
        reason_note: Optional[str] = None,
        new_status: str = "missed",
    ) -> Optional[Task]:
        """
        Cập nhật lý do chưa hoàn thành cho Task (phân biệt: unwilling | no_time | unable).
        """
        if reason_type not in VALID_INCOMPLETE_REASONS:
            raise ValueError(
                f"incomplete_reason_type không hợp lệ: '{reason_type}'. "
                f"Chỉ chấp nhận: {VALID_INCOMPLETE_REASONS}"
            )
        db_task = session.get(Task, task_id)
        if not db_task or db_task.user_id != user_id:
            return None

        db_task.status = new_status
        db_task.incomplete_reason_type = reason_type
        db_task.incomplete_reason_note = reason_note
        session.add(db_task)
        session.commit()
        session.refresh(db_task)
        return db_task

    def get_daily_workload_breakdown(
        self,
        session: Session,
        user_id: int,
        start_date: date,
        end_date: date,
        statuses: Sequence[str] = ("pending",),
    ) -> Dict[str, Dict[str, Any]]:
        """
        Dùng SQL SUM(estimated_minutes) và COUNT(id) nhóm theo (due_date, is_hard_habit)
        để tính tổng khối lượng công việc dự kiến từng ngày trong khoảng [start_date, end_date].
        Tận dụng trực tiếp index `ix_tasks_user_due_status` và `ix_tasks_user_due_priority`.
        """
        breakdown: Dict[str, Dict[str, Any]] = {}
        curr = start_date
        while curr <= end_date:
            d_str = str(curr)
            breakdown[d_str] = {
                "date": d_str,
                "weekday": curr.weekday(),
                "planned_minutes": 0,
                "hard_habit_minutes": 0,
                "standard_minutes": 0,
                "tasks_count": 0,
                "hard_habit_tasks_count": 0,
                "standard_tasks_count": 0,
            }
            curr += timedelta(days=1)

        statement = (
            select(
                Task.due_date,
                Task.is_hard_habit,
                func.coalesce(func.sum(Task.estimated_minutes), 0).label("total_minutes"),
                func.count(Task.id).label("tasks_count"),
            )
            .where(Task.user_id == user_id)
            .where(Task.due_date >= start_date)
            .where(Task.due_date <= end_date)
        )
        if statuses:
            statement = statement.where(Task.status.in_(list(statuses)))

        statement = statement.group_by(Task.due_date, Task.is_hard_habit)
        rows = session.exec(statement).all()

        for due_dt, is_hard, total_min, cnt in rows:
            d_str = str(due_dt)
            if d_str not in breakdown:
                continue
            mins = int(total_min or 0)
            count_val = int(cnt or 0)
            breakdown[d_str]["planned_minutes"] += mins
            breakdown[d_str]["tasks_count"] += count_val
            if bool(is_hard):
                breakdown[d_str]["hard_habit_minutes"] += mins
                breakdown[d_str]["hard_habit_tasks_count"] += count_val
            else:
                breakdown[d_str]["standard_minutes"] += mins
                breakdown[d_str]["standard_tasks_count"] += count_val

        return breakdown

    def get_capacity_summary(
        self,
        session: Session,
        user_id: int,
        start_date: date,
        end_date: date,
        additional_daily_minutes: int = 0,
        statuses: Sequence[str] = ("pending",),
        user_obj: Optional[User] = None,
    ) -> Dict[str, Any]:
        """
        NGÀY 12 - 14: Truy vấn Capacity Planning tổng hợp theo ngày và cả khoảng thời gian (tuần)
        đối chiếu với quỹ giờ rảnh (`free_hours_per_day`) và ngày nghỉ (`rest_days_json`) của User.
        Được gọi trực tiếp bởi `app/services/capacity.py`.
        """
        db_user = user_obj or session.get(User, user_id)
        free_hours = (
            float(db_user.free_hours_per_day)
            if db_user and db_user.free_hours_per_day is not None
            else 3.0
        )
        raw_rest_days = db_user.rest_days_json if db_user and db_user.rest_days_json else "[6]"
        try:
            parsed_rest = json.loads(raw_rest_days)
            rest_days = [int(d) for d in parsed_rest if isinstance(d, (int, float))]
        except (ValueError, TypeError):
            rest_days = [6]

        daily_limit_minutes = int(round(free_hours * 60))
        extra_min = max(0, int(additional_daily_minutes or 0))

        raw_daily = self.get_daily_workload_breakdown(
            session,
            user_id=user_id,
            start_date=start_date,
            end_date=end_date,
            statuses=statuses,
        )

        daily_breakdown: List[Dict[str, Any]] = []
        overloaded_days: List[Dict[str, Any]] = []

        total_planned_minutes = 0
        total_hard_habit_minutes = 0
        total_standard_minutes = 0
        total_available_minutes = 0
        total_exceeded_minutes = 0

        for d_str in sorted(raw_daily.keys()):
            info = raw_daily[d_str]
            weekday = info["weekday"]
            is_rest_day = weekday in rest_days

            available_min = 0 if is_rest_day else daily_limit_minutes
            add_min_today = 0 if is_rest_day else extra_min

            task_min = info["planned_minutes"]
            hard_min = info["hard_habit_minutes"]
            std_min = info["standard_minutes"] + add_min_today
            planned_min = task_min + add_min_today

            exceeded_min = max(0, planned_min - available_min)
            remaining_min = max(0, available_min - planned_min)
            is_day_overloaded = planned_min > available_min

            if available_min > 0:
                load_pct = round((planned_min / available_min) * 100.0, 1)
            else:
                load_pct = 100.0 if planned_min > 0 else 0.0

            day_entry = {
                "date": d_str,
                "weekday": weekday,
                "is_rest_day": is_rest_day,
                "planned_minutes": planned_min,
                "task_minutes": task_min,
                "hard_habit_minutes": hard_min,
                "standard_minutes": std_min,
                "additional_minutes": add_min_today,
                "available_minutes": available_min,
                "remaining_minutes": remaining_min,
                "exceeded_by_minutes": exceeded_min,
                "load_ratio_percent": load_pct,
                "is_overloaded": is_day_overloaded,
                "tasks_count": info["tasks_count"],
                "hard_habit_tasks_count": info["hard_habit_tasks_count"],
                "standard_tasks_count": info["standard_tasks_count"],
            }
            daily_breakdown.append(day_entry)

            if is_day_overloaded:
                overloaded_days.append(
                    {
                        "date": d_str,
                        "is_rest_day": is_rest_day,
                        "planned_minutes": planned_min,
                        "hard_habit_minutes": hard_min,
                        "standard_minutes": std_min,
                        "available_minutes": available_min,
                        "exceeded_by_minutes": exceeded_min,
                    }
                )

            total_planned_minutes += planned_min
            total_hard_habit_minutes += hard_min
            total_standard_minutes += std_min
            total_available_minutes += available_min
            total_exceeded_minutes += exceeded_min

        if total_available_minutes > 0:
            weekly_load_percent = round(
                (total_planned_minutes / total_available_minutes) * 100.0, 1
            )
        else:
            weekly_load_percent = 100.0 if total_planned_minutes > 0 else 0.0

        is_overloaded = len(overloaded_days) > 0
        recommendations: List[str] = []
        if is_overloaded:
            recommendations = [
                "Giảm phạm vi (Reduce Scope): Giảm khối lượng mục tiêu ngày khoảng 20-30%.",
                "Đổi thứ tự ưu tiên (Reprioritize): Giữ nguyên Hard Habits, tạm hoãn các nhiệm vụ mềm thuộc nhóm 'Phát triển' (Develop).",
                "Kéo giãn deadline (Extend Deadline): Dời hạn hoàn thành thêm 2-4 tuần để giảm áp lực mỗi ngày.",
            ]

        return {
            "user_id": user_id,
            "start_date": str(start_date),
            "end_date": str(end_date),
            "is_overloaded": is_overloaded,
            "free_hours_per_day": free_hours,
            "rest_days": rest_days,
            "daily_limit_minutes": daily_limit_minutes,
            "total_planned_minutes": total_planned_minutes,
            "total_hard_habit_minutes": total_hard_habit_minutes,
            "total_standard_minutes": total_standard_minutes,
            "total_available_minutes": total_available_minutes,
            "total_exceeded_minutes": total_exceeded_minutes,
            "weekly_load_percent": weekly_load_percent,
            "overloaded_days_count": len(overloaded_days),
            "overloaded_days": overloaded_days,
            "daily_breakdown": daily_breakdown,
            "recommendations": recommendations,
        }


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
    # -------------------------------------------------------------------------
    # NGÀY 15 - 17: CHỐNG TRÙNG ẢNH TOÀN USER & KHIẾU NẠI BẰNG CHỨNG
    # -------------------------------------------------------------------------
    def get_by_user_and_hash(
        self, session: Session, user_id: int, file_hash: str
    ) -> Optional[Evidence]:
        """
        Kiểm tra trùng ảnh bằng chứng (SHA-256) trên phạm vi toàn bộ tài khoản User.
        Ngăn chặn việc dùng 1 bức ảnh nộp cho nhiều Task khác nhau.
        """
        if not file_hash:
            return None
        statement = (
            select(Evidence)
            .where(Evidence.user_id == user_id)
            .where(Evidence.file_hash == file_hash)
            .order_by(Evidence.id.asc())
        )
        return session.exec(statement).first()

    def get_by_hash(
        self,
        session: Session,
        user_id: int,
        task_id: Optional[int] = None,
        file_hash: Optional[str] = None,
    ) -> Optional[Evidence]:
        """
        Giữ tương thích ngược với test Ngày 4-6 và hỗ trợ kiểm tra cả mức task lẫn mức user.
        """
        if not file_hash:
            return None
        statement = (
            select(Evidence)
            .where(Evidence.user_id == user_id)
            .where(Evidence.file_hash == file_hash)
        )
        if task_id is not None:
            statement = statement.where(Evidence.task_id == task_id)
        return session.exec(statement).first()

    def get_by_task(self, session: Session, task_id: int) -> List[Evidence]:
        statement = (
            select(Evidence)
            .where(Evidence.task_id == task_id)
            .order_by(Evidence.created_at.desc(), Evidence.id.desc())
        )
        return list(session.exec(statement).all())

    def get_by_user(
        self,
        session: Session,
        user_id: int,
        *,
        status: Optional[str] = None,
        appeal_only: bool = False,
    ) -> List[Evidence]:
        """
        Lấy danh sách bằng chứng của User, hỗ trợ lọc theo trạng thái
        (accepted | needs_confirmation | needs_supplement) hoặc chỉ lấy các bản ghi khiếu nại.
        """
        statement = select(Evidence).where(Evidence.user_id == user_id)
        if status is not None:
            statement = statement.where(Evidence.status == status)
        if appeal_only:
            statement = statement.where(Evidence.appeal_flag == True)  # noqa: E712
        statement = statement.order_by(Evidence.created_at.desc(), Evidence.id.desc())
        return list(session.exec(statement).all())

    def create_evidence_record(
        self,
        session: Session,
        *,
        user_id: int,
        task_id: int,
        evidence_type: str = "image",
        file_path_or_url: str,
        file_hash: Optional[str] = None,
        ai_extracted: Any = None,
        ai_confidence: float = 0.0,
        status: str = "pending",
    ) -> Evidence:
        """
        Tạo bản ghi bằng chứng mới kèm kiểm tra trạng thái và tự động tuần tự hóa JSON.
        Nếu file_hash trùng trên cùng user_id, MySQL sẽ chặn qua uq_evidence_user_hash.
        """
        if status not in VALID_EVIDENCE_STATUSES:
            raise ValueError(
                f"Trạng thái evidence không hợp lệ: '{status}'. "
                f"Chỉ chấp nhận: {VALID_EVIDENCE_STATUSES}"
            )
        if isinstance(ai_extracted, str):
            extracted_json = ai_extracted
        elif ai_extracted is None:
            extracted_json = "{}"
        else:
            extracted_json = json.dumps(ai_extracted, ensure_ascii=False)

        ev = Evidence(
            user_id=user_id,
            task_id=task_id,
            evidence_type=evidence_type,
            file_path_or_url=file_path_or_url,
            file_hash=file_hash,
            ai_extracted_json=extracted_json,
            ai_confidence=float(ai_confidence or 0.0),
            status=status,
        )
        return self.create(session, obj_in=ev)

    def submit_appeal(
        self,
        session: Session,
        *,
        evidence_id: int,
        user_id: int,
        appeal_note: str,
        new_status: str = "accepted",
    ) -> Optional[Evidence]:
        """
        Xử lý khiếu nại / bổ sung bằng chứng của người dùng.
        """
        if new_status not in VALID_EVIDENCE_STATUSES:
            raise ValueError(f"Trạng thái không hợp lệ: {new_status}")
        ev = session.get(Evidence, evidence_id)
        if not ev or ev.user_id != user_id:
            return None

        ev.appeal_flag = True
        ev.appeal_note = appeal_note
        ev.status = new_status
        session.add(ev)
        session.commit()
        session.refresh(ev)
        return ev


class CRUDNotification(CRUDBase[Notification]):
    # -------------------------------------------------------------------------
    # NGÀY 15 - 17: HÀNG ĐỢI THÔNG BÁO, CHỐNG GỬI TRÙNG & THỬ LẠI (RETRY)
    # -------------------------------------------------------------------------
    def get_by_dedup_key(self, session: Session, dedup_key: str) -> Optional[Notification]:
        statement = select(Notification).where(Notification.dedup_key == dedup_key)
        return session.exec(statement).first()

    def get_pending(self, session: Session) -> List[Notification]:
        statement = (
            select(Notification)
            .where(Notification.status == "pending")
            .order_by(Notification.scheduled_at.asc(), Notification.id.asc())
        )
        return list(session.exec(statement).all())

    def enqueue_if_not_exists(
        self,
        session: Session,
        *,
        user_id: int,
        notification_type: str,
        dedup_key: str,
        message_text: str,
        scheduled_at: Optional[datetime] = None,
    ) -> Tuple[Notification, bool]:
        """
        Đưa thông báo vào hàng đợi DB một cách idempotent theo `dedup_key`.
        - Trả về `(notification, True)` nếu vừa tạo mới.
        - Trả về `(existing_notification, False)` nếu `dedup_key` đã tồn tại (chống gửi trùng).
        """
        existing = self.get_by_dedup_key(session, dedup_key)
        if existing is not None:
            return existing, False

        sched_time = (scheduled_at or utc_now()).replace(microsecond=0)
        notif = Notification(
            user_id=user_id,
            notification_type=notification_type,
            dedup_key=dedup_key,
            message_text=message_text,
            status="pending",
            retry_count=0,
            scheduled_at=sched_time,
        )
        session.add(notif)
        try:
            session.commit()
            session.refresh(notif)
            return notif, True
        except Exception:
            session.rollback()
            existing_after = self.get_by_dedup_key(session, dedup_key)
            if existing_after is not None:
                return existing_after, False
            raise

    def get_retryable_pending(
        self,
        session: Session,
        *,
        max_retries: int = 3,
        as_of: Optional[datetime] = None,
    ) -> List[Notification]:
        """
        Lấy danh sách các thông báo đang ở trạng thái `pending` và có `retry_count < max_retries`
        để Scheduler gửi hoặc thử gửi lại.
        """
        cutoff = as_of or utc_now()
        statement = (
            select(Notification)
            .where(Notification.status == "pending")
            .where(Notification.retry_count < max_retries)
            .where(Notification.scheduled_at <= cutoff)
            .order_by(Notification.scheduled_at.asc(), Notification.id.asc())
        )
        return list(session.exec(statement).all())

    def mark_sent(
        self, session: Session, notification_id: int
    ) -> Optional[Notification]:
        """
        Đánh dấu thông báo đã gửi thành công (`status = 'sent'`, lưu `sent_at`, xóa `last_error`).
        """
        notif = session.get(Notification, notification_id)
        if not notif:
            return None
        notif.status = "sent"
        notif.sent_at = utc_now()
        notif.last_error = None
        session.add(notif)
        session.commit()
        session.refresh(notif)
        return notif

    def record_failed_attempt(
        self,
        session: Session,
        notification_id: int,
        error_message: str,
        *,
        max_retries: int = 3,
    ) -> Optional[Notification]:
        """
        Ghi nhận 1 lần gửi lỗi:
        - Tăng `retry_count += 1` và lưu `last_error`.
        - Nếu `retry_count >= max_retries` thì chốt `status = 'failed'`.
        - Nếu chưa vượt `max_retries` thì giữ `status = 'pending'` để thử lại ở nhịp tiếp theo.
        """
        notif = session.get(Notification, notification_id)
        if not notif:
            return None
        notif.retry_count = int(notif.retry_count or 0) + 1
        notif.last_error = error_message
        if notif.retry_count >= max_retries:
            notif.status = "failed"
        else:
            notif.status = "pending"
        session.add(notif)
        session.commit()
        session.refresh(notif)
        return notif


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

    # -------------------------------------------------------------------------
    # NGÀY 12 - 14: TRUY VẤN TỔNG HỢP SỐ LIỆU WEEKLY PERFORMANCE REVIEW
    # -------------------------------------------------------------------------
    def get_weekly_review_metrics(
        self,
        session: Session,
        user_id: int,
        period_start: date,
        period_end: date,
    ) -> Dict[str, Any]:
        """
        Tổng hợp toàn bộ số liệu Weekly Performance Review trong khoảng [period_start, period_end]:
        1. Tỷ lệ hoàn thành task (`completion_rate`), tách riêng Hard Habit.
        2. Số lượng & danh sách Milestone trễ hạn (`delayed_milestones_count`, `delayed_milestones`).
        3. Tỷ lệ task hoàn thành có bằng chứng (`evidence_coverage_rate` / `evidence_rate`).
        4. Thống kê nhóm nguyên nhân chưa hoàn thành (`reasons_breakdown`: unwilling / no_time / unable).
        5. Mức độ tiến độ & bao phủ theo từng Trụ cột (`pillar_progress`, `pillar_details`).

        Đầu ra tương thích trực tiếp với `WeeklyMetricsInput` trong `app/schemas.py` của Bách
        và được gọi trực tiếp bởi `app/services/review.py`.
        """
        tasks_in_period = session.exec(
            select(Task)
            .where(Task.user_id == user_id)
            .where(Task.due_date >= period_start)
            .where(Task.due_date <= period_end)
            .order_by(Task.due_date.asc(), Task.id.asc())
        ).all()

        total_tasks = len(tasks_in_period)
        completed_tasks_list = [t for t in tasks_in_period if t.status == "completed"]
        incomplete_tasks_list = [t for t in tasks_in_period if t.status != "completed"]

        completed_count = len(completed_tasks_list)
        incomplete_count = len(incomplete_tasks_list)
        completion_rate = (
            round((completed_count / total_tasks) * 100.0, 1) if total_tasks > 0 else 0.0
        )

        hard_habits_all = [t for t in tasks_in_period if t.is_hard_habit]
        hard_habits_done = [t for t in hard_habits_all if t.status == "completed"]
        hard_habit_completion_rate = (
            round((len(hard_habits_done) / len(hard_habits_all)) * 100.0, 1)
            if hard_habits_all
            else 0.0
        )

        reasons_breakdown: Dict[str, int] = {
            "unwilling": 0,
            "no_time": 0,
            "unable": 0,
        }
        unspecified_reason_count = 0
        for t in incomplete_tasks_list:
            r_type = (t.incomplete_reason_type or "").strip()
            if r_type in reasons_breakdown:
                reasons_breakdown[r_type] += 1
            else:
                unspecified_reason_count += 1

        dominant_incomplete_reason: Optional[str] = None
        max_reason_cnt = max(reasons_breakdown.values()) if reasons_breakdown else 0
        if max_reason_cnt > 0:
            dominant_incomplete_reason = max(
                reasons_breakdown.items(), key=lambda item: item[1]
            )[0]

        task_ids = [t.id for t in tasks_in_period if t.id is not None]
        completed_task_ids = {t.id for t in completed_tasks_list if t.id is not None}

        evidences_in_period: List[Evidence] = []
        if task_ids:
            evidences_in_period = list(
                session.exec(
                    select(Evidence)
                    .where(Evidence.user_id == user_id)
                    .where(Evidence.task_id.in_(task_ids))
                ).all()
            )

        task_ids_with_any_evidence = {ev.task_id for ev in evidences_in_period}
        task_ids_with_accepted_evidence = {
            ev.task_id for ev in evidences_in_period if ev.status == "accepted"
        }

        if completed_count > 0:
            completed_with_ev = len(completed_task_ids & task_ids_with_any_evidence)
            evidence_coverage_rate = round((completed_with_ev / completed_count) * 100.0, 1)
        elif total_tasks > 0:
            evidence_coverage_rate = round(
                (len(task_ids_with_any_evidence) / total_tasks) * 100.0, 1
            )
        else:
            evidence_coverage_rate = 0.0

        delayed_milestones = milestone.get_delayed_by_user(
            session, user_id=user_id, as_of_date=period_end
        )
        delayed_milestones_count = len(delayed_milestones)

        user_pillars = pillar.get_for_user(session, user_id=user_id)
        all_user_goals = session.exec(
            select(Goal).where(Goal.user_id == user_id)
        ).all()
        goal_to_pillar = {g.id: g.pillar_id for g in all_user_goals if g.id is not None}

        root_goals_by_pillar: Dict[int, List[Goal]] = {}
        for g in all_user_goals:
            if g.parent_id is None:
                root_goals_by_pillar.setdefault(g.pillar_id, []).append(g)

        tasks_by_pillar: Dict[int, List[Task]] = {}
        for t in tasks_in_period:
            p_id = goal_to_pillar.get(t.goal_id)
            if p_id is not None:
                tasks_by_pillar.setdefault(p_id, []).append(t)

        pillar_progress: Dict[str, float] = {}
        pillar_details: List[Dict[str, Any]] = []

        for p in user_pillars:
            if p.id is None:
                continue
            p_tasks = tasks_by_pillar.get(p.id, [])
            p_done = sum(1 for t in p_tasks if t.status == "completed")
            p_root_goals = root_goals_by_pillar.get(p.id, [])

            if p_root_goals:
                goal_pcts = [
                    min(100.0, (g.current_value / g.target_value) * 100.0)
                    if g.target_value > 0
                    else 0.0
                    for g in p_root_goals
                ]
                overall_goal_pct = round(sum(goal_pcts) / len(goal_pcts), 1)
            else:
                overall_goal_pct = 0.0

            if p_tasks:
                week_pillar_pct = round((p_done / len(p_tasks)) * 100.0, 1)
            else:
                week_pillar_pct = overall_goal_pct

            pillar_progress[p.code] = week_pillar_pct
            pillar_details.append(
                {
                    "pillar_id": p.id,
                    "pillar_code": p.code,
                    "pillar_name": p.name,
                    "week_tasks_total": len(p_tasks),
                    "week_tasks_completed": p_done,
                    "week_completion_rate": week_pillar_pct,
                    "overall_goal_progress_percent": overall_goal_pct,
                }
            )

        return {
            "user_id": user_id,
            "week_start": period_start,
            "week_end": period_end,
            "period_start": str(period_start),
            "period_end": str(period_end),
            "total_tasks": total_tasks,
            "completed_tasks": completed_count,
            "incomplete_tasks": incomplete_count,
            "completion_rate": completion_rate,
            "hard_habits_total": len(hard_habits_all),
            "hard_habits_completed": len(hard_habits_done),
            "hard_habit_completion_rate": hard_habit_completion_rate,
            "delayed_milestones_count": delayed_milestones_count,
            "delayed_milestones": delayed_milestones,
            "tasks_with_evidence_count": len(task_ids_with_any_evidence),
            "accepted_evidence_tasks_count": len(task_ids_with_accepted_evidence),
            "evidence_coverage_rate": evidence_coverage_rate,
            "evidence_rate": evidence_coverage_rate,
            "reasons_breakdown": reasons_breakdown,
            "unspecified_reason_count": unspecified_reason_count,
            "dominant_incomplete_reason": dominant_incomplete_reason,
            "pillar_progress": pillar_progress,
            "pillar_details": pillar_details,
        }

    def upsert_weekly_review(
        self,
        session: Session,
        *,
        user_id: int,
        period_start: date,
        period_end: date,
        ai_feedback: Optional[str] = None,
        review_type: str = "weekly",
    ) -> Review:
        """
        Tính toán số liệu Weekly Review và lưu/cập nhật vào bảng `reviews` (idempotent theo kỳ).
        """
        metrics = self.get_weekly_review_metrics(
            session,
            user_id=user_id,
            period_start=period_start,
            period_end=period_end,
        )
        serializable_summary = {
            k: (str(v) if isinstance(v, date) else v)
            for k, v in metrics.items()
        }
        summary_json = json.dumps(serializable_summary, ensure_ascii=False)

        existing = session.exec(
            select(Review)
            .where(Review.user_id == user_id)
            .where(Review.review_type == review_type)
            .where(Review.period_start == period_start)
            .where(Review.period_end == period_end)
        ).first()

        if existing:
            existing.completion_rate = metrics["completion_rate"]
            existing.evidence_rate = metrics["evidence_rate"]
            existing.summary_stats_json = summary_json
            if ai_feedback is not None:
                existing.ai_feedback = ai_feedback
            session.add(existing)
            session.commit()
            session.refresh(existing)
            return existing

        new_review = Review(
            user_id=user_id,
            review_type=review_type,
            period_start=period_start,
            period_end=period_end,
            completion_rate=metrics["completion_rate"],
            evidence_rate=metrics["evidence_rate"],
            summary_stats_json=summary_json,
            ai_feedback=ai_feedback,
        )
        session.add(new_review)
        session.commit()
        session.refresh(new_review)
        return new_review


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