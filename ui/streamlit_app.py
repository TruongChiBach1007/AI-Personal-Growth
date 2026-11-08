import streamlit as st

from ui import setup_page

st.set_page_config(
    page_title="AI Personal OS · Không gian phát triển cá nhân",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded",
)

setup_page()

st.markdown(
    """
    <div class="eyebrow">PERSONAL OPERATING SYSTEM</div>
    <div class="hero-panel">
        <div class="hero-kicker">Your goals, with a clear direction</div>
        <div class="hero-title">Biến mục tiêu lớn thành tiến bộ mỗi ngày.</div>
        <div class="hero-copy">Một không gian duy nhất để định hướng cuộc sống, phân rã mục tiêu, theo dõi thói quen và ghi nhận những gì bạn thực sự hoàn thành.</div>
        <div class="hero-chip">✦ Plan with intention · Execute with evidence</div>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown('<div class="section-heading"><span class="section-dot"></span><h2 style="margin:0">Một hệ thống. Bốn bước phát triển.</h2></div>', unsafe_allow_html=True)
st.caption("Tổ chức tầm nhìn, giữ nhịp thực thi và nhìn thấy tiến bộ của chính mình.")

c1, c2, c3 = st.columns(3, gap="large")
with c1:
    st.markdown('<div class="feature-card"><div class="feature-icon">◈</div><div class="feature-title">Life Audit</div><div class="feature-copy">Nhìn lại các trụ cột quan trọng, xác định lĩnh vực cần ưu tiên và tạo định hướng phát triển cân bằng.</div></div>', unsafe_allow_html=True)
with c2:
    st.markdown('<div class="feature-card"><div class="feature-icon">⌘</div><div class="feature-title">AI Planner</div><div class="feature-copy">Kết nối mục tiêu năm với kế hoạch tháng, tuần và những hành động cụ thể trong ngày.</div></div>', unsafe_allow_html=True)
with c3:
    st.markdown('<div class="feature-card"><div class="feature-icon">◉</div><div class="feature-title">Evidence & Growth</div><div class="feature-copy">Theo dõi tiến độ, tải minh chứng và quan sát sự nhất quán qua từng ngày.</div></div>', unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)
left, right = st.columns([1.35, 1], gap="large")
with left:
    with st.container(border=True):
        st.markdown("### Bắt đầu từ điều quan trọng nhất")
        st.write("Đừng cố hoàn thành tất cả cùng lúc. Hãy chọn một mục tiêu có ý nghĩa, chia nhỏ thành bước tiếp theo và bắt đầu thực hiện.")
        if st.session_state.get("logged_in", False):
            st.page_link("pages/Dashboard.py", label="Mở Dashboard", icon="↗️")
        else:
            st.page_link("pages/Auth.py", label="Đăng nhập để bắt đầu", icon="↗️")
with right:
    with st.container(border=True):
        st.markdown("### Không gian của bạn")
        if st.session_state.get("logged_in", False) and st.session_state.get("user"):
            st.success(f"Đang đăng nhập: {st.session_state.user.get('username', 'User')}")
            st.caption("Các trang Dashboard, Mục tiêu và Theo dõi 30 ngày đã sẵn sàng.")
        else:
            st.markdown('<div class="info-banner">Đăng nhập hoặc tạo tài khoản để bắt đầu sử dụng không gian cá nhân.</div>', unsafe_allow_html=True)
            st.page_link("pages/Auth.py", label="Đăng nhập / Tạo tài khoản", icon="🔑")

st.markdown("<div class='muted-small' style='text-align:center;margin-top:2rem'>AI Personal OS · Build a life by design, one day at a time.</div>", unsafe_allow_html=True)
