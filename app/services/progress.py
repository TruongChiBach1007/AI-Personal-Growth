from datetime import date
from typing import Any
from sqlmodel import Session, select
from app.models import Goal, Task, Pillar

def recalculate_goal_tree_progress(session: Session, leaf_goal_id: int) -> dict[str, float]:
    """
    Cộng dồn tiến độ từ dưới lên (Bottom-up):
    Task -> Goal Tuần -> Goal Tháng -> Goal Năm.
    """
    updated_map: dict[str, float] = {}
    current_goal = session.get(Goal, leaf_goal_id)
    if not current_goal:
        return updated_map

    # 1. Tính tiến độ của Goal trực tiếp chứa các Task (thường là Goal Tuần)
    tasks = session.exec(select(Task).where(Task.goal_id == current_goal.id)).all()
    if tasks:
        total_target = sum(t.target_value for t in tasks) or 1.0
        total_done = sum(min(t.completed_value, t.target_value) for t in tasks if t.status == "completed" or t.completed_value > 0)
        ratio = min(1.0, total_done / total_target)
        current_goal.current_value = round(current_goal.target_value * ratio, 2)
        if ratio >= 1.0:
            current_goal.status = "completed"
        session.add(current_goal)
        session.flush()
        updated_map[f"goal_{current_goal.id}_{current_goal.level}"] = round(ratio * 100, 1)

    # 2. Đệ quy ngược lên các Goal cha (Tháng -> Năm)
    parent_id = current_goal.parent_id
    while parent_id is not None:
        parent_goal = session.get(Goal, parent_id)
        if not parent_goal:
            break
        children = session.exec(select(Goal).where(Goal.parent_id == parent_goal.id)).all()
        if children:
            ratios = [min(1.0, (c.current_value / c.target_value) if c.target_value > 0 else 0.0) for c in children]
            avg_ratio = sum(ratios) / len(ratios)
            parent_goal.current_value = round(parent_goal.target_value * avg_ratio, 2)
            if avg_ratio >= 1.0:
                parent_goal.status = "completed"
            session.add(parent_goal)
            session.flush()
            updated_map[f"goal_{parent_goal.id}_{parent_goal.level}"] = round(avg_ratio * 100, 1)
        parent_id = parent_goal.parent_id

    session.commit()
    return updated_map

def build_task_lineage_breadcrumb(session: Session, task: Task) -> list[dict[str, Any]]:
    """
    Truy xuất nguồn gốc từ Task -> Goal Tuần -> Goal Tháng -> Goal Năm -> Trụ cột.
    """
    chain: list[dict[str, Any]] = [
        {"type": "task", "id": task.id, "title": task.title, "status": task.status}
    ]
    curr_goal_id = task.goal_id
    pillar_id = None
    while curr_goal_id is not None:
        g = session.get(Goal, curr_goal_id)
        if not g:
            break
        pct = round((g.current_value / g.target_value) * 100, 1) if g.target_value > 0 else 0.0
        chain.append({
            "type": f"goal_{g.level}",
            "id": g.id,
            "title": g.title,
            "progress_percent": min(100.0, pct)
        })
        pillar_id = g.pillar_id
        curr_goal_id = g.parent_id

    if pillar_id is not None:
        pillar = session.get(Pillar, pillar_id)
        if pillar:
            chain.append({"type": "pillar", "id": pillar.id, "title": pillar.name, "code": pillar.code})

    chain.reverse()  # Để thứ tự từ Trụ cột -> Năm -> Tháng -> Tuần -> Task hôm nay
    return chain

def get_Goal_Tree_Nested(session: Session, root_goal: Goal) -> dict[str, Any]:
    pct = round((root_goal.current_value / root_goal.target_value) * 100, 1) if root_goal.target_value > 0 else 0.0
    node = {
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
        "tasks": []
    }
    tasks = session.exec(select(Task).where(Task.goal_id == root_goal.id)).all()
    node["tasks"] = [
        {
            "id": t.id,
            "title": t.title,
            "due_date": str(t.due_date),
            "status": t.status,
            "target_value": t.target_value,
            "completed_value": t.completed_value,
            "unit": t.unit
        }
        for t in tasks
    ]
    children = session.exec(select(Goal).where(Goal.parent_id == root_goal.id)).all()
    for child in children:
        node["children"].append(get_Goal_Tree_Nested(session, child))
    return node
