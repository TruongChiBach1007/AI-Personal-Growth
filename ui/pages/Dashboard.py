from html import escape

import streamlit as st

st.set_page_config(
    page_title="Dashboard · AI Personal OS",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

from ui import page_heading, require_login, setup_page, status_pill

setup_page()
page_heading("OVERVIEW", "Dashboard cá nhân", "Một góc nhìn nhanh về những việc cần tập trung và tiến độ hôm nay.")

if not require_login():
    st.stop()

try:
    tasks = st.session_state.api_client.get_today_tasks()
except Exception as exc:
    st.error(f"Không thể tải danh sách nhiệm vụ: {exc}")
    st.stop()

completed = sum(1 for task in tasks if task.get("status") == "completed")
in_progress = sum(1 for task in tasks if task.get("status") == "in_progress")
pending = max(0, len(tasks) - completed - in_progress)
need_evidence = sum(1 for task in tasks if task.get("evidence_required"))
completion_rate = completed / len(tasks) if tasks else 0

username = (st.session_state.get("user") or {}).get("username", "bạn")
st.markdown(
    f'<div class="hero-panel"><div class="hero-kicker">TODAY · YOUR PERSONAL SPACE</div>'
    f'<div class="hero-title">Chào {escape(str(username))}, hôm nay bạn muốn tiến thêm bước nào?</div>'
    f'<div class="hero-copy">Tập trung vào những hành động nhỏ nhưng có ý nghĩa. Tiến độ được tạo nên từ sự nhất quán.</div>'
    f'<div class="hero-chip">{completed}/{len(tasks)} nhiệm vụ đã hoàn thành</div></div>',
    unsafe_allow_html=True,
)

m1, m2, m3, m4 = st.columns(4, gap="medium")
m1.metric("Tổng nhiệm vụ", len(tasks), help="Số nhiệm vụ được trả về cho hôm nay.")
m2.metric("Đã hoàn thành", completed)
m3.metric("Đang thực hiện", in_progress)
m4.metric("Cần minh chứng", need_evidence)

st.markdown('<div class="section-heading"><span class="section-dot"></span><h2 style="margin:0">Nhiệm vụ hôm nay</h2></div>', unsafe_allow_html=True)
st.caption(f"{completion_rate:.0%} nhiệm vụ đã hoàn thành · {pending} việc đang chờ bắt đầu")
st.progress(completion_rate)

if not tasks:
    with st.container(border=True):
        st.markdown("### Hôm nay chưa có nhiệm vụ")
        st.write("Khi có kế hoạch mới, các công việc cần thực hiện sẽ xuất hiện tại đây.")
else:
    for task in tasks:
        with st.container(border=True):
            col_status, col_details, col_action = st.columns([1.25, 4.5, 1.55], vertical_alignment="center")
            with col_status:
                st.markdown(status_pill(task.get("status", "pending")), unsafe_allow_html=True)
            with col_details:
                st.markdown(f'<div class="task-title">{escape(str(task.get("title", "Nhiệm vụ chưa đặt tên")))}</div>', unsafe_allow_html=True)
                pillar = task.get("pillar", "Chưa phân loại")
                parent = task.get("goal_parent", "Chưa liên kết mục tiêu")
                minutes = task.get("estimated_minutes", 0)
                st.markdown(f'<div class="task-meta">{escape(str(pillar))} &nbsp;·&nbsp; {escape(str(parent))} &nbsp;·&nbsp; {escape(str(minutes))} phút</div>', unsafe_allow_html=True)
                if task.get("evidence_required"):
                    st.caption("◎ Nhiệm vụ này yêu cầu minh chứng thực hiện.")
            with col_action:
                if task.get("status") != "completed":
                    if st.button("Đánh dấu xong", key=f"complete_{task.get('id')}", use_container_width=True):
                        api = st.session_state.api_client
                        try:
                            api.complete_task(task["id"], task.get("target_value", 1.0))
                        except Exception as exc:
                            st.error(f"Không thể cập nhật nhiệm vụ: {exc}")
                        else:
                            if api.use_mock:
                                st.toast("Đã ghi nhận thao tác trên giao diện mẫu.")
                            else:
                                st.rerun()
                else:
                    st.markdown('<span class="status-pill status-done">✓ Hoàn tất</span>', unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)
left, right = st.columns(2, gap="large")
with left:
    with st.container(border=True):
        st.markdown("### Tiếp tục với mục tiêu")
        st.write("Kiểm tra sự kết nối giữa mục tiêu năm và hành động trong ngày.")
        st.page_link("pages/Goal_Hierarchy.py", label="Mở phân rã mục tiêu", icon="➡️")
with right:
    with st.container(border=True):
        st.markdown("### Nhìn lại sự nhất quán")
        st.write("Quan sát tiến độ hoàn thành theo từng ngày trong tháng.")
        st.page_link("pages/Month_Tracker.py", label="Xem theo dõi 30 ngày", icon="➡️")
