import json
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select
from app.core.db import get_session
from app.core.security import get_current_user
from app.models import User, Goal, Task, PlanRevision, Pillar
from app.schemas import APIResponse, GoalCreateRequest, GoalReviseRequest
from app.services.planner import decompose_goal_python
from app.services.progress import get_Goal_Tree_Nested, build_task_lineage_breadcrumb

router = APIRouter(tags=["3. Goals, Lock/Revise & Catalog Dashboard"])

@router.post("/goals", response_model=APIResponse)
def create_and_decompose_goal(
    payload: GoalCreateRequest,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    result = decompose_goal_python(session, current_user, payload)
    return APIResponse(data=result)

@router.get("/goals/tree", response_model=APIResponse)
def get_all_goal_trees(
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    root_goals = session.exec(
        select(Goal).where(Goal.user_id == current_user.id, Goal.parent_id == None)
    ).all()
    trees = [get_Goal_Tree_Nested(session, g) for g in root_goals]
    return APIResponse(data=trees)

@router.post("/goals/{goal_id}/lock", response_model=APIResponse)
def lock_goal_plan(
    goal_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    goal = session.get(Goal, goal_id)
    if not goal or goal.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy mục tiêu")
    if goal.is_locked:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Mục tiêu đã được khóa trước đó")

    snapshot = get_Goal_Tree_Nested(session, goal)
    goal.is_locked = True
    session.add(goal)

    children = session.exec(select(Goal).where(Goal.user_id == current_user.id, Goal.parent_id == goal.id)).all()
    for c in children:
        c.is_locked = True
        session.add(c)

    revision = PlanRevision(
        goal_id=goal.id,
        user_id=current_user.id,
        version=goal.version,
        reason="Khởi tạo và khóa phiên bản mục tiêu gốc",
        previous_snapshot_json="{}",
        new_snapshot_json=json.dumps(snapshot, ensure_ascii=False)
    )
    session.add(revision)
    session.commit()
    return APIResponse(data={
        "goal_id": goal.id,
        "is_locked": goal.is_locked,
        "version": goal.version,
        "message": "Đã khóa mục tiêu và lưu phiên bản gốc vào Plan_Revisions."
    })

@router.put("/goals/{goal_id}", response_model=APIResponse)
def update_unlocked_goal(
    goal_id: int,
    payload: GoalCreateRequest,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    goal = session.get(Goal, goal_id)
    if not goal or goal.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy mục tiêu")
    if goal.is_locked:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Mục tiêu đã khóa! Vui lòng gọi POST /goals/{id}/revise kèm lý do thay đổi."
        )
    goal.title = payload.title
    goal.target_value = payload.target_value
    goal.deadline = payload.deadline
    goal.is_hard_habit = payload.is_hard_habit
    session.add(goal)
    session.commit()
    return APIResponse(data={"goal_id": goal.id, "title": goal.title})

@router.post("/goals/{goal_id}/revise", response_model=APIResponse)
def revise_locked_goal(
    goal_id: int,
    payload: GoalReviseRequest,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    goal = session.get(Goal, goal_id)
    if not goal or goal.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy mục tiêu")

    old_snapshot = get_Goal_Tree_Nested(session, goal)
    if payload.new_title is not None:
        goal.title = payload.new_title
    if payload.new_target_value is not None:
        goal.target_value = payload.new_target_value
    if payload.new_deadline is not None:
        goal.deadline = payload.new_deadline

    goal.version += 1
    session.add(goal)
    session.flush()

    new_snapshot = get_Goal_Tree_Nested(session, goal)
    rev = PlanRevision(
        goal_id=goal.id,
        user_id=current_user.id,
        version=goal.version,
        reason=payload.reason,
        previous_snapshot_json=json.dumps(old_snapshot, ensure_ascii=False),
        new_snapshot_json=json.dumps(new_snapshot, ensure_ascii=False)
    )
    session.add(rev)
    session.commit()
    return APIResponse(data={
        "goal_id": goal.id,
        "new_version": goal.version,
        "reason": payload.reason,
        "target_value": goal.target_value,
        "deadline": str(goal.deadline)
    })

@router.get("/goals/{goal_id}/revisions", response_model=APIResponse)
def list_goal_revisions(
    goal_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    revs = session.exec(
        select(PlanRevision).where(
            PlanRevision.goal_id == goal_id,
            PlanRevision.user_id == current_user.id
        )
    ).all()
    return APIResponse(data=[
        {
            "id": r.id,
            "version": r.version,
            "reason": r.reason,
            "confirmed_at": r.confirmed_at.isoformat()
        }
        for r in revs
    ])

@router.get("/dashboard", response_model=APIResponse)
def get_dashboard(
    target_date: date = date.today(),
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """
    Dashboard thông minh:
    - Sắp xếp mọi nhiệm vụ hôm nay theo thứ tự ưu tiên: Hard Habit (is_hard_habit=True, priority_rank=1) LUÔN HIỆN LÊN ĐẦU.
    - Nhóm nhiệm vụ theo từng mục Catalog (tasks_by_catalog) với Hard Habit được ghim trên cùng của Catalog đó.
    """
    today_tasks = session.exec(
        select(Task).where(Task.user_id == current_user.id, Task.due_date == target_date)
    ).all()

    # Sắp xếp: Hard Habit (True -> 0, False -> 1), sau đó theo priority_rank (1 -> 2 -> 3), rồi theo id
    today_tasks_sorted = sorted(
        today_tasks,
        key=lambda x: (0 if x.is_hard_habit else 1, x.priority_rank, x.id or 0)
    )

    tasks_with_lineage = []
    catalog_tasks_map: dict[int, list[dict]] = {}

    for t in today_tasks_sorted:
        breadcrumb = build_task_lineage_breadcrumb(session, t)
        pillar_node = next((b for b in breadcrumb if b.get("type") == "pillar"), None)
        cat_id = pillar_node["id"] if pillar_node else 1
        cat_name = pillar_node["title"] if pillar_node else "Danh mục chung"

        item_dict = {
            "id": t.id,
            "title": t.title,
            "due_date": str(t.due_date),
            "status": t.status,
            "is_hard_habit": t.is_hard_habit,
            "priority_rank": t.priority_rank,
            "pinned_badge": "📌 HARD HABIT (BẮT BUỘC)" if t.is_hard_habit else None,
            "target_value": t.target_value,
            "completed_value": t.completed_value,
            "unit": t.unit,
            "estimated_minutes": t.estimated_minutes,
            "requires_evidence": t.requires_evidence,
            "catalog_id": cat_id,
            "catalog_name": cat_name,
            "lineage_breadcrumb": breadcrumb
        }
        tasks_with_lineage.append(item_dict)
        catalog_tasks_map.setdefault(cat_id, []).append(item_dict)

    pillars = session.exec(select(Pillar).where((Pillar.user_id == None) | (Pillar.user_id == current_user.id))).all()
    pillar_progress = []
    tasks_by_catalog = []

    for p in pillars:
        y_goals = session.exec(
            select(Goal).where(
                Goal.user_id == current_user.id,
                Goal.pillar_id == p.id,
                Goal.parent_id == None
            )
        ).all()
        if y_goals:
            pcts = [min(100.0, (g.current_value / g.target_value) * 100) if g.target_value > 0 else 0.0 for g in y_goals]
            avg_pct = round(sum(pcts) / len(pcts), 1)
        else:
            avg_pct = 0.0

        cat_tasks = catalog_tasks_map.get(p.id, [])
        pillar_progress.append({
            "pillar_id": p.id,
            "pillar_name": p.name,
            "goals_count": len(y_goals),
            "progress_percent": avg_pct,
            "hard_habits_today_count": sum(1 for ct in cat_tasks if ct["is_hard_habit"])
        })
        tasks_by_catalog.append({
            "catalog_id": p.id,
            "catalog_name": p.name,
            "pinned_hard_habits": [ct for ct in cat_tasks if ct["is_hard_habit"]],
            "regular_tasks": [ct for ct in cat_tasks if not ct["is_hard_habit"]],
            "all_sorted_tasks": cat_tasks
        })

    return APIResponse(data={
        "date": str(target_date),
        "today_tasks": tasks_with_lineage,
        "tasks_by_catalog": tasks_by_catalog,
        "pillar_progress": pillar_progress
    })
