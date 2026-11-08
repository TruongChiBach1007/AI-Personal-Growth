import streamlit as st

st.set_page_config(
    page_title="Mục tiêu 4 cấp · AI Personal OS",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)

from ui import page_heading, setup_page

setup_page()
page_heading("GOAL ARCHITECTURE", "Mục tiêu 4 cấp", "Từ tầm nhìn năm đến những hành động có thể bắt đầu ngay hôm nay.")

try:
    data = st.session_state.api_client.get_goal_hierarchy_data()
except Exception as exc:
    st.error(f"Không thể tải dữ liệu mục tiêu: {exc}")
    st.stop()

# Calculate level summaries for the hierarchy overview.
year_goals = data.get("year_goals", [])
month_tasks = data.get("month_tasks", [])
week_tasks = data.get("week_tasks", [])
day_tasks = data.get("day_tasks", [])

avg_year = sum(float(item.get("progress", 0)) for item in year_goals) / len(year_goals) if year_goals else 0
avg_month = sum(float(item.get("progress", 0)) for item in month_tasks) / len(month_tasks) if month_tasks else 0
avg_week = sum(float(item.get("progress", 0)) for item in week_tasks) / len(week_tasks) if week_tasks else 0
day_done_initial = sum(1 for item in day_tasks if item.get("completed"))
day_rate = day_done_initial / len(day_tasks) if day_tasks else 0

st.markdown('<div class="section-heading"><span class="section-dot"></span><h2 style="margin:0">Bức tranh tổng thể</h2></div>', unsafe_allow_html=True)
levels = st.columns(4, gap="medium")
level_data = [
    ("01 · TẦM NHÌN NĂM", f"{avg_year:.0%}", f"{len(year_goals)} mục tiêu", "#f0edff", "#6550cb"),
    ("02 · KẾ HOẠCH THÁNG", f"{avg_month:.0%}", f"{len(month_tasks)} cột mốc", "#eaf2ff", "#3869ba"),
    ("03 · ƯU TIÊN TUẦN", f"{avg_week:.0%}", f"{len(week_tasks)} đầu việc", "#eaf8f3", "#16866a"),
    ("04 · HÀNH ĐỘNG NGÀY", f"{day_rate:.0%}", f"{day_done_initial}/{len(day_tasks)} hoàn thành", "#fff4e5", "#b77b22"),
]
for col, (label, value, sub, bg, fg) in zip(levels, level_data):
    with col:
        st.markdown(
            f'<div class="goal-level"><div class="goal-level-kicker">{label}</div>'
            f'<div class="goal-level-value">{value}</div>'
            f'<div style="color:{fg};font-size:.76rem;font-weight:700">{sub}</div>'
            f'<div style="height:5px;background:#eff0f5;border-radius:99px;margin-top:.75rem;overflow:hidden">'
            f'<div style="height:5px;width:{max(0,min(100,float(value.strip("%")))):.1f}%;background:{fg};border-radius:99px"></div></div></div>',
            unsafe_allow_html=True,
        )

st.markdown("<br>", unsafe_allow_html=True)
left, right = st.columns(2, gap="large")

with left:
    with st.container(border=True):
        st.markdown("### 🎯 Tầm nhìn năm")
        st.caption("Các kết quả lớn được giữ ổn định trong cả năm.")
        if not year_goals:
            st.info("Chưa có mục tiêu năm.")
        for goal in year_goals:
            progress = max(0.0, min(1.0, float(goal.get("progress", 0))))
            st.markdown(f"**{goal.get('title', 'Mục tiêu chưa đặt tên')}**")
            st.caption(f"Tiến độ cộng dồn · {progress:.0%}")
            st.progress(progress)

with right:
    with st.container(border=True):
        st.markdown("### 🗓️ Kế hoạch tháng")
        st.caption("Những cột mốc quan trọng trong tháng hiện tại.")
        if not month_tasks:
            st.info("Chưa có mục tiêu tháng.")
        for task in month_tasks:
            progress = max(0.0, min(1.0, float(task.get("progress", 0))))
            st.markdown(f"**{task.get('title', 'Mục tiêu chưa đặt tên')}**")
            st.caption(f"Tiến độ · {progress:.0%}")
            st.progress(progress)

with left:
    with st.container(border=True):
        st.markdown("### 📅 Ưu tiên tuần")
        st.caption("Các đầu việc giúp chuyển mục tiêu tháng thành kết quả cụ thể.")
        if not week_tasks:
            st.info("Chưa có mục tiêu tuần.")
        for task in week_tasks:
            progress = max(0.0, min(1.0, float(task.get("progress", 0))))
            st.markdown(f"**{task.get('title', 'Nhiệm vụ chưa đặt tên')}**")
            st.caption(f"Tiến độ · {progress:.0%}")
            st.progress(progress)

with right:
    with st.container(border=True):
        st.markdown("### ☀️ Hành động hôm nay")
        st.caption("Đánh dấu công việc đã xong và gửi minh chứng khi cần.")
        completed_count = 0
        if not day_tasks:
            st.info("Chưa có nhiệm vụ trong ngày.")
        for task in day_tasks:
            task_col, upload_col = st.columns([3.2, 1.4], vertical_alignment="center")
            with task_col:
                checked = st.checkbox(
                    task.get("title", "Nhiệm vụ"),
                    value=bool(task.get("completed", False)),
                    key=f"goal_day_{task.get('id')}",
                )
                if checked:
                    completed_count += 1
            with upload_col:
                with st.popover("Nộp ảnh", use_container_width=True):
                    st.markdown(f"**Minh chứng:** {task.get('title', 'Nhiệm vụ')}")
                    uploaded = st.file_uploader(
                        "Ảnh JPG hoặc PNG",
                        type=["jpg", "jpeg", "png"],
                        key=f"evidence_file_{task.get('id')}",
                    )
                    if uploaded is not None:
                        st.image(uploaded, caption="Ảnh xem trước", use_container_width=True)
                        if st.button("Gửi minh chứng", key=f"send_evidence_{task.get('id')}", type="primary", use_container_width=True):
                            try:
                                result = st.session_state.api_client.upload_evidence(task["id"], uploaded)
                                st.success(result.get("message", "Đã gửi minh chứng."))
                                if "confidence" in result:
                                    st.info(f"AI Vision · Độ tin cậy {float(result['confidence']):.0%}")
                            except Exception as exc:
                                st.error(f"Không thể gửi minh chứng: {exc}")
        day_progress = completed_count / len(day_tasks) if day_tasks else 0
        st.markdown("---")
        st.markdown(f"**Tiến độ trong ngày · {completed_count}/{len(day_tasks)} ({day_progress:.0%})**")
        st.progress(day_progress)

st.markdown('<div class="info-banner">Gợi ý: giữ mục tiêu năm ở mức định hướng, sau đó cập nhật kế hoạch tháng và tuần để các hành động hằng ngày luôn có ngữ cảnh.</div>', unsafe_allow_html=True)
