from datetime import date
from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select
from app.core.db import get_session
from app.core.security import get_current_user
from app.models import User, Task
from app.schemas import APIResponse, TaskProgressUpdateRequest
from app.services.progress import recalculate_goal_tree_progress, build_task_lineage_breadcrumb

router = APIRouter(prefix="/tasks", tags=["4. Tasks & Bottom-Up Progress"])

@router.get("/today", response_model=APIResponse)
def get_today_tasks(
    target_date: date = date.today(),
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    tasks = session.exec(
        select(Task).where(Task.user_id == current_user.id, Task.due_date == target_date)
    ).all()
    return APIResponse(data=[
        {
            **t.model_dump(),
            "lineage": build_task_lineage_breadcrumb(session, t)
        }
        for t in tasks
    ])

@router.post("/{task_id}/progress", response_model=APIResponse)
def update_task_progress(
    task_id: int,
    payload: TaskProgressUpdateRequest,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    task = session.get(Task, task_id)
    if not task or task.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy nhiệm vụ")

    task.completed_value = payload.completed_value
    task.status = payload.status
    if payload.incomplete_reason_type:
        task.incomplete_reason_type = payload.incomplete_reason_type
        task.incomplete_reason_note = payload.incomplete_reason_note

    session.add(task)
    session.commit()

    # Cộng dồn tiến độ tự động lên Goal Tuần -> Tháng -> Năm
    updated_goals = recalculate_goal_tree_progress(session, task.goal_id)

    # Nếu hoàn thành sớm -> tìm nhiệm vụ kế tiếp để gợi ý mở khóa
    next_available_task = None
    if task.status == "completed":
        nxt = session.exec(
            select(Task).where(
                Task.user_id == current_user.id,
                Task.goal_id == task.goal_id,
                Task.status == "pending",
                Task.id != task.id
            )
        ).first()
        if nxt:
            next_available_task = {"id": nxt.id, "title": nxt.title, "due_date": str(nxt.due_date)}

    return APIResponse(data={
        "task_id": task.id,
        "status": task.status,
        "completed_value": task.completed_value,
        "updated_parent_goals_progress": updated_goals,
        "next_unlocked_task": next_available_task
    })
