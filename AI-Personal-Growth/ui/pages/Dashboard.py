from html import escape

import streamlit as st

st.set_page_config(
    page_title="Nhiệm vụ hôm nay · AI Personal OS",
    page_icon="📋",
    layout="wide",
    initial_sidebar_state="expanded",
)

from ui import (
    render_greeting_streak_header,
    render_roadmap_card,
    require_login,
    setup_page,
)

setup_page()

if not require_login():
    st.stop()

api = st.session_state.api_client
user = st.session_state.get("user") or {}

try:
    tasks = api.get_today_tasks() or []
except Exception as exc:
    st.error(f"Không thể tải danh sách nhiệm vụ: {exc}")
    st.stop()

try:
    goals_data = api.get_goal_hierarchy_data() or {}
except Exception:
    goals_data = {}

try:
    tracker_data = api.get_monthly_tracker_data() or {}
except Exception:
    tracker_data = {}

ACCEPTED = "accepted"
EVIDENCE_TYPES = ["png", "jpg", "jpeg", "webp"]


def is_done(task: dict) -> bool:
    return task.get("status") == "completed"


# ---------- Style riêng cho các hàng nhiệm vụ tương tác (nền kem / sổ tay ấm áp) ----------
st.markdown(
    """
    <style>
    [data-testid="stHorizontalBlock"]:has(.nb-task-row-marker) {
        background: #fffdf8;
        border: 1px solid #dfd4b9;
        border-radius: 15px;
        padding: 0.72rem 0.95rem;
        margin: 0.45rem 0;
        transition: transform 0.15s ease, border-color 0.15s ease, box-shadow 0.15s ease;
    }
    [data-testid="stHorizontalBlock"]:has(.nb-task-row-marker):hover {
        transform: translateY(-1px);
        border-color: #b7a683;
        box-shadow: 0 5px 14px rgba(74, 58, 34, 0.08);
    }
    [data-testid="stHorizontalBlock"]:has(.nb-task-active-marker) {
        border: 1.8px solid #6c5b3e !important;
        box-shadow: 0 6px 16px rgba(108, 91, 62, 0.13) !important;
    }
    .nb-task-row-marker, .nb-task-active-marker { display: none; }
    .nb-task-cat {
        font-size: 0.72rem;
        font-weight: 700;
        color: #847864;
        display: flex;
        align-items: center;
        gap: 0.4rem;
        flex-wrap: wrap;
    }
    .nb-hard-badge {
        display: inline-flex;
        align-items: center;
        padding: 0.12rem 0.48rem;
        border-radius: 999px;
        background: #fce7cf;
        color: #9e5a16;
        font-size: 0.64rem;
        font-weight: 800;
    }
    .nb-task-title {
        color: #2b2318;
        font-weight: 750;
        font-size: 0.94rem;
        line-height: 1.38;
        margin-top: 2px;
    }
    .nb-task-title.done {
        color: #7b705e;
        text-decoration: line-through;
    }
    .nb-task-sub {
        color: #847864;
        font-size: 0.74rem;
        margin-top: 2px;
    }
    .nb-task-time {
        color: #847864;
        font-size: 0.77rem;
        font-weight: 650;
        text-align: right;
        white-space: nowrap;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------- Hộp thoại tải minh chứng ----------
@st.dialog("Xác nhận hoàn thành")
def evidence_dialog(task: dict) -> None:
    task_id = task["id"]
    st.markdown(f"**{escape(str(task.get('title', 'Nhiệm vụ')))}**")
    st.caption("Tải ảnh minh chứng để AI xác nhận. Khi được chấp nhận, nhiệm vụ sẽ chuyển sang ĐÃ XONG.")

    file = st.file_uploader(
        "Ảnh minh chứng",
        type=EVIDENCE_TYPES,
        key=f"ev_file_{task_id}",
        help="Tối đa 10 MB. Ảnh rõ nét, thấy rõ nội dung hoàn thành sẽ được chấp nhận nhanh hơn.",
    )

    if st.button(
        "Gửi minh chứng",
        type="primary",
        disabled=file is None,
        key=f"ev_send_{task_id}",
        use_container_width=True,
    ):
        with st.spinner("AI đang xác nhận minh chứng…"):
            try:
                res = api.upload_evidence(task_id, file)
            except Exception as exc:
                st.error(f"Không gửi được minh chứng: {exc}")
                return

        if res.get("status") == ACCEPTED:
            st.session_state["todo_flash"] = task.get("title", "Nhiệm vụ")
            st.rerun()

        st.warning("AI chưa chấp nhận minh chứng này.")
        if res.get("message"):
            st.caption(res["message"])
        st.info("Hãy tải lại ảnh rõ nét hơn và thử lại.")

    if not task.get("evidence_required"):
        st.divider()
        if st.button("Hoàn thành không cần minh chứng", key=f"no_ev_{task_id}", use_container_width=True):
            try:
                api.complete_task(task_id, task.get("target_value", 1.0))
            except Exception as exc:
                st.error(f"Không thể cập nhật nhiệm vụ: {exc}")
                return
            st.rerun()


# ---------- Giao diện chính ----------
render_greeting_streak_header(user, tasks, tracker_data)

if flash := st.session_state.pop("todo_flash", None):
    st.toast(f"Đã xác nhận: {flash}", icon="✅")

left_col, right_col = st.columns([1.72, 1], gap="large")

with left_col:
    with st.container(border=True):
        st.markdown('<span class="sand-panel-marker"></span><div class="sand-tape"></div>', unsafe_allow_html=True)
        done_count = sum(1 for t in tasks if is_done(t))
        total_count = len(tasks)
        st.markdown(
            f"""
            <div class="sand-header">
                <div class="sand-title">📋 Kế hoạch hôm nay.</div>
                <div class="sand-ring">
                    <span class="sand-ring-val">{done_count}/{total_count}</span>
                    <span class="sand-ring-lbl">việc</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if not tasks:
            st.markdown("#### Hôm nay chưa có nhiệm vụ")
            st.caption("Khi có kế hoạch mới từ AI Planner, các công việc cần thực hiện sẽ xuất hiện tại đây.")
            st.page_link("pages/AI_Planner.py", label="Mở AI Chuyên gia & Planner →", icon="🧠")
        else:
            first_pending_marked = False
            for task in tasks:
                tid = task.get("id")
                done = is_done(task)
                is_active = (not done) and (not first_pending_marked)
                if is_active:
                    first_pending_marked = True

                col_icon, col_body, col_time, col_action = st.columns(
                    [0.55, 4.4, 1.25, 1.45],
                    vertical_alignment="center",
                )

                with col_icon:
                    marker_html = '<span class="nb-task-row-marker"></span>'
                    if is_active:
                        marker_html += '<span class="nb-task-active-marker"></span>'
                    icon = "✅" if done else ("🔥" if task.get("is_hard_habit") else "📌")
                    st.markdown(f'{marker_html}<div class="plan-icon">{icon}</div>', unsafe_allow_html=True)

                with col_body:
                    pillar = escape(str(task.get("pillar", "Chưa phân loại")))
                    title = escape(str(task.get("title", "Nhiệm vụ chưa đặt tên")))
                    goal = escape(str(task.get("goal_parent", "Chưa liên kết mục tiêu")))
                    hard_tag = '<span class="nb-hard-badge">📌 HARD HABIT</span>' if task.get("is_hard_habit") else ""
                    title_cls = "nb-task-title done" if done else "nb-task-title"
                    st.markdown(
                        f'<div class="nb-task-cat">{pillar} {hard_tag}</div>'
                        f'<div class="{title_cls}">{title}</div>'
                        f'<div class="nb-task-sub">{goal}</div>',
                        unsafe_allow_html=True,
                    )

                with col_time:
                    minutes = int(task.get("estimated_minutes") or 0)
                    st.markdown(f'<div class="nb-task-time">🕒 ~{minutes} phút</div>', unsafe_allow_html=True)

                with col_action:
                    if done:
                        st.markdown(
                            '<div style="text-align:right"><span class="plan-badge-done">ĐÃ XONG</span></div>',
                            unsafe_allow_html=True,
                        )
                    elif is_active:
                        if st.button("Tiếp theo", type="primary", key=f"act_{tid}", use_container_width=True):
                            evidence_dialog(task)
                    else:
                        btn_label = "Minh chứng" if task.get("evidence_required") else "Thực hiện"
                        if st.button(btn_label, key=f"act_{tid}", use_container_width=True):
                            evidence_dialog(task)

with right_col:
    render_roadmap_card(
        goals_data=goals_data,
        tasks=tasks,
        main_goal_text=str(user.get("main_goal") or ""),
    )
    st.markdown("<div style='height:0.4rem'></div>", unsafe_allow_html=True)
    st.page_link("pages/Goal_Hierarchy.py", label="Mở bản đồ Mục tiêu 4 cấp →", icon="🎯", use_container_width=True)