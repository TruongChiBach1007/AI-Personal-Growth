from datetime import date, timedelta

import streamlit as st

st.set_page_config(
    page_title="AI Planner · AI Personal OS",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

from ui import page_heading, require_login, setup_page

setup_page()
page_heading(
    "AI PLANNER",
    "Biến mục tiêu bằng lời thành kế hoạch",
    "Mô tả mục tiêu tự nhiên. AI sẽ đề xuất bản nháp kèm giả định và điểm chưa chắc chắn. "
    "Bạn duyệt và chỉnh sửa trước khi kế hoạch được lưu.",
)

if not require_login():
    st.stop()

api = st.session_state.api_client

# Session keys: the draft and the request that produced it survive reruns.
st.session_state.setdefault("planner_request", None)
st.session_state.setdefault("planner_result", None)
st.session_state.setdefault("pending_lock_goal_id", None)

# Retry path: plan saved earlier but locking failed.
if st.session_state.pending_lock_goal_id is not None:
    with st.container(border=True):
        st.warning("Kế hoạch đã được lưu nhưng chưa khóa. Hãy khóa để bắt đầu theo dõi.")
        if st.button("Khóa kế hoạch ngay", type="primary", key="retry_lock"):
            try:
                api.lock_goal(st.session_state.pending_lock_goal_id)
            except Exception as exc:
                st.error(f"Vẫn chưa khóa được: {exc}")
            else:
                st.session_state.pending_lock_goal_id = None
                st.success("Đã khóa kế hoạch.")


try:
    pillars = api.get_pillars()
except Exception as exc:
    st.error(f"Không tải được danh mục trụ cột: {exc}")
    st.stop()

pillar_names = {p["name"]: p["id"] for p in pillars}

# ---------- Step 1: describe the goal ----------
with st.container(border=True):
    st.markdown("### 1 · Mô tả mục tiêu")
    with st.form("planner_input_form"):
        pillar_name = st.selectbox("Trụ cột", list(pillar_names.keys()))
        raw_goal = st.text_area(
            "Bạn muốn đạt điều gì?",
            placeholder="Ví dụ: Đọc 48 quyển sách trong năm nay, ưu tiên sách kỹ thuật",
            height=110,
        )
        col_a, col_b, col_c = st.columns(3)
        start = col_a.date_input("Bắt đầu", value=date.today())
        deadline = col_b.date_input("Hạn chót", value=date.today() + timedelta(days=365))
        daily_limit = col_c.number_input(
            "Giới hạn mỗi ngày (tùy chọn, 0 = bỏ qua)", min_value=0.0, value=0.0, step=5.0
        )
        is_habit = st.checkbox("Đây là thói quen cần làm mỗi ngày (Hard Habit)")
        draft_clicked = st.form_submit_button("Tạo bản nháp", type="primary")

if draft_clicked:
    if len(raw_goal.strip()) < 5:
        st.warning("Hãy mô tả mục tiêu ít nhất vài từ để AI có thể đề xuất.")
    elif deadline <= start:
        st.warning("Hạn chót phải sau ngày bắt đầu.")
    else:
        payload = {
            "pillar_id": pillar_names[pillar_name],
            "raw_goal_statement": raw_goal.strip(),
            "is_hard_habit": is_habit,
            "daily_throughput_limit": daily_limit or None,
            "start_date": start.isoformat(),
            "deadline": deadline.isoformat(),
        }
        with st.spinner("AI đang phân tích và lập bản nháp…"):
            try:
                st.session_state.planner_result = api.planner_draft(payload)
                st.session_state.planner_request = payload
            except Exception as exc:
                st.session_state.planner_result = None
                st.error(f"AI chưa trả được bản nháp, bạn có thể tạo mục tiêu thủ công: {exc}")

result = st.session_state.planner_result
request = st.session_state.planner_request

if not result:
    st.stop()

draft = result.get("draft", {})
capacity = result.get("capacity_warning") or {}

# ---------- Step 2: clarifying questions (only when AI needs more info) ----------
if draft.get("needs_clarification") and draft.get("clarifying_questions"):
    with st.container(border=True):
        st.markdown("### 2 · AI cần thêm thông tin")
        with st.form("planner_clarify_form"):
            answers = {}
            for i, q in enumerate(draft["clarifying_questions"][:3]):
                answers[q] = st.text_input(q, key=f"clarify_{i}")
            if st.form_submit_button("Cập nhật bản nháp"):
                filled = {k: v for k, v in answers.items() if v.strip()}
                if not filled:
                    st.warning("Trả lời ít nhất một câu hỏi để AI cập nhật.")
                else:
                    payload = dict(request, user_answers=filled)
                    with st.spinner("Đang cập nhật bản nháp…"):
                        try:
                            st.session_state.planner_result = api.planner_draft(payload)
                            st.session_state.planner_request = payload
                            ok = True
                        except Exception as exc:
                            ok = False
                            st.error(f"Không cập nhật được bản nháp: {exc}")
                    if ok:
                        st.rerun()
    st.stop()

# ---------- Step 3: review and edit the draft ----------
st.markdown("### 2 · Xem và chỉnh bản nháp")

if capacity.get("is_overloaded"):
    with st.container(border=True):
        st.warning(
            f"⚠ Kế hoạch này vượt quỹ thời gian ở {capacity.get('overloaded_days_count', 0)} ngày. "
            "Bạn nên giảm phạm vi hoặc kéo dài hạn chót trước khi xác nhận."
        )
        for rec in capacity.get("recommendations", [])[:3]:
            st.write(f"• {rec}")
        st.caption(
            f"Quỹ thời gian: {capacity.get('free_hours_per_day', 0)} giờ/ngày "
            f"({capacity.get('daily_limit_minutes', 0)} phút)"
        )
else:
    st.success("✓ Kế hoạch nằm trong quỹ thời gian của bạn.")

col_left, col_right = st.columns([1.4, 1], gap="large")

with col_left:
    with st.container(border=True):
        st.markdown("#### Mục tiêu")
        with st.container():
            title = st.text_input("Tên mục tiêu", value=draft.get("suggested_title", ""))
            c1, c2 = st.columns(2)
            target = c1.number_input(
                "Khối lượng mục tiêu", min_value=0.1, value=float(draft.get("target_value") or 1.0)
            )
            unit = c2.text_input("Đơn vị", value=draft.get("unit", "quyển"))
            goal_types = ["measurable", "project", "habit"]
            goal_labels = {"measurable": "Đo lường được", "project": "Dự án có deadline", "habit": "Thói quen"}
            current_type = draft.get("goal_type", "measurable")
            goal_type = st.selectbox(
                "Loại mục tiêu",
                goal_types,
                index=goal_types.index(current_type) if current_type in goal_types else 0,
                format_func=lambda k: goal_labels[k],
            )
            verification = st.radio(
                "Mức xác minh bằng chứng",
                ["encouraged", "required", "auto"],
                format_func=lambda k: {
                    "encouraged": "Khuyến khích",
                    "required": "Bắt buộc",
                    "auto": "Tự động",
                }[k],
                horizontal=True,
            )

    with st.container(border=True):
        st.markdown("#### Các cột mốc")
        milestones = draft.get("milestones", [])
        if not milestones:
            st.caption("Bản nháp chưa có cột mốc.")
        for m in milestones:
            st.markdown(
                f"**{m.get('order_index', '•')}. {m.get('title', '')}** — "
                f"{m.get('estimated_hours', 0)} giờ · hạn sau {m.get('deadline_offset_days', 0)} ngày"
            )

with col_right:
    with st.container(border=True):
        st.markdown("#### Giả định của AI")
        for a in draft.get("assumptions", []) or ["Không có giả định nào."]:
            st.write(f"– {a}")
    with st.container(border=True):
        st.markdown("#### Điểm chưa chắc chắn")
        for u in draft.get("uncertainties", []) or ["Không có."]:
            st.write(f"– {u}")

# ---------- Step 4: confirm and save ----------
st.markdown("<br>", unsafe_allow_html=True)
st.caption("Chưa có gì được lưu cho đến khi bạn xác nhận.")
if st.button("Xác nhận và lưu kế hoạch", type="primary", use_container_width=True):
    confirmed = dict(draft)
    confirmed["suggested_title"] = title.strip() or draft.get("suggested_title", "")
    confirmed["target_value"] = float(target)
    confirmed["unit"] = unit.strip() or draft.get("unit", "")
    confirmed["goal_type"] = goal_type
    confirm_payload = {
        "pillar_id": request["pillar_id"],
        "start_date": request["start_date"],
        "deadline": request["deadline"],
        "verification_level": verification,
        "confirmed_draft": confirmed,
    }
    try:
        saved = api.planner_confirm(confirm_payload)
    except Exception as exc:
        st.error(f"Lưu kế hoạch thất bại: {exc}")
    else:
        # /planner/confirm saves but does NOT lock; the plan must be locked explicitly.
        year_goal_id = (saved.get("plan_summary") or {}).get("year_goal_id")
        if year_goal_id is None:
            st.error("Đã lưu nhưng không nhận được mã mục tiêu để khóa. Vui lòng kiểm tra lại ở Mục tiêu 4 cấp.")
        else:
            try:
                api.lock_goal(year_goal_id)
            except Exception as exc:
                st.session_state.pending_lock_goal_id = year_goal_id
                st.warning(f"Đã lưu kế hoạch nhưng chưa khóa được: {exc}")
            else:
                st.success("Đã lưu và khóa kế hoạch. Từ giờ mọi thay đổi cần ghi rõ lý do và được lưu lịch sử.")
            st.session_state.planner_result = None
            st.session_state.planner_request = None
            st.page_link("pages/Goal_Hierarchy.py", label="Xem cây mục tiêu 4 cấp", icon="🎯")