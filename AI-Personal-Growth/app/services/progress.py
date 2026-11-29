from typing import Any, Optional
from sqlmodel import Session
from app.models import Goal, Task
from app import crud


def recalculate_goal_tree_progress(
    session: Session,
    leaf_goal_id: int,
    *,
    task_id: Optional[int] = None,
    source: str = "web",
    note: Optional[str] = None,
) -> dict[str, float]:
    """
    Cộng dồn tiến độ từ dưới lên (Bottom-up) qua 4 cấp:
    Task -> Goal Ngày -> Goal Tuần -> Goal Tháng -> Goal Năm
    đồng thời lưu lịch sử vào bảng `progress`.
    """
    return crud.progress.recalculate_and_log_bottom_up(
        session,
        leaf_goal_id=leaf_goal_id,
        task_id=task_id,
        source=source,
        note=note,
    )


def build_task_lineage_breadcrumb(session: Session, task: Task) -> list[dict[str, Any]]:
    """
    Truy xuất nguồn gốc từ Trụ cột -> Goal Năm -> Goal Tháng -> Goal Tuần -> (Goal Ngày) -> Task.
    """
    return crud.task.build_lineage_breadcrumb(session, task)


def get_Goal_Tree_Nested(session: Session, root_goal: Goal) -> dict[str, Any]:
    """
    Lấy cây mục tiêu đa cấp bằng Recursive CTE từ tầng CRUD.
    """
    if root_goal.id is not None:
        tree = crud.goal.get_goal_tree_cte(session, root_goal.id)
        if tree is not None:
            return tree

    pct = (
        round((root_goal.current_value / root_goal.target_value) * 100.0, 1)
        if root_goal.target_value > 0
        else 0.0
    )
    return {
        "id": root_goal.id,
        "title": root_goal.title,
        "level": root_goal.level,
        "goal_type": root_goal.goal_type,
        "target_value": root_goal.target_value,
        "current_value": root_goal.current_value,
        "unit": root_goal.unit,
        "progress_percent": min(100.0, pct),
        "is_locked": root_goal.is_locked,
        "version": root_goal.version,
        "deadline": str(root_goal.deadline),
        "children": [],
        "tasks": [],
    }