from html import escape

import streamlit as st

st.set_page_config(
    page_title="Dashboard · AI Personal OS",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

from ui import require_login, setup_page

setup_page()

if not require_login():
    st.stop()

api = st.session_state.api_client

try:
    tasks = api.get_today_tasks()
except Exception as exc:
    st.error(f"Không thể tải danh sách nhiệm vụ: {exc}")
    st.stop()

ACCEPTED = "accepted"
EVIDENCE_TYPES = ["png", "jpg", "jpeg", "webp"]


def is_done(task: dict) -> bool:
    return task.get("status") == "completed"


# ---------- Style: bảng nổi tối giống ảnh tham chiếu ----------
st.markdown(
    """
    <style>
    /* Khung nổi */
    [data-testid="stVerticalBlockBorderWrapper"]:has(.todo-panel) {
        background: linear-gradient(180deg, #161a2c 0%, #12152a 100%) !important;
        border: 1px solid rgba(255,255,255,.08) !important;
        border-radius: 22px !important;
        box-shadow: 0 24px 60px rgba(8, 9, 24, .45) !important;
        padding: 0.4rem 0.6rem !important;
    }
    .todo-panel { display: none; }
    .todo-heading {
        color: #20243a; font: 800 1.6rem 'Manrope', sans-serif;
        letter-spacing: -.035em; margin: 0 0 1rem 0;
    }
    .todo-th {
        color: #8f95b2; font-size: .68rem; font-weight: 800;
        text-transform: uppercase; letter-spacing: .12em;
    }
    /* Mỗi hàng là một thẻ */
    [data-testid="stHorizontalBlock"]:has(.todo-row) {
        background: rgba(255,255,255,.035);
        border: 1px solid rgba(45, 212, 160, .28);
        border-radius: 16px;
        padding: .75rem .9rem;
        margin: .45rem 0;
        transition: transform .18s ease, background .18s ease;
    }
    [data-testid="stHorizontalBlock"]:has(.todo-row):hover {
        transform: translateY(-2px);
        background: rgba(255,255,255,.06);
    }
    .todo-row { display: none; }
    .todo-title { color: #eef0fa; font-weight: 700; font-size: .95rem; line-height: 1.35; }
    .todo-title.done { text-decoration: line-through; color: #8d93ad; }
    .todo-sub { color: #8d93ad; font-size: .76rem; margin-top: .15rem; }
    .todo-text { color: #c9cde0; font-size: .85rem; }
    .todo-tag {
        display: inline-flex; align-items: center; gap: .3rem;
        padding: .22rem .6rem; border-radius: 8px; font-size: .72rem; font-weight: 700;
        color: #d9dcec; background: rgba(255,255,255,.07);
        margin-right: .4rem; white-space: nowrap;
    }
    .todo-tag.hard { color: #f5c96b; background: rgba(245,201,107,.14); }
    .todo-minutes { color: #34d399; font-size: .74rem; font-weight: 700; margin-left: .3rem; }
    .todo-state { color: #34d399; font-size: .8rem; font-weight: 800; white-space: nowrap; }
    .todo-state.need { color: #f5c96b; }
    .todo-circle {
        width: 34px; height: 34px; border-radius: 50%; box-sizing: border-box;
        display: inline-flex; align-items: center; justify-content: center;
        font-size: .95rem; font-weight: 800;
    }
    .todo-circle.done { background: #34d399; color: #0d1a14; border: 2px solid #34d399; }
    /* Ô tròn trống: chỉ nút nằm trong cột có marker .todo-empty */
    [data-testid="stColumn"]:has(.todo-empty) button {
        width: 34px !important; min-width: 34px !important;
        height: 34px !important; min-height: 34px !important;
        padding: 0 !important; border-radius: 50% !important;
        border: 2px solid #34d399 !important;
        background: transparent !important; color: transparent !important;
        box-shadow: none !important;
    }
    [data-testid="stColumn"]:has(.todo-empty) button:hover {
        background: rgba(52, 211, 153, .15) !important;
        transform: none !important;
    }
    .todo-empty { display: none; }
    /* Hộp thoại không dùng nền tối */
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------- Hộp thoại tải minh chứng ----------
@st.dialog("Xác nhận hoàn thành")
def evidence_dialog(task: dict) -> None:
    task_id = task["id"]
    st.markdown(f"**{escape(str(task.get('title', 'Nhiệm vụ')))}**")
    st.caption("Tải ảnh minh chứng để AI xác nhận. Khi được chấp nhận, ô tròn sẽ chuyển thành dấu tích.")

    file = st.file_uploader(
        "Ảnh minh chứng",
        type=EVIDENCE_TYPES,
        key=f"ev_file_{task_id}",
        help="Tối đa 10 MB. Ảnh rõ nét, thấy rõ nội dung hoàn thành sẽ được chấp nhận nhanh hơn.",
    )

    if st.button("Gửi minh chứng", type="primary", disabled=file is None,
                 key=f"ev_send_{task_id}", use_container_width=True):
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


# ---------- Giao diện: chỉ tiêu đề + bảng ----------
st.markdown('<div class="todo-heading">Nhiệm vụ hôm nay</div>', unsafe_allow_html=True)

if flash := st.session_state.pop("todo_flash", None):
    st.toast(f"Đã xác nhận: {flash}", icon="✅")

with st.container(border=True):
    st.markdown('<span class="todo-panel"></span>', unsafe_allow_html=True)

    if not tasks:
        st.markdown("#### Hôm nay chưa có nhiệm vụ")
        st.caption("Khi có kế hoạch mới, các công việc cần thực hiện sẽ xuất hiện tại đây.")
    else:
        widths = [0.6, 4.4, 2.2, 1.0, 1.7]
        h_done, h_task, h_pillar, h_time, h_state = st.columns(widths, vertical_alignment="center")
        h_done.markdown('<div class="todo-th">Xong</div>', unsafe_allow_html=True)
        h_task.markdown('<div class="todo-th">Nhiệm vụ</div>', unsafe_allow_html=True)
        h_pillar.markdown('<div class="todo-th">Trụ cột</div>', unsafe_allow_html=True)
        h_time.markdown('<div class="todo-th">Thời lượng</div>', unsafe_allow_html=True)
        h_state.markdown('<div class="todo-th">Trạng thái</div>', unsafe_allow_html=True)

        for task in tasks:
            tid = task.get("id")
            done = is_done(task)
            col_done, col_task, col_pillar, col_time, col_state = st.columns(
                widths, vertical_alignment="center"
            )

            with col_done:
                st.markdown('<span class="todo-row"></span>', unsafe_allow_html=True)
                if done:
                    st.markdown('<div class="todo-circle done">✓</div>', unsafe_allow_html=True)
                else:
                    st.markdown('<span class="todo-empty"></span>', unsafe_allow_html=True)
                    if st.button("○", key=f"circle_{tid}", help="Bấm để tải minh chứng"):
                        evidence_dialog(task)

            with col_task:
                title_cls = "todo-title done" if done else "todo-title"
                hard = bool(task.get("is_hard_habit"))
                title = escape(str(task.get("title", "Nhiệm vụ chưa đặt tên")))
                goal = escape(str(task.get("goal_parent", "Chưa liên kết mục tiêu")))
                tags = '<span class="todo-tag hard">📌 HARD HABIT</span>' if hard else ""
                st.markdown(
                    f'<div>{tags}</div>'
                    f'<div class="{title_cls}">{title}</div>'
                    f'<div class="todo-sub">{goal}</div>',
                    unsafe_allow_html=True,
                )

            with col_pillar:
                pillar = escape(str(task.get("pillar", "Chưa phân loại")))
                st.markdown(f'<span class="todo-tag">{pillar}</span>', unsafe_allow_html=True)

            with col_time:
                minutes = escape(str(task.get("estimated_minutes", 0)))
                st.markdown(f'<div class="todo-text">{minutes} phút</div>', unsafe_allow_html=True)

            with col_state:
                if done:
                    st.markdown('<span class="todo-state">AI ✓</span>', unsafe_allow_html=True)
                elif task.get("evidence_required"):
                    st.markdown('<span class="todo-state need">◎ Cần minh chứng</span>', unsafe_allow_html=True)
                else:
                    st.markdown('<span class="todo-text">Chưa bắt đầu</span>', unsafe_allow_html=True)
