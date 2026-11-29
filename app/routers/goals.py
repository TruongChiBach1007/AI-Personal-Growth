import calendar
import json
from datetime import date, timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select
from app.core.db import get_session
from app.core.security import get_current_user
from app.models import User, Goal, Task, PlanRevision, Pillar
from app.schemas import APIResponse, GoalCreateRequest, GoalReviseRequest
from app.services.planner import decompose_goal_python
from app.services.progress import get_Goal_Tree_Nested, build_task_lineage_breadcrumb, recalculate_goal_tree_progress

router = APIRouter(tags=["3. Goals, Lock/Revise & Interactive Web Widgets"])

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


@router.delete("/goals/{goal_id}", response_model=APIResponse)
def delete_goal_tree(
    goal_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Xóa mục tiêu (cùng toàn bộ mục tiêu con và nhiệm vụ ngày qua FK ON DELETE CASCADE)."""
    from sqlalchemy import delete as sa_delete

    goal = session.get(Goal, goal_id)
    if not goal or goal.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy mục tiêu")

    # Thu thập danh sách ID theo thứ tự từ lá lên gốc để xóa sạch không gây SAWarning khi bật FK CASCADE
    ordered_ids: list[int] = []

    def _collect_ids(gid: int) -> None:
        child_ids = session.exec(select(Goal.id).where(Goal.user_id == current_user.id, Goal.parent_id == gid)).all()
        for cid in child_ids:
            if cid is not None:
                _collect_ids(cid)
        ordered_ids.append(gid)

    _collect_ids(goal_id)
    session.exec(sa_delete(Task).where(Task.goal_id.in_(ordered_ids)))
    for gid in ordered_ids:
        session.exec(sa_delete(Goal).where(Goal.id == gid, Goal.user_id == current_user.id))
    session.commit()
    return APIResponse(data={"deleted_goal_id": goal_id, "deleted_nodes_count": len(ordered_ids)})

def _compute_weighted_day_progress(tasks: list[Task]) -> tuple[float, list[dict]]:
    """
    Tính tỷ trọng (weight_percent) của từng task trong To-do list ngày dựa trên thời lượng/độ ưu tiên
    (Hard Habit có hệ số 1.5x, task thường 1.0x), và trả về tổng % hoàn thành của cả ngày.
    """
    if not tasks:
        return 0.0, []
    raw_weights = []
    for t in tasks:
        base_min = max(15, t.estimated_minutes or 45)
        multiplier = 1.5 if t.is_hard_habit else 1.0
        raw_weights.append(base_min * multiplier)
    total_w = sum(raw_weights) or 1.0

    enriched = []
    total_progress = 0.0
    for t, rw in zip(tasks, raw_weights):
        weight_pct = round((rw / total_w) * 100.0, 1)
        is_done = (t.status == "completed")
        if is_done:
            total_progress += (rw / total_w) * 100.0
        enriched.append({
            "task": t,
            "weight_percent": weight_pct,
            "is_done": is_done
        })
    return round(min(100.0, total_progress), 1), enriched

@router.get("/dashboard", response_model=APIResponse)
def get_dashboard(
    target_date: date = date.today(),
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    today_tasks = session.exec(
        select(Task).where(Task.user_id == current_user.id, Task.due_date == target_date)
    ).all()

    today_tasks_sorted = sorted(
        today_tasks,
        key=lambda x: (0 if x.is_hard_habit else 1, x.priority_rank, x.id or 0)
    )

    daily_progress_pct, weighted_items = _compute_weighted_day_progress(today_tasks_sorted)

    tasks_with_lineage = []
    catalog_tasks_map: dict[int, list[dict]] = {}

    for item in weighted_items:
        t = item["task"]
        breadcrumb = build_task_lineage_breadcrumb(session, t)
        pillar_node = next((b for b in breadcrumb if b.get("type") == "pillar"), None)
        cat_id = pillar_node["id"] if pillar_node else 1
        cat_name = pillar_node["title"] if pillar_node else "Danh mục chung"

        item_dict = {
            "id": t.id,
            "title": t.title,
            "due_date": str(t.due_date),
            "status": t.status,
            "is_done": item["is_done"],
            "weight_percent": item["weight_percent"],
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
        "daily_progress_percent": daily_progress_pct,
        "completed_tasks_count": sum(1 for x in tasks_with_lineage if x["is_done"]),
        "total_tasks_count": len(tasks_with_lineage),
        "today_tasks": tasks_with_lineage,
        "tasks_by_catalog": tasks_by_catalog,
        "pillar_progress": pillar_progress
    })

@router.get("/dashboard/contributions", response_model=APIResponse)
def get_monthly_github_contributions(
    year: int = date.today().year,
    month: int = date.today().month,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """
    [MỤC 2] Bảng Contribution kiểu GitHub cho ĐÚNG 1 THÁNG (có nút Back/Forward sang các tháng cũ/mới):
    - Tính tỷ lệ hoàn thành To-do list của từng ngày trong tháng đó.
    - Chia độ đậm màu xanh theo chuẩn 5 mức của GitHub (level 0 -> level 4):
      + Level 0 (0%): #ebedf0 (Xám nhạt)
      + Level 1 (1% - 25%): #9be9a8 (Xanh lá nhạt)
      + Level 2 (26% - 50%): #40c463 (Xanh lá vừa)
      + Level 3 (51% - 79%): #30a14e (Xanh lá đậm)
      + Level 4 (80% - 100%): #216e39 (Xanh lá cực đậm)
    - Khi Back lại các tháng cũ, toàn bộ lịch sử chấm xanh trong DB vẫn giữ nguyên.
    """
    _, last_day = calendar.monthrange(year, month)
    start_d = date(year, month, 1)
    end_d = date(year, month, last_day)

    tasks_in_month = session.exec(
        select(Task).where(
            Task.user_id == current_user.id,
            Task.due_date >= start_d,
            Task.due_date <= end_d
        )
    ).all()

    tasks_by_day: dict[date, list[Task]] = {}
    for t in tasks_in_month:
        tasks_by_day.setdefault(t.due_date, []).append(t)

    days_grid = []
    active_days_count = 0
    total_completed_tasks = 0

    for d_num in range(1, last_day + 1):
        curr_d = date(year, month, d_num)
        day_tasks = tasks_by_day.get(curr_d, [])
        pct, _ = _compute_weighted_day_progress(day_tasks)
        done_cnt = sum(1 for dt in day_tasks if dt.status == "completed")
        total_completed_tasks += done_cnt

        if pct == 0:
            lvl = 0
            hex_color = "#ebedf0"
        elif pct <= 25:
            lvl = 1
            hex_color = "#9be9a8"
        elif pct <= 50:
            lvl = 2
            hex_color = "#40c463"
        elif pct < 80:
            lvl = 3
            hex_color = "#30a14e"
        else:
            lvl = 4
            hex_color = "#216e39"

        if pct > 0:
            active_days_count += 1

        days_grid.append({
            "date": str(curr_d),
            "day": d_num,
            "weekday_index": curr_d.weekday(),  # 0=Mon ... 6=Sun
            "weekday_label": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][curr_d.weekday()],
            "completion_percent": pct,
            "completed_count": done_cnt,
            "total_count": len(day_tasks),
            "intensity_level": lvl,
            "hex_color": hex_color
        })

    # Tính tháng trước và tháng sau cho nút Back / Forward
    prev_year, prev_month = (year - 1, 12) if month == 1 else (year, month - 1)
    next_year, next_month = (year + 1, 1) if month == 12 else (year, month + 1)

    return APIResponse(data={
        "year": year,
        "month": month,
        "month_label": f"Tháng {month:02d}/{year}",
        "first_weekday_offset": start_d.weekday(),
        "total_days_in_month": last_day,
        "active_green_days": active_days_count,
        "total_completed_tasks_in_month": total_completed_tasks,
        "navigation": {
            "prev": {"year": prev_year, "month": prev_month},
            "next": {"year": next_year, "month": next_month}
        },
        "days": days_grid
    })

@router.get("/dashboard/timeframe-chain", response_model=APIResponse)
def get_four_connected_timeframe_boxes(
    target_date: date = date.today(),
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """
    [MỤC 3] 4 Bảng hình chữ nhật nối với nhau: NGÀY -> TUẦN -> THÁNG -> NĂM
    - Mỗi khung thời gian là 1 bảng To-do / Mục tiêu có danh sách mục, trạng thái tick và thanh tiến độ % ở đáy.
    - Khi user tick hoàn thành việc ở bảng NGÀY, tiến độ tự động truyền dẫn sang bảng TUẦN -> THÁNG -> NĂM.
    """
    # 1. Bảng NGÀY (Daily Box)
    day_tasks = session.exec(
        select(Task).where(Task.user_id == current_user.id, Task.due_date == target_date)
    ).all()
    day_tasks_sorted = sorted(day_tasks, key=lambda x: (0 if x.is_hard_habit else 1, x.priority_rank, x.id or 0))
    day_pct, day_weighted = _compute_weighted_day_progress(day_tasks_sorted)

    day_box = {
        "timeframe": "day",
        "title": "1. BẢNG NGÀY (HÔM NAY)",
        "subtitle": target_date.strftime("%d/%m/%Y"),
        "progress_percent": day_pct,
        "items": [
            {
                "id": w["task"].id,
                "title": w["task"].title,
                "is_done": w["is_done"],
                "weight_percent": w["weight_percent"],
                "progress_text": f"{w['task'].completed_value:g}/{w['task'].target_value:g} {w['task'].unit}",
                "is_hard_habit": w["task"].is_hard_habit
            }
            for w in day_weighted
        ]
    }

    # 2. Bảng TUẦN (Weekly Box)
    all_goals = session.exec(select(Goal).where(Goal.user_id == current_user.id)).all()
    week_goals = [g for g in all_goals if g.level in ("week", "sprint")]
    month_goals = [g for g in all_goals if g.level == "month"]
    year_goals = [g for g in all_goals if g.level == "year" or g.parent_id is None]

    def _format_goal_box(tf_code: str, box_title: str, subtitle: str, goals_list: list[Goal]) -> dict:
        if not goals_list:
            return {
                "timeframe": tf_code,
                "title": box_title,
                "subtitle": subtitle,
                "progress_percent": 0.0,
                "items": []
            }
        items = []
        pcts = []
        for g in sorted(goals_list, key=lambda x: (0 if x.is_hard_habit else 1, x.id or 0))[:8]:
            g_pct = round(min(100.0, (g.current_value / g.target_value) * 100.0), 1) if g.target_value > 0 else 0.0
            pcts.append(g_pct)
            items.append({
                "id": g.id,
                "title": g.title,
                "is_done": g_pct >= 100.0 or g.status == "completed",
                "item_progress_percent": g_pct,
                "progress_text": f"{g.current_value:g}/{g.target_value:g} {g.unit} ({g_pct}%)",
                "is_hard_habit": g.is_hard_habit
            })
        overall_pct = round(sum(pcts) / len(pcts), 1) if pcts else 0.0
        return {
            "timeframe": tf_code,
            "title": box_title,
            "subtitle": subtitle,
            "progress_percent": overall_pct,
            "items": items
        }

    week_box = _format_goal_box("week", "2. BẢNG TUẦN", "Mục tiêu tuần hiện tại", week_goals)
    month_box = _format_goal_box("month", "3. BẢNG THÁNG", f"Tháng {target_date.month:02d}/{target_date.year}", month_goals)
    year_box = _format_goal_box("year", "4. BẢNG NĂM", f"Chiến lược Năm {target_date.year}", year_goals)

    return APIResponse(data={
        "target_date": str(target_date),
        "chain": [day_box, week_box, month_box, year_box]
    })

@router.post("/dashboard/seed-demo", response_model=APIResponse)
def seed_rich_interactive_demo(
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """
    Tạo nhanh bộ dữ liệu mẫu (nhiệm vụ hôm nay + lịch sử chấm xanh tháng hiện tại và tháng trước + cây Ngày->Tuần->Tháng->Năm)
    để user mở Web lên là thấy ngay cả 3 mục hoạt động rực rỡ.
    """
    existing_tasks = session.exec(select(Task).where(Task.user_id == current_user.id)).all()
    if len(existing_tasks) >= 5:
        return APIResponse(data={"message": "Dữ liệu demo đã sẵn sàng!", "tasks_count": len(existing_tasks)})

    today = date.today()
    end_year = today + timedelta(days=360)

    # 1. Tạo Hard Habit: Tập Gym 5 buổi/tuần
    decompose_goal_python(session, current_user, GoalCreateRequest(
        pillar_id=3,
        title="Đi tập Gym 5 buổi/tuần",
        goal_type="habit",
        target_value=260,
        unit="buổi",
        frequency_per_week=5,
        is_hard_habit=True,
        start_date=today,
        deadline=end_year
    ))

    # 2. Tạo Mục tiêu đọc sách
    decompose_goal_python(session, current_user, GoalCreateRequest(
        pillar_id=2,
        title="Đọc 48 quyển sách AI & Công nghệ",
        goal_type="measurable",
        target_value=48,
        unit="quyển",
        is_hard_habit=False,
        daily_throughput_limit=50,
        start_date=today,
        deadline=end_year
    ))

    # 3. Tạo Mục tiêu Dự án phần mềm
    g_proj = decompose_goal_python(session, current_user, GoalCreateRequest(
        pillar_id=1,
        title="Hoàn thiện dự án AI Personal OS",
        goal_type="project",
        target_value=3,
        unit="milestone",
        is_hard_habit=False,
        start_date=today,
        deadline=today + timedelta(days=30)
    ))

    # 4. Tạo dữ liệu lịch sử các ngày trước trong tháng này và tháng trước để bảng GitHub Contribution hiện màu xanh đa cấp độ
    sample_past_offsets = [
        (1, 1.0), (2, 0.75), (3, 0.4), (4, 1.0), (5, 0.25),
        (7, 0.9), (8, 0.6), (10, 1.0), (12, 0.35), (15, 0.85),
        (20, 1.0), (25, 0.5), (32, 0.9), (35, 0.4), (38, 1.0), (42, 0.7)
    ]
    for days_ago, ratio in sample_past_offsets:
        past_d = today - timedelta(days=days_ago)
        t1 = Task(
            user_id=current_user.id,
            goal_id=g_proj["year_goal_id"],
            title=f"Nhiệm vụ lịch sử ({past_d.strftime('%d/%m')}) #1",
            due_date=past_d,
            estimated_minutes=60,
            target_value=1.0,
            completed_value=1.0,
            status="completed"
        )
        session.add(t1)
        if ratio < 1.0:
            t2 = Task(
                user_id=current_user.id,
                goal_id=g_proj["year_goal_id"],
                title=f"Nhiệm vụ lịch sử ({past_d.strftime('%d/%m')}) #2",
                due_date=past_d,
                estimated_minutes=int(60 * (1 - ratio) / max(0.1, ratio)),
                target_value=1.0,
                completed_value=0.0,
                status="pending"
            )
            session.add(t2)

    session.commit()
    return APIResponse(data={"message": "Đã khởi tạo dữ liệu mẫu cho cả 3 bảng tương tác!"})
