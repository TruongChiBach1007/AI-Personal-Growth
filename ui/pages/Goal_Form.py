import streamlit as st
from datetime import date, timedelta
from html import escape

st.set_page_config(page_title="Tạo & sửa mục tiêu · AI Personal OS", page_icon="🌠", layout="wide")

from ui import flatten_goal_tree, page_heading, require_login, setup_page

setup_page()
page_heading(
    "GOAL EDITOR",
    "Tạo và chỉnh sửa mục tiêu",
    "Tạo mục tiêu thủ công, xem cây năm → tháng → tuần → ngày, hoặc điều chỉnh mục tiêu đã khóa kèm lý do.",
)

if not require_login():
    st.stop()

api = st.session_state.api_client
GOAL_TYPES = {"measurable": "Đo lường", "project": "Dự án có deadline", "habit": "Thói quen"}
LEVELS = {"year": "Năm", "month": "Tháng", "week": "Tuần", "day": "Ngày"}
VERIFY = {"encouraged": "Khuyến khích", "required": "Bắt buộc", "auto": "Tự động"}

try:
    pillars = api.get_pillars()
    trees = api.get_goal_trees()
except Exception as exc:
    st.error(f"Không tải được dữ liệu mục tiêu: {exc}")
    st.stop()

if not pillars:
    st.info("Chưa có trụ cột nào. Hãy hoàn thành Life Audit trước.")
    st.stop()

pillar_map = {p["name"]: p["id"] for p in pillars}
flat = flatten_goal_tree(trees)
tab_tree, tab_create, tab_edit = st.tabs(["Cây mục tiêu", "Tạo mục tiêu", "Sửa / điều chỉnh"])

# ---------- Tab 1: cây mục tiêu (chỉ xem) ----------
with tab_tree:
    if not flat:
        st.info("Chưa có mục tiêu nào. Hãy tạo mục tiêu ở tab bên cạnh hoặc dùng AI Planner.")
    for depth, node in flat:
        lock = "🔒" if node.get("is_locked") else "🔓"
        pct = float(node.get("progress_percent", 0))
        st.markdown(
            f'<div style="margin-left:{depth * 26}px;padding:.45rem .7rem;margin-bottom:.35rem;'
            f'background:#151e3d;border:1px solid rgba(148,163,224,0.22);border-radius:12px">'
            f'<span style="font-size:.72rem;font-weight:700;color:#8d9bc2">{LEVELS.get(node.get("level"), "")}</span> '
            f'<b>{escape(str(node.get("title", "")))}</b> {lock} · '
            f'<span style="color:#38bdf8;font-weight:700">{pct:.0f}%</span></div>',
            unsafe_allow_html=True,
        )
        for t in node.get("tasks", []):
            st.markdown(
                f'<div style="margin-left:{depth * 26 + 26}px;font-size:.88rem;color:#c8d2f0">'
                f'• {escape(str(t.get("title", "")))} · {escape(str(t.get("due_date", "")))} · '
                f'{escape(str(t.get("status", "")))}</div>',
                unsafe_allow_html=True,
            )

# ---------- Tab 2: tạo mục tiêu mới ----------
with tab_create:
    st.caption("Mục tiêu mới ở trạng thái chưa khóa. Bạn có thể sửa tự do cho đến khi khóa.")
    with st.form("create_goal_form"):
        c1, c2 = st.columns(2)
        pillar_name = c1.selectbox("Trụ cột", list(pillar_map))
        goal_type = c2.radio("Loại mục tiêu", list(GOAL_TYPES), format_func=GOAL_TYPES.get, horizontal=True)
        title = st.text_input("Tên mục tiêu", placeholder="Ví dụ: Đọc 24 cuốn sách trong năm")
        description = st.text_area("Mô tả (tùy chọn)", height=80)
        c3, c4, c5 = st.columns(3)
        target_value = c3.number_input("Khối lượng mục tiêu", min_value=0.1, value=24.0, step=1.0)
        unit = c4.text_input("Đơn vị", value="quyển")
        frequency = c5.slider("Số buổi/tuần", 1, 7, 3)
        c6, c7, c8 = st.columns(3)
        start_date = c6.date_input("Bắt đầu", value=date.today())
        deadline = c7.date_input("Hạn chót", value=date.today() + timedelta(days=365))
        daily_limit = c8.number_input("Giới hạn mỗi ngày (0 = bỏ qua)", min_value=0.0, value=0.0, step=5.0)
        c9, c10 = st.columns(2)
        is_habit = c9.checkbox("Ghim như Hard Habit (việc bắt buộc mỗi ngày)")
        verification = c10.selectbox("Mức xác minh bằng chứng", list(VERIFY), format_func=VERIFY.get, index=1)
        submitted = st.form_submit_button("Tạo mục tiêu", type="primary")

    if submitted:
        if len(title.strip()) < 3:
            st.warning("Tên mục tiêu cần ít nhất 3 ký tự.")
        elif deadline <= start_date:
            st.warning("Hạn chót phải sau ngày bắt đầu.")
        else:
            payload = {
                "pillar_id": pillar_map[pillar_name],
                "title": title.strip(),
                "description": description.strip(),
                "goal_type": goal_type,
                "target_value": float(target_value),
                "unit": unit.strip() or "đơn vị",
                "frequency_per_week": int(frequency),
                "is_hard_habit": bool(is_habit),
                "daily_throughput_limit": float(daily_limit) or None,
                "start_date": start_date.isoformat(),
                "deadline": deadline.isoformat(),
                "verification_level": verification,
                "milestones": [],
            }
            try:
                res = api.create_goal(payload)
            except Exception as exc:
                st.error(f"Không tạo được mục tiêu: {exc}")
            else:
                st.success(f"Đã tạo mục tiêu “{res.get('title', title.strip())}”. Xem ở tab Cây mục tiêu.")

# ---------- Tab 3: sửa hoặc điều chỉnh ----------
with tab_edit:
    if not flat:
        st.info("Chưa có mục tiêu để sửa.")
    else:
        options = {node["id"]: f"{'— ' * depth}{node.get('title', '')} ({LEVELS.get(node.get('level'), '')})"
                   for depth, node in flat}
        goal_id = st.selectbox("Chọn mục tiêu", list(options), format_func=options.get, key="edit_goal_pick")
        node = next(n for _, n in flat if n["id"] == goal_id)
        st.caption(f"Phiên bản hiện tại: v{node.get('version', 1)} · Hạn: {node.get('deadline', '—')}")

        if not node.get("is_locked"):
            # Mục tiêu chưa khóa: sửa tự do (PUT /goals/{id}).
            with st.form("edit_unlocked_form"):
                new_title = st.text_input("Tên mục tiêu", value=node.get("title", ""))
                new_target = st.number_input("Khối lượng mục tiêu", min_value=0.1,
                                             value=float(node.get("target_value") or 1.0), step=1.0)
                try:
                    default_deadline = date.fromisoformat(str(node.get("deadline")))
                except ValueError:
                    default_deadline = date.today() + timedelta(days=30)
                new_deadline = st.date_input("Hạn chót", value=default_deadline)
                new_habit = st.checkbox("Hard Habit", value=bool(node.get("is_hard_habit", False)))
                save = st.form_submit_button("Lưu thay đổi", type="primary")
            if save:
                # Backend cập nhật title/target/deadline/is_hard_habit; các trường còn lại chỉ để qua validate.
                payload = {
                    "pillar_id": next(iter(pillar_map.values())),
                    "title": new_title.strip(),
                    "description": "",
                    "goal_type": node.get("goal_type", "measurable"),
                    "target_value": float(new_target),
                    "unit": node.get("unit") or "đơn vị",
                    "frequency_per_week": 3,
                    "is_hard_habit": bool(new_habit),
                    "start_date": date.today().isoformat(),
                    "deadline": new_deadline.isoformat(),
                    "verification_level": "encouraged",
                    "milestones": [],
                }
                try:
                    api.update_goal(goal_id, payload)
                    st.success("Đã lưu thay đổi.")
                except Exception as exc:
                    st.error(f"Không lưu được: {exc}")

            if st.button("🔒 Khóa mục tiêu này", key="lock_goal_btn"):
                try:
                    api.lock_goal(goal_id)
                    st.success("Đã khóa. Mọi thay đổi sau này cần ghi rõ lý do và được lưu lịch sử.")
                except Exception as exc:
                    st.error(f"Không khóa được: {exc}")
        else:
            # Mục tiêu đã khóa: chỉ được sửa có kiểm soát (POST /goals/{id}/revise).
            st.info("Mục tiêu đã khóa. Mỗi thay đổi cần lý do và sẽ được lưu vào lịch sử phiên bản.")
            with st.form("revise_locked_form"):
                reason = st.text_area("Lý do thay đổi (tối thiểu 5 ký tự)", height=80)
                new_title = st.text_input("Tên mới (để trống nếu không đổi)")
                use_target = st.checkbox("Đổi khối lượng mục tiêu")
                new_target = st.number_input("Khối lượng mới", min_value=0.1,
                                             value=float(node.get("target_value") or 1.0), step=1.0)
                use_deadline = st.checkbox("Đổi hạn chót")
                try:
                    cur_deadline = date.fromisoformat(str(node.get("deadline")))
                except ValueError:
                    cur_deadline = date.today() + timedelta(days=30)
                new_deadline = st.date_input("Hạn chót mới", value=cur_deadline)
                revise = st.form_submit_button("Xác nhận điều chỉnh", type="primary")
            if revise:
                if len(reason.strip()) < 5:
                    st.warning("Hãy ghi lý do thay đổi (ít nhất 5 ký tự).")
                else:
                    payload = {"reason": reason.strip()}
                    if new_title.strip():
                        payload["new_title"] = new_title.strip()
                    if use_target:
                        payload["new_target_value"] = float(new_target)
                    if use_deadline:
                        payload["new_deadline"] = new_deadline.isoformat()
                    try:
                        res = api.revise_goal(goal_id, payload)
                        st.success(f"Đã lưu điều chỉnh · lên phiên bản v{res.get('new_version', res.get('version', ''))}.")
                    except Exception as exc:
                        st.error(f"Không điều chỉnh được: {exc}")