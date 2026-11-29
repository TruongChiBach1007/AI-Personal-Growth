from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select
from app.core.db import get_session
from app.core.security import get_current_user
from app.models import User, Task
from app.schemas import APIResponse, TaskProgressUpdateRequest
from app.services.progress import recalculate_goal_tree_progress, build_task_lineage_breadcrumb

router = APIRouter(prefix="/tasks", tags=["4. Tasks, Hard Habit Pinning & Progress"])


@router.get("/today", response_model=APIResponse)
def get_today_tasks(
    target_date: date = date.today(),
    catalog_id: Optional[int] = None,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """
    Lấy danh sách nhiệm vụ trong ngày:
    - Các nhiệm vụ Hard Habit (is_hard_habit=True, VD: lịch tập Gym) luôn được ưu tiên đẩy lên đầu danh sách.
    - Có thể lọc riêng theo từng mục Catalog (catalog_id).
    """
    tasks = session.exec(
        select(Task).where(Task.user_id == current_user.id, Task.due_date == target_date)
    ).all()

    tasks_sorted = sorted(
        tasks,
        key=lambda x: (0 if x.is_hard_habit else 1, x.priority_rank, x.id or 0),
    )

    result = []
    for t in tasks_sorted:
        lineage = build_task_lineage_breadcrumb(session, t)
        pillar_node = next((b for b in lineage if b.get("type") == "pillar"), None)
        cat_id = pillar_node["id"] if pillar_node else 1
        if catalog_id is not None and cat_id != catalog_id:
            continue
        result.append(
            {
                **t.model_dump(),
                "catalog_id": cat_id,
                "catalog_name": pillar_node["title"] if pillar_node else "Danh mục chung",
                "pinned_top": t.is_hard_habit,
                "lineage": lineage,
            }
        )
    return APIResponse(data=result)


@router.put("/{task_id}/toggle-hard-habit", response_model=APIResponse)
def toggle_task_hard_habit(
    task_id: int,
    is_hard_habit: bool = True,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """
    Người dùng tùy chọn bật/tắt chế độ Hard Habit (việc bắt buộc phải làm trong ngày) cho bất kỳ task nào.
    Khi bật, task sẽ được ghim lên đầu mục Catalog đó (priority_rank = 1).
    """
    task = session.get(Task, task_id)
    if not task or task.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy nhiệm vụ"
        )

    task.is_hard_habit = is_hard_habit
    task.priority_rank = 1 if is_hard_habit else 3
    if is_hard_habit and not task.title.startswith("📌"):
        task.title = f"📌 [HARD HABIT] {task.title}"
    elif not is_hard_habit and task.title.startswith("📌 [HARD HABIT] "):
        task.title = task.title.replace("📌 [HARD HABIT] ", "", 1)

    session.add(task)
    session.commit()
    session.refresh(task)
    return APIResponse(
        data={
            "task_id": task.id,
            "title": task.title,
            "is_hard_habit": task.is_hard_habit,
            "priority_rank": task.priority_rank,
        }
    )


@router.post("/{task_id}/progress", response_model=APIResponse)
def update_task_progress(
    task_id: int,
    payload: TaskProgressUpdateRequest,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    task = session.get(Task, task_id)
    if not task or task.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy nhiệm vụ"
        )

    task.completed_value = payload.completed_value
    task.status = payload.status
    if payload.incomplete_reason_type:
        task.incomplete_reason_type = payload.incomplete_reason_type
        task.incomplete_reason_note = payload.incomplete_reason_note

    session.add(task)
    session.commit()

    updated_goals = recalculate_goal_tree_progress(
        session,
        task.goal_id,
        task_id=task.id,
        source="web",
        note=f"Cập nhật tiến độ task #{task.id} ({task.status}): {task.completed_value}/{task.target_value} {task.unit}",
    )

    next_available_task = None
    if task.status == "completed":
        nxt = session.exec(
            select(Task).where(
                Task.user_id == current_user.id,
                Task.goal_id == task.goal_id,
                Task.status == "pending",
                Task.id != task.id,
            )
        ).first()
        if nxt:
            next_available_task = {
                "id": nxt.id,
                "title": nxt.title,
                "due_date": str(nxt.due_date),
            }

    return APIResponse(
        data={
            "task_id": task.id,
            "status": task.status,
            "completed_value": task.completed_value,
            "updated_parent_goals_progress": updated_goals,
            "next_unlocked_task": next_available_task,
        }
    )