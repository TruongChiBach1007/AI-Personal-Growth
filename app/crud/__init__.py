import json
from datetime import date
from typing import Any, Dict, List, Optional, Union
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


class CRUDProgress(CRUDBase[Progress]):
    def get_by_goal(self, session: Session, goal_id: int) -> List[Progress]:
        statement = (
            select(Progress)
            .where(Progress.goal_id == goal_id)
            .order_by(Progress.created_at.desc())
        )
        return list(session.exec(statement).all())


class CRUDPlanRevision(CRUDBase[PlanRevision]):
    def get_by_goal(self, session: Session, goal_id: int) -> List[PlanRevision]:
        statement = (
            select(PlanRevision)
            .where(PlanRevision.goal_id == goal_id)
            .order_by(PlanRevision.version.desc())
        )
        return list(session.exec(statement).all())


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