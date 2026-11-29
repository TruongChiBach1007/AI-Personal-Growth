import streamlit as st

from html import escape

from ui import first_name, render_personal_summary, setup_page

st.set_page_config(
    page_title="AI Personal OS · Không gian phát triển cá nhân",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="expanded",
)

setup_page()

user = st.session_state.get("user") or {}
is_logged_in = bool(st.session_state.get("logged_in", False) and user)

if is_logged_in:
    occupation = (user.get("occupation") or "").strip()
    main_goal = (user.get("main_goal") or "").strip()
    goal_preview = main_goal if len(main_goal) <= 160 else main_goal[:157].rstrip() + "..."
    chip_html = f'<div class="hero-chip">✦ {escape(occupation)}</div>' if occupation else ""
    st.markdown(
        f'<div class="eyebrow">TỔNG QUAN</div>'
        f'<div class="hero-panel">'
        f'<div class="hero-kicker">Welcome back</div>'
        f'<div class="hero-title">Welcome, {escape(first_name(user))}</div>'
        f'<div class="hero-copy">{escape(goal_preview) if goal_preview else "Hãy cùng biến mục tiêu lớn thành tiến bộ mỗi ngày."}</div>'
        f'{chip_html}'
        f'</div>',
        unsafe_allow_html=True,
    )
    with st.container(border=True):
        hdr_c1, hdr_c2 = st.columns([2.2, 1], vertical_alignment="center")
        with hdr_c1:
            st.markdown("### Thông tin cá nhân & Bản đồ ưu tiên 4 trụ cột")
            st.caption("AI tự động phân bổ thời gian và cường độ kế hoạch dựa trên thứ tự ưu tiên Life Audit của bạn.")
        with hdr_c2:
            if st.button("🧭 Làm lại Trắc nghiệm Đầu vào & Ưu tiên", width="stretch"):
                st.session_state.force_retake_onboarding = True
                st.session_state.onboarding_step = 0
                st.switch_page("pages/Onboarding.py")
        render_personal_summary(user)
    st.markdown("<br>", unsafe_allow_html=True)
else:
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
st.caption("Tổ chức tầm nhìn, giữ nhịp thực thi và nhìn thấy tiến bộ của chính mình.")

c1, c2, c3 = st.columns(3, gap="large")
with c1:
    st.markdown('<div class="feature-card"><div class="feature-icon">◈</div><div class="feature-title">Life Audit</div><div class="feature-copy">Nhìn lại các trụ cột quan trọng, xác định lĩnh vực cần ưu tiên và tạo định hướng phát triển cân bằng.</div></div>', unsafe_allow_html=True)
with c2:
    st.markdown('<div class="feature-card"><div class="feature-icon">⌘</div><div class="feature-title">AI Expert & Notebook</div><div class="feature-copy">Trò chuyện cùng chuyên gia của từng trụ cột, đính kèm PDF/YouTube để phân tích và lập kế hoạch cá nhân hóa.</div></div>', unsafe_allow_html=True)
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
