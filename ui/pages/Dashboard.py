from datetime import date, datetime
from html import escape

import streamlit as st

st.set_page_config(
    page_title="Nhiệm vụ hôm nay · AI Personal OS",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded",
)

from ui import (
    load_calendar_tasks,
    render_greeting_streak_header,
    save_calendar_tasks,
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

# Đồng bộ các nhiệm vụ được thêm từ trang Theo dõi 30 ngày
_today_iso = date.today().isoformat()
_existing_ids = {f"api_{t.get('id')}" for t in tasks} | {str(t.get("id")) for t in tasks}
if "calendar_tasks" not in st.session_state:
    st.session_state.calendar_tasks = load_calendar_tasks(user)
for _ct in st.session_state.get("calendar_tasks", []):
    _ct_id = str(_ct.get("id", ""))
    if _ct_id in _existing_ids or _ct_id.startswith("api_"):
        continue
    if _ct.get("date") == _today_iso:
        _tot = int(_ct.get("total_count", 1))
        _dn = int(_ct.get("done_count", 0))
        _is_done = (_tot > 0 and _dn >= _tot) or bool(_ct.get("completed"))
        _tags = _ct.get("tags") or ["Cá nhân"]
        tasks.append(
            {
                "id": _ct_id,
                "title": str(_ct.get("title") or "Nhiệm vụ"),
                "description": str(_ct.get("description") or "").strip(),
                "pillar": ", ".join(str(x) for x in _tags),
                "is_hard_habit": False,
                "status": "completed" if _is_done else "pending",
                "estimated_minutes": int(_ct.get("estimated_minutes") or 0),
                "evidence_required": False,
                "source": "calendar",
            }
        )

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


# ---------- Style riêng cho bảng Daily To-Do List (giống ảnh mẫu) ----------
st.markdown(
    """
    <style>
    [data-testid="stVerticalBlockBorderWrapper"]:has(.daily-todo-marker) {
        background: rgba(15, 19, 38, 0.94) !important;
        border: 1px solid rgba(148, 163, 224, 0.24) !important;
        border-radius: 20px !important;
        box-shadow: 0 14px 36px rgba(3, 7, 24, 0.58) !important;
        padding: 0 0 0.85rem 0 !important;
        overflow: hidden;
    }
    .daily-todo-marker { display: none; }

    .dt-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 1rem;
        padding: 1.15rem 1.35rem 1rem;
        background: rgba(10, 14, 30, 0.65);
        border-bottom: 1px solid rgba(148, 163, 224, 0.16);
    }
    .dt-kicker {
        font-size: 0.7rem;
        font-weight: 800;
        letter-spacing: 0.12em;
        text-transform: uppercase;
        color: #a5b4fc;
        margin-bottom: 0.25rem;
    }
    .dt-date {
        font-family: 'Plus Jakarta Sans', 'Be Vietnam Pro', sans-serif;
        font-size: 1.28rem;
        font-weight: 800;
        color: #f8fafc;
        letter-spacing: -0.02em;
    }
    .dt-clock-box {
        background: rgba(7, 11, 24, 0.9);
        border: 1px solid rgba(52, 211, 153, 0.32);
        border-radius: 12px;
        padding: 0.42rem 0.9rem;
        text-align: right;
        min-width: 145px;
    }
    .dt-clock-lbl {
        font-size: 0.6rem;
        font-weight: 700;
        letter-spacing: 0.12em;
        color: #94a3b8;
        text-transform: uppercase;
    }
    .dt-clock-val {
        font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
        font-size: 1.25rem;
        font-weight: 800;
        color: #34d399;
        letter-spacing: 0.05em;
        line-height: 1.25;
    }

    .dt-subheader {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 0.9rem 1.35rem 0.35rem;
    }
    .dt-sub-title {
        font-size: 0.78rem;
        font-weight: 800;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        color: #cbd5e1;
    }
    .dt-count-pill {
        display: inline-flex;
        align-items: center;
        padding: 0.22rem 0.72rem;
        border-radius: 999px;
        background: rgba(99, 102, 241, 0.2);
        border: 1px solid rgba(129, 140, 248, 0.35);
        color: #c7d2fe;
        font-size: 0.72rem;
        font-weight: 750;
    }

    /* Hàng nhiệm vụ bên trong Daily To-Do List */
    [data-testid="stHorizontalBlock"]:has(.dt-row-marker) {
        box-sizing: border-box !important;
        width: calc(100% - 2.4rem) !important;
        max-width: calc(100% - 2.4rem) !important;
        background: rgba(20, 27, 54, 0.78);
        border: 1px solid rgba(148, 163, 224, 0.22);
        border-radius: 14px;
        padding: 0.68rem 0.9rem;
        margin: 0.45rem 1.2rem !important;
        transition: transform 0.15s ease, border-color 0.15s ease, box-shadow 0.15s ease;
    }
    [data-testid="stHorizontalBlock"]:has(.dt-row-marker) > [data-testid="stColumn"] {
        min-width: 0 !important;
    }
    [data-testid="stHorizontalBlock"]:has(.dt-row-marker):hover {
        transform: translateY(-1px);
        border-color: rgba(56, 189, 248, 0.55);
    }
    [data-testid="stHorizontalBlock"]:has(.dt-row-done-marker) {
        background: rgba(16, 48, 46, 0.55) !important;
        border: 1px solid rgba(52, 211, 153, 0.45) !important;
    }
    [data-testid="stHorizontalBlock"]:has(.dt-row-active-marker) {
        border: 1.6px solid #38bdf8 !important;
        box-shadow: 0 0 16px rgba(56, 189, 248, 0.2) !important;
    }
    .dt-row-marker, .dt-row-done-marker, .dt-row-active-marker { display: none; }

    .dt-check-box {
        width: 28px;
        height: 28px;
        border-radius: 8px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 0.95rem;
        font-weight: 900;
        margin: 0 auto;
    }
    .dt-check-box.done {
        background: #10b981;
        color: #052e16;
        box-shadow: 0 0 10px rgba(16, 185, 129, 0.45);
    }
    .dt-check-box.pending {
        background: rgba(15, 23, 42, 0.8);
        border: 1.8px solid rgba(148, 163, 224, 0.45);
        color: transparent;
    }
    /* Nút ô vuông tích hoàn thành cỡ lớn ở đầu mỗi dòng nhiệm vụ */
    [data-testid="stHorizontalBlock"]:has(.dt-row-marker) > [data-testid="stColumn"]:first-child button {
        width: 36px !important;
        min-width: 36px !important;
        max-width: 36px !important;
        height: 36px !important;
        min-height: 36px !important;
        padding: 0 !important;
        border-radius: 10px !important;
        font-size: 1.25rem !important;
        font-weight: 900 !important;
        line-height: 1 !important;
        margin: 0 auto !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        transition: all 0.16s ease !important;
    }
    [data-testid="stHorizontalBlock"]:has(.dt-row-marker):not(:has(.dt-row-done-marker)) > [data-testid="stColumn"]:first-child button {
        background: rgba(15, 23, 42, 0.88) !important;
        border: 2.2px solid rgba(148, 163, 224, 0.62) !important;
        color: transparent !important;
    }
    [data-testid="stHorizontalBlock"]:has(.dt-row-marker):not(:has(.dt-row-done-marker)) > [data-testid="stColumn"]:first-child button:hover {
        border-color: #38bdf8 !important;
        background: rgba(56, 189, 248, 0.16) !important;
        box-shadow: 0 0 14px rgba(56, 189, 248, 0.35) !important;
        transform: scale(1.06);
    }
    [data-testid="stHorizontalBlock"]:has(.dt-row-done-marker) > [data-testid="stColumn"]:first-child button {
        background: linear-gradient(135deg, #10b981 0%, #34d399 100%) !important;
        border: 2px solid #6ee7b7 !important;
        color: #052e16 !important;
        box-shadow: 0 0 14px rgba(16, 185, 129, 0.5) !important;
    }
    [data-testid="stHorizontalBlock"]:has(.dt-row-done-marker) > [data-testid="stColumn"]:first-child button:hover {
        filter: brightness(1.08);
        transform: scale(1.06);
    }

    .dt-meta-row {
        display: flex;
        align-items: center;
        gap: 0.5rem;
        flex-wrap: wrap;
        margin-bottom: 0.25rem;
    }
    .dt-pill-hard {
        display: inline-flex;
        align-items: center;
        gap: 4px;
        padding: 0.14rem 0.55rem;
        border-radius: 6px;
        background: rgba(120, 82, 48, 0.48);
        border: 1px solid rgba(251, 191, 36, 0.35);
        color: #fef3c7;
        font-size: 0.66rem;
        font-weight: 800;
        letter-spacing: 0.03em;
    }
    .dt-pill-cat {
        display: inline-flex;
        align-items: center;
        padding: 0.14rem 0.55rem;
        border-radius: 6px;
        background: rgba(148, 163, 184, 0.2);
        border: 1px solid rgba(148, 163, 184, 0.24);
        color: #e2e8f0;
        font-size: 0.66rem;
        font-weight: 700;
    }
    .dt-pct-gain {
        font-size: 0.72rem;
        font-weight: 800;
        color: #34d399;
    }
    .dt-details {
        width: 100%;
    }
    .dt-details summary {
        list-style: none;
        cursor: pointer;
    }
    .dt-details summary::-webkit-details-marker {
        display: none;
    }
    .dt-title {
        font-family: 'Plus Jakarta Sans', 'Be Vietnam Pro', sans-serif;
        font-size: 1.18rem;
        font-weight: 800;
        color: #ffffff;
        letter-spacing: -0.015em;
        line-height: 1.35;
        text-shadow: 0 1px 10px rgba(125, 211, 252, 0.22);
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
        transition: color 0.14s ease;
    }
    .dt-title:hover {
        color: #7dd3fc;
    }
    .dt-details[open] .dt-title {
        white-space: normal;
        overflow: visible;
        text-overflow: unset;
        word-break: break-word;
    }
    .dt-title.done {
        color: #cbd5e1;
        text-decoration: line-through;
    }
    .dt-expand-box {
        margin-top: 0.45rem;
        padding: 0.5rem 0.72rem;
        border-radius: 10px;
        background: rgba(11, 17, 38, 0.85);
        border: 1px solid rgba(167, 139, 250, 0.28);
        font-size: 0.79rem;
        color: #c8d2f0;
        line-height: 1.48;
    }
    .dt-content-lbl {
        font-size: 0.67rem;
        font-weight: 800;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: #93c5fd;
        margin-bottom: 0.2rem;
    }
    .dt-content-body {
        font-size: 0.82rem;
        color: #e2e8ff;
        line-height: 1.52;
        white-space: pre-wrap;
        word-break: break-word;
        margin-bottom: 0.4rem;
    }
    .dt-parent-goal {
        display: flex;
        align-items: flex-start;
        gap: 0.4rem;
        margin-top: 0.25rem;
        padding: 0.35rem 0.55rem;
        border-radius: 8px;
        background: rgba(139, 92, 246, 0.16);
        border-left: 3px solid #38bdf8;
        color: #e0f2fe;
        font-size: 0.78rem;
        font-weight: 650;
    }
    .dt-ai-done {
        text-align: right;
        font-size: 0.8rem;
        font-weight: 800;
        color: #34d399;
        white-space: nowrap;
    }

    .dt-footer {
        margin-top: 0.65rem;
        padding: 0.95rem 1.35rem 1.1rem;
        background: rgba(7, 10, 22, 0.88);
        border-top: 1px solid rgba(148, 163, 224, 0.16);
    }
    .dt-footer-top {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 0.55rem;
    }
    .dt-footer-lbl {
        font-size: 0.76rem;
        font-weight: 800;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        color: #cbd5e1;
    }
    .dt-footer-pct {
        font-size: 0.92rem;
        font-weight: 800;
        color: #34d399;
    }
    .dt-progress-track {
        width: 100%;
        height: 8px;
        border-radius: 999px;
        background: rgba(148, 163, 224, 0.16);
        overflow: hidden;
    }
    .dt-progress-fill {
        height: 100%;
        border-radius: 999px;
        background: linear-gradient(90deg, #10b981 0%, #34d399 55%, #6ee7b7 100%);
        box-shadow: 0 0 12px rgba(52, 211, 153, 0.5);
        transition: width 0.3s ease;
    }

    /* Hàng tiêu đề phụ có nút "+" thêm nhiệm vụ */
    [data-testid="stHorizontalBlock"]:has(.dt-subbar-marker) {
        padding: 0.75rem 1.35rem 0.25rem !important;
        margin: 0 !important;
    }
    .dt-subbar-marker { display: none; }

    /* Bảng phần trăm mức độ thực hiện & biểu tượng động viên (cột phải) */
    .mood-card {
        background: linear-gradient(155deg, rgba(16, 23, 47, 0.96) 0%, rgba(26, 22, 62, 0.94) 100%);
        border: 1px solid rgba(167, 139, 250, 0.34);
        border-radius: 22px;
        padding: 1.3rem 1.25rem;
        box-shadow: 0 14px 34px rgba(3, 7, 24, 0.55);
        text-align: center;
    }
    .mood-kicker {
        font-size: 0.68rem;
        font-weight: 800;
        letter-spacing: 0.12em;
        text-transform: uppercase;
        color: #7dd3fc;
        margin-bottom: 0.25rem;
    }
    .mood-heading {
        font-family: 'Plus Jakarta Sans', 'Be Vietnam Pro', sans-serif;
        font-size: 1.12rem;
        font-weight: 800;
        color: #f8fafc;
        margin-bottom: 1rem;
    }
    .mood-ring-wrap {
        display: flex;
        justify-content: center;
        margin: 0.25rem 0 0.95rem;
    }
    .mood-ring {
        width: 148px;
        height: 148px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        position: relative;
        box-shadow: 0 0 26px rgba(139, 92, 246, 0.24);
    }
    .mood-ring-inner {
        width: 118px;
        height: 118px;
        border-radius: 50%;
        background: #0d1329;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        gap: 2px;
    }
    .mood-emoji {
        font-size: 2.25rem;
        line-height: 1.05;
    }
    .mood-pct {
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-size: 1.45rem;
        font-weight: 800;
        line-height: 1.1;
    }
    .mood-badge {
        display: inline-block;
        padding: 0.24rem 0.78rem;
        border-radius: 999px;
        font-size: 0.74rem;
        font-weight: 800;
        margin-bottom: 0.65rem;
    }
    .mood-quote {
        background: rgba(11, 17, 38, 0.78);
        border: 1px solid rgba(148, 163, 224, 0.2);
        border-radius: 14px;
        padding: 0.75rem 0.9rem;
        font-size: 0.84rem;
        line-height: 1.55;
        color: #e2e8ff;
        margin-bottom: 0.95rem;
    }
    .mood-stats {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 0.55rem;
        margin-bottom: 0.9rem;
    }
    .mood-stat-box {
        background: rgba(24, 34, 70, 0.75);
        border: 1px solid rgba(148, 163, 224, 0.2);
        border-radius: 12px;
        padding: 0.55rem 0.65rem;
    }
    .mood-stat-lbl { font-size: 0.68rem; color: #8d9bc2; font-weight: 600; }
    .mood-stat-val { font-size: 0.96rem; font-weight: 800; color: #f8fafc; margin-top: 2px; }
    .mood-scale {
        display: grid;
        grid-template-columns: repeat(5, 1fr);
        gap: 4px;
        padding-top: 0.65rem;
        border-top: 1px solid rgba(148, 163, 224, 0.16);
    }
    .mood-tier {
        padding: 0.3rem 0.2rem;
        border-radius: 10px;
        background: rgba(15, 22, 48, 0.55);
        border: 1px solid transparent;
        opacity: 0.52;
        font-size: 0.64rem;
        color: #94a3b8;
        font-weight: 700;
    }
    .mood-tier.active {
        opacity: 1;
        background: rgba(139, 92, 246, 0.2);
        border-color: rgba(167, 139, 250, 0.55);
        color: #f8fafc;
        transform: scale(1.04);
    }
    .mood-tier-ico { font-size: 1.05rem; display: block; margin-bottom: 2px; }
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
        "Tải ảnh kết quả / minh chứng",
        type=EVIDENCE_TYPES,
        key=f"ev_file_{task_id}",
        help="Tối đa 10 MB. Ảnh rõ nét, thấy rõ nội dung hoàn thành sẽ được AI Vision xác nhận nhanh hơn.",
    )

    if file is not None:
        st.image(file, caption=f"📷 Ảnh đã chọn: {file.name}", use_container_width=True)

    if st.button(
        "🤖 Gửi AI Vision kiểm tra",
        type="primary",
        disabled=file is None,
        key=f"ev_send_{task_id}",
        use_container_width=True,
    ):
        with st.spinner("AI đang xác nhận minh chứng…"):
            try:
                res = api.upload_evidence(task_id, file, task_title=task.get("title"))
            except Exception as exc:
                st.error(f"Không gửi được minh chứng: {exc}")
                return

        if res.get("status") == ACCEPTED:
            if task.get("source") == "calendar":
                for _ct in st.session_state.get("calendar_tasks", []):
                    if str(_ct.get("id")) == str(task_id):
                        _tot = max(1, int(_ct.get("total_count", 1)))
                        _ct["total_count"] = _tot
                        _ct["done_count"] = _tot
                        _ct["completed"] = True
                        break
                save_calendar_tasks(st.session_state.get("calendar_tasks", []), user)
            st.session_state["todo_flash"] = task.get("title", "Nhiệm vụ")
            st.rerun()

        st.warning("AI chưa chấp nhận minh chứng này.")
        if res.get("reasoning"):
            st.caption(f"Lý do AI: {res['reasoning']} (Độ tin cậy: {float(res.get('confidence', 0)):.0%})")
        elif res.get("message"):
            st.caption(res["message"])
        st.info("Hãy tải lại ảnh rõ nét hơn và thử lại.")

    if not task.get("evidence_required"):
        st.divider()
        if st.button("Hoàn thành không cần minh chứng", key=f"no_ev_{task_id}", use_container_width=True):
            if task.get("source") == "calendar":
                for _ct in st.session_state.get("calendar_tasks", []):
                    if str(_ct.get("id")) == str(task_id):
                        _tot = max(1, int(_ct.get("total_count", 1)))
                        _ct["total_count"] = _tot
                        _ct["done_count"] = _tot
                        _ct["completed"] = True
                        break
                save_calendar_tasks(st.session_state.get("calendar_tasks", []), user)
                st.session_state["todo_flash"] = task.get("title", "Nhiệm vụ")
                st.rerun()
            try:
                api.complete_task(task_id, task.get("target_value", 1.0))
            except Exception as exc:
                st.error(f"Không thể cập nhật nhiệm vụ: {exc}")
                return
            st.rerun()


# ---------- Hộp thoại thêm nhanh nhiệm vụ hôm nay (đồng bộ sang Theo dõi 30 ngày) ----------
TAG_OPTIONS = ["Deadline", "Học tập", "Thi cử", "Công việc", "Sức khỏe", "Cá nhân"]


@st.dialog("➕ Thêm nhiệm vụ hôm nay")
def add_today_task_dialog() -> None:
    with st.form("add_today_task_form", clear_on_submit=True):
        task_title = st.text_input("Tiêu đề nhiệm vụ (Title)", placeholder="Ví dụ: Ôn tập chương 3 CSDL, Tập Gym buổi tối...")
        task_desc = st.text_area(
            "Nội dung nhiệm vụ",
            height=90,
            placeholder="Mô tả chi tiết các bước cần làm, tài liệu cần đọc, phương pháp thực hiện...",
        )
        c_m, c_n = st.columns(2)
        with c_m:
            est_mins = st.number_input("Thời lượng (phút)", min_value=5, max_value=300, value=30, step=5)
        with c_n:
            total_steps = st.number_input("Số đầu việc nhỏ", min_value=1, max_value=20, value=1, step=1)
        selected_tags = st.multiselect(
            "Nhãn phân loại",
            options=TAG_OPTIONS,
            default=["Học tập"],
        )
        submitted = st.form_submit_button("Lưu nhiệm vụ hôm nay", type="primary", use_container_width=True)

    if submitted:
        if not task_title.strip():
            st.warning("Vui lòng nhập tên nhiệm vụ.")
            return
        cal_list = st.session_state.setdefault("calendar_tasks", load_calendar_tasks(user))
        today_iso = date.today().isoformat()
        cal_list.append(
            {
                "id": f"usr_{len(cal_list) + 1}_{today_iso}_{datetime.now().strftime('%H%M%S')}",
                "date": today_iso,
                "title": task_title.strip(),
                "description": task_desc.strip(),
                "tags": selected_tags or ["Học tập"],
                "done_count": 0,
                "total_count": int(total_steps),
                "estimated_minutes": int(est_mins),
                "pin_today": False,
            }
        )
        save_calendar_tasks(cal_list, user)
        st.session_state["todo_flash"] = f"Đã thêm nhiệm vụ: {task_title.strip()}"
        st.rerun()


# ---------- Giao diện chính ----------
render_greeting_streak_header(user, tasks, tracker_data)

if flash := st.session_state.pop("todo_flash", None):
    toast_msg = flash if str(flash).startswith("Đã ") else f"Đã xác nhận: {flash}"
    st.toast(toast_msg, icon="🌟")

# Kiểm tra tự động tình trạng miss nhiệm vụ 30 ngày qua -> hiện cảnh báo giảm tải ngay đầu trang
try:
    _m_health = api.get_monthly_workload_health(lookback_days=30) or {}
except Exception:
    _m_health = {}

if _m_health.get("triggered"):
    _b_col1, _b_col2 = st.columns([4.2, 1.3], vertical_alignment="center")
    with _b_col1:
        st.warning(
            f"⚡ **AI phát hiện bạn đã lỡ {_m_health.get('missed_count', 0)}/{_m_health.get('total_evaluated', 0)} nhiệm vụ "
            f"({_m_health.get('miss_rate_percent', 0)}%) trong 30 ngày qua.** "
            f"Khuyến nghị tự động giảm **{_m_health.get('reduction_percent', 20)}%** khối lượng nhiệm vụ mềm sắp tới (giữ 100% Hard Habit)."
        )
    with _b_col2:
        if st.button("⚡ Giảm tải ngay", type="primary", key="btn_dash_auto_throttle", use_container_width=True):
            try:
                _res_adj = api.trigger_monthly_auto_adjust(lookback_days=30, force=False)
                st.session_state["todo_flash"] = f"Đã tự động giảm {_res_adj.get('reduction_percent', 20)}% tải cho {_res_adj.get('adjusted_tasks_count', 0)} nhiệm vụ!"
                st.rerun()
            except Exception as exc:
                st.error(f"Lỗi giảm tải tự động: {exc}")

left_col, right_col = st.columns([1.72, 1], gap="large")

with left_col:
    with st.container(border=True):
        st.markdown('<span class="daily-todo-marker"></span>', unsafe_allow_html=True)

        now_dt = datetime.now()
        today_dt = date.today()
        vn_weekdays = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật"]
        date_str = f"{vn_weekdays[today_dt.weekday()]}, {today_dt.strftime('%d/%m/%Y')}"
        time_str = now_dt.strftime("%H:%M:%S")

        done_count = sum(1 for t in tasks if is_done(t))
        total_count = len(tasks)
        day_pct = int(round(done_count / total_count * 100)) if total_count > 0 else 0

        st.markdown(
            f"""
            <div class="dt-header">
                <div>
                    <div class="dt-kicker">DAILY TO-DO LIST</div>
                    <div class="dt-date">{escape(date_str)}</div>
                </div>
                <div class="dt-clock-box">
                    <div class="dt-clock-lbl">REAL-TIME</div>
                    <div class="dt-clock-val">{time_str}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        sub_l, sub_add, sub_cnt = st.columns([3.5, 0.55, 1.35], vertical_alignment="center")
        with sub_l:
            st.markdown('<span class="dt-subbar-marker"></span><span class="dt-sub-title">NHIỆM VỤ TRONG NGÀY</span>', unsafe_allow_html=True)
        with sub_add:
            if st.button("＋", key="btn_add_today_task", type="primary", use_container_width=True, help="Thêm nhiệm vụ trong ngày (đồng bộ với Theo dõi 30 ngày)"):
                add_today_task_dialog()
        with sub_cnt:
            st.markdown(f'<div style="text-align:right"><span class="dt-count-pill">{done_count}/{total_count} hoàn thành</span></div>', unsafe_allow_html=True)

        if not tasks:
            st.markdown("<div style='padding: 0.75rem 1.35rem;'>", unsafe_allow_html=True)
            st.markdown("#### Hôm nay chưa có nhiệm vụ")
            st.caption("Khi có kế hoạch mới từ AI Planner, các công việc cần thực hiện sẽ xuất hiện tại đây.")
            st.page_link("pages/AI_Planner.py", label="Mở AI Chuyên gia & Planner →", icon="🛸")
            st.markdown("</div>", unsafe_allow_html=True)
        else:
            default_share = round(100.0 / total_count, 1) if total_count > 0 else 0.0
            first_pending_marked = False
            for task in tasks:
                tid = task.get("id")
                done = is_done(task)
                is_active = (not done) and (not first_pending_marked)
                if is_active:
                    first_pending_marked = True

                col_chk, col_body, col_act = st.columns([0.58, 5.02, 1.2], vertical_alignment="center")

                with col_chk:
                    markers = '<span class="dt-row-marker"></span>'
                    if done:
                        markers += '<span class="dt-row-done-marker"></span>'
                    elif is_active:
                        markers += '<span class="dt-row-active-marker"></span>'
                    st.markdown(markers, unsafe_allow_html=True)
                    chk_lbl = "✓" if done else " "
                    chk_help = (
                        "Bấm để chuyển về chưa hoàn thành"
                        if done
                        else "Bấm để nộp ảnh minh chứng / đánh dấu hoàn thành"
                    )
                    if st.button(chk_lbl, key=f"chk_btn_{tid}", help=chk_help):
                        if not done:
                            evidence_dialog(task)
                        else:
                            if task.get("source") == "calendar":
                                for _ct in st.session_state.get("calendar_tasks", []):
                                    if str(_ct.get("id")) == str(tid):
                                        _ct["done_count"] = 0
                                        _ct["completed"] = False
                                        break
                                save_calendar_tasks(st.session_state.get("calendar_tasks", []), user)
                                st.session_state["todo_flash"] = f"Đã chuyển về chưa hoàn thành: {task.get('title', 'Nhiệm vụ')}"
                                st.rerun()
                            else:
                                try:
                                    api.uncomplete_task(tid)
                                except Exception as exc:
                                    st.error(f"Không thể cập nhật trạng thái nhiệm vụ: {exc}")
                                else:
                                    st.session_state["todo_flash"] = f"Đã chuyển về chưa hoàn thành: {task.get('title', 'Nhiệm vụ')}"
                                    st.rerun()

                with col_body:
                    pillar = escape(str(task.get("pillar") or "Nhiệm vụ"))
                    raw_title = str(task.get("title") or "Nhiệm vụ chưa đặt tên").strip()
                    clean_title = raw_title.lstrip("📌 ").strip() if task.get("is_hard_habit") else raw_title
                    raw_desc = str(task.get("description") or task.get("method_guide") or task.get("notes") or "").strip()

                    # Tách rõ 2 phần: Title (tiêu đề gọn) và Nội dung chi tiết
                    short_title = clean_title
                    content_text = raw_desc
                    if not content_text:
                        for sep in (" · ", " — ", ": "):
                            if sep in clean_title:
                                left_part, right_part = clean_title.split(sep, 1)
                                if len(left_part.strip()) >= 4 and len(right_part.strip()) >= 4:
                                    short_title = left_part.strip()
                                    content_text = right_part.strip()
                                    break

                    title_esc = escape(short_title)
                    weight_val = float(task.get("weight_percent") or task.get("impact_percent") or default_share)
                    if task.get("is_hard_habit"):
                        badge_html = '<span class="dt-pill-hard">📌 HARD HABIT</span>'
                        display_title = f"📌 [HARD HABIT] {title_esc}" if "HARD HABIT" not in short_title.upper() else title_esc
                    else:
                        badge_html = f'<span class="dt-pill-cat">{pillar}</span>'
                        display_title = title_esc
                    title_cls = "dt-title done" if done else "dt-title"

                    raw_parent = str(task.get("root_goal_title") or task.get("goal_parent") or "").strip()
                    has_parent = bool(raw_parent) and raw_parent.lower() not in {"chưa liên kết mục tiêu", "none", "null"}
                    mins = int(task.get("estimated_minutes") or 0)

                    detail_parts = []
                    display_content = content_text if content_text else clean_title
                    detail_parts.append(
                        f'<div class="dt-content-lbl">📝 Nội dung nhiệm vụ</div>'
                        f'<div class="dt-content-body">{escape(display_content)}</div>'
                    )
                    if has_parent:
                        detail_parts.append(
                            f'<div class="dt-parent-goal"><span>🌌</span><span><b>Thuộc nhiệm vụ lớn:</b> {escape(raw_parent)}</span></div>'
                        )
                    else:
                        detail_parts.append(
                            f'<div class="dt-parent-goal"><span>🪐</span><span><b>Thuộc nhiệm vụ lớn:</b> Nhiệm vụ trong ngày ({pillar})</span></div>'
                        )
                    if mins > 0:
                        detail_parts.append(f'<div style="margin-top:0.3rem;color:#93c5fd;font-size:0.74rem">⏳ Thời lượng dự kiến: ~{mins} phút</div>')

                    expand_html = f'<div class="dt-expand-box">{"".join(detail_parts)}</div>'
                    st.markdown(
                        f'<div class="dt-meta-row">{badge_html}'
                        f'<span class="dt-pct-gain">+{weight_val:.1f}%</span></div>'
                        f'<details class="dt-details">'
                        f'  <summary class="{title_cls}" title="Bấm để xem nội dung & nhiệm vụ lớn">{display_title}</summary>'
                        f'  {expand_html}'
                        f'</details>',
                        unsafe_allow_html=True,
                    )

                with col_act:
                    is_cal_task = task.get("source") == "calendar"
                    if is_cal_task:
                        if st.button("🗑️ Xóa", key=f"del_today_{tid}", use_container_width=True, help="Xóa nhiệm vụ này"):
                            st.session_state.calendar_tasks = [
                                _item for _item in st.session_state.get("calendar_tasks", [])
                                if str(_item.get("id")) != str(tid)
                            ]
                            save_calendar_tasks(st.session_state.calendar_tasks, user)
                            st.session_state["todo_flash"] = f"Đã xóa nhiệm vụ: {task.get('title', '')}"
                            st.rerun()
                    elif task.get("evidence_required") and not done:
                        if st.button("📷 Minh chứng", key=f"act_{tid}", use_container_width=True, help="Gửi ảnh minh chứng cho AI xác nhận"):
                            evidence_dialog(task)
                    elif done:
                        st.markdown('<div class="dt-ai-done">Đã xong ✓</div>', unsafe_allow_html=True)



with right_col:
    remaining_count = max(0, total_count - done_count)
    if total_count == 0:
        mood_emoji = "🚀"
        mood_color = "#38bdf8"
        mood_bg = "rgba(56, 189, 248, 0.16)"
        mood_label = "Sẵn sàng khởi hành"
        mood_quote = "Hôm nay chưa có nhiệm vụ nào. Bấm nút ＋ bên cạnh để thêm mục tiêu đầu tiên và bắt đầu ngày mới thật năng suất nhé!"
        active_tier = -1
    elif day_pct < 30:
        mood_emoji = "😡"
        mood_color = "#fb7185"
        mood_bg = "rgba(251, 113, 133, 0.18)"
        mood_label = "Cần tăng tốc ngay!"
        mood_quote = "Báo động đỏ! Đừng để sự trì hoãn kéo lùi bạn — đứng dậy hoàn thành ngay một nhiệm vụ nhỏ để lấy đà đi nào!"
        active_tier = 0
    elif day_pct < 60:
        mood_emoji = "😤"
        mood_color = "#fbbf24"
        mood_bg = "rgba(251, 191, 36, 0.18)"
        mood_label = "Đang vào guồng"
        mood_quote = "Khởi đầu tốt đấy! Giữ vững nhịp tập trung này, thêm chút nỗ lực nữa là bạn vượt mốc nửa chặng đường rồi!"
        active_tier = 1
    elif day_pct < 90:
        mood_emoji = "😊"
        mood_color = "#38bdf8"
        mood_bg = "rgba(56, 189, 248, 0.18)"
        mood_label = "Tiến độ tuyệt vời"
        mood_quote = "Quá ổn luôn! Bạn đang đi rất đúng hướng, chỉ còn vài bước nữa thôi là chạm vạch đích hôm nay!"
        active_tier = 2
    elif day_pct < 100:
        mood_emoji = "🤩"
        mood_color = "#a78bfa"
        mood_bg = "rgba(167, 139, 250, 0.2)"
        mood_label = "Sắp chạm đỉnh 100%"
        mood_quote = "Xuất sắc gần hoàn hảo rồi! Bứt tốc hoàn thành nốt nhiệm vụ cuối cùng để ghi dấu một ngày trọn vẹn nào!"
        active_tier = 3
    else:
        mood_emoji = "🥳"
        mood_color = "#34d399"
        mood_bg = "rgba(52, 211, 153, 0.18)"
        mood_label = "Hoàn hảo 100%!"
        mood_quote = "Đỉnh cao! Bạn đã chinh phục trọn vẹn 100% nhiệm vụ hôm nay — tự thưởng cho mình phút thư giãn thật xứng đáng nhé!"
        active_tier = 4

    tiers = [
        ("😡", "<30%"),
        ("😤", "30-59%"),
        ("😊", "60-89%"),
        ("🤩", "90-99%"),
        ("🥳", "100%"),
    ]
    tiers_html = "".join(
        f'<div class="mood-tier {"active" if idx == active_tier else ""}">'
        f'<span class="mood-tier-ico">{ico}</span>{lbl}</div>'
        for idx, (ico, lbl) in enumerate(tiers)
    )

    st.markdown(
        f"""
        <div class="mood-card">
            <div class="mood-kicker">DAILY PERFORMANCE</div>
            <div class="mood-heading">Mức độ hoàn thành hôm nay</div>
            <div class="mood-ring-wrap">
                <div class="mood-ring" style="background: conic-gradient({mood_color} {day_pct * 3.6:.1f}deg, rgba(148,163,224,0.16) 0deg);">
                    <div class="mood-ring-inner">
                        <div class="mood-emoji">{mood_emoji}</div>
                        <div class="mood-pct" style="color:{mood_color}">{day_pct}%</div>
                    </div>
                </div>
            </div>
            <div class="mood-badge" style="background:{mood_bg};color:{mood_color};border:1px solid {mood_color}55">{mood_label}</div>
            <div class="mood-quote">{mood_quote}</div>
            <div class="mood-stats">
                <div class="mood-stat-box">
                    <div class="mood-stat-lbl">Đã hoàn thành</div>
                    <div class="mood-stat-val" style="color:#34d399">{done_count}/{total_count}</div>
                </div>
                <div class="mood-stat-box">
                    <div class="mood-stat-lbl">Còn lại hôm nay</div>
                    <div class="mood-stat-val" style="color:#f9a8d4">{remaining_count} việc</div>
                </div>
            </div>
            <div class="mood-scale">{tiers_html}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown("<div style='height:0.5rem'></div>", unsafe_allow_html=True)
    st.page_link("pages/Month_Tracker.py", label="Xem lịch & Theo dõi 30 ngày →", icon="🌙", use_container_width=True)