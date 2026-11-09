import streamlit as st
from datetime import date
from ui import page_heading, require_login, setup_page

st.set_page_config(page_title="Tạo mục tiêu · AI Personal OS", page_icon="➕", layout="wide")
setup_page()
page_heading(
    "MỤC TIÊU MỚI",
    "Tạo mục tiêu năm",
    "Nhập mục tiêu, hệ thống phân rã thành tháng, tuần và ngày. Kiểm tra kế hoạch rồi mới khóa.",
)

if not require_login():
    st.stop()

api = st.session_state.api_client
TYPES = {
    "measurable": "Đo lường (ví dụ: đọc 48 quyển)",
    "project": "Dự án có deadline",
    "habit": "Thói quen",
}
VERIFY = {
    "encouraged": "Khuyến khích minh chứng",
    "required": "Bắt buộc minh chứng",
    "auto": "Tự động",
}

if "created_goal" not in st.session_state:
    st.session_state.created_goal = None

try:
    pillars = api.get_pillars()
except Exception as exc:
    st.error(f"Không tải được danh mục trụ cột: {exc}")
    st.stop()

with st.form("new_goal_form"):
    pillar = st.selectbox("Trụ cột", pillars, format_func=lambda p: p["name"])
    title = st.text_input("Tên mục tiêu", placeholder="Ví dụ: Đọc 48 quyển sách trong năm")
    description = st.text_area("Mô tả (tuỳ chọn)")
    goal_type = st.radio("Loại mục tiêu", list(TYPES), format_func=TYPES.get, horizontal=True)

    c1, c2, c3 = st.columns(3)
    target = c1.number_input("Khối lượng mục tiêu", min_value=0.1, value=48.0, step=1.0)
    unit = c2.text_input("Đơn vị", value="quyển")
    freq = c3.number_input("Số lần/tuần (chỉ cho thói quen)", min_value=1, max_value=7, value=3)

    c4, c5 = st.columns(2)
    start = c4.date_input("Ngày bắt đầu", value=date.today())
    deadline = c5.date_input("Hạn chót", value=date(date.today().year, 12, 31))

    verify = st.selectbox("Mức xác minh", list(VERIFY), format_func=VERIFY.get)
    hard = st.checkbox("Việc bắt buộc mỗi ngày (Hard Habit)")
    throughput = st.number_input(
        "Giới hạn tối đa mỗi ngày (0 = không đặt)", min_value=0.0, value=0.0, step=1.0
    )
    submit = st.form_submit_button("Tạo kế hoạch", type="primary")

if submit:
    if not title.strip():
        st.error("Vui lòng nhập tên mục tiêu.")
    elif deadline < start:
        st.error("Hạn chót phải sau ngày bắt đầu.")
    else:
        payload = {
            "pillar_id": pillar["id"],
            "title": title.strip(),
            "description": description.strip(),
            "goal_type": goal_type,
            "target_value": float(target),
            "unit": unit.strip() or "đơn vị",
            "frequency_per_week": int(freq) if goal_type == "habit" else None,
            "is_hard_habit": hard,
            "daily_throughput_limit": throughput or None,
            "start_date": start.isoformat(),
            "deadline": deadline.isoformat(),
            "verification_level": verify,
        }
        try:
            st.session_state.created_goal = api.create_goal(payload)
            st.success("Đã tạo kế hoạch. Hãy kiểm tra bên dưới trước khi khóa.")
        except Exception as exc:
            st.error(f"Không tạo được mục tiêu: {exc}")

created = st.session_state.created_goal
if created:
    st.divider()
    st.subheader("Xem lại kế hoạch")
    c1, c2, c3 = st.columns(3)
    c1.metric("Tháng được tạo", created.get("months_created", 0))
    c2.metric("Tuần được tạo", created.get("weeks_created", 0))
    c3.metric("Nhiệm vụ mẫu", created.get("sample_tasks_created", 0))
    st.caption("Kế hoạch chưa khóa. Sau khi khóa, mọi thay đổi phải ghi lý do và được lưu lại lịch sử.")

    if st.button("Khóa kế hoạch", type="primary"):
        try:
            result = api.lock_goal(created["year_goal_id"])
            st.success(result.get("message", "Đã khóa kế hoạch."))
            st.session_state.created_goal = None
        except Exception as exc:
            st.error(f"Không khóa được kế hoạch: {exc}")