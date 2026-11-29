from html import escape

import streamlit as st

from ui import (
    render_greeting_streak_header,
    render_personal_summary,
    render_roadmap_card,
    setup_page,
)

st.set_page_config(
    page_title="AI Personal OS · Trang chủ",
    page_icon="🏡",
    layout="wide",
    initial_sidebar_state="expanded",
)

setup_page()

api = st.session_state.api_client
user = st.session_state.get("user") or {}
is_logged_in = bool(st.session_state.get("logged_in", False) and user)

tasks = []
goals_data = {}
tracker_data = {}
if is_logged_in:
    try:
        tasks = api.get_today_tasks() or []
    except Exception:
        tasks = []
    try:
        goals_data = api.get_goal_hierarchy_data() or {}
    except Exception:
        goals_data = {}
    try:
        tracker_data = api.get_monthly_tracker_data() or {}
    except Exception:
        tracker_data = {}

# 1. Header lời chào + chuỗi điểm danh 7 ngày
render_greeting_streak_header(user if is_logged_in else None, tasks, tracker_data)

# 2. Dải 7 thẻ pastel dán washi-tape ("Hôm nay làm gì?")
st.markdown(
    """
    <div class="nb-section-row">
        <div class="nb-section-title">Hôm nay làm gì?</div>
        <div class="nb-section-sub">— Mỗi ngày một chút, đều đặn là được.</div>
    </div>
    """,
    unsafe_allow_html=True,
)

FEATURE_CARDS = [
    {
        "badge": f"{len(tasks)} VIỆC" if is_logged_in else "HÔM NAY",
        "title": "Nhiệm vụ",
        "desc": "Hoàn thành từng việc nhỏ, tích xanh mỗi ngày",
        "cls": "washi-blue",
        "tape": "#9ec2eb",
        "icon": "📝",
        "page": "pages/Dashboard.py",
        "label": "Mở nhiệm vụ",
    },
    {
        "badge": "4 CẤP ĐỘ",
        "title": "Mục tiêu",
        "desc": "Chia tầm nhìn năm thành từng bước tuần",
        "cls": "washi-purple",
        "tape": "#c5a2ed",
        "icon": "🎯",
        "page": "pages/Goal_Hierarchy.py",
        "label": "Xem mục tiêu",
    },
    {
        "badge": "4 TRỤ CỘT",
        "title": "AI Chuyên gia",
        "desc": "Hỏi đáp cùng cố vấn, lập kế hoạch riêng",
        "cls": "washi-peach",
        "tape": "#f2b680",
        "icon": "🧠",
        "page": "pages/AI_Planner.py",
        "label": "Mở AI Planner",
    },
    {
        "badge": "AI DUYỆT",
        "title": "Minh chứng",
        "desc": "Tải ảnh hoàn thành để AI xác nhận ngay",
        "cls": "washi-mint",
        "tape": "#85cba4",
        "icon": "📷",
        "page": "pages/Evidence.py",
        "label": "Gửi minh chứng",
    },
    {
        "badge": "30 NGÀY",
        "title": "Chuỗi tiến độ",
        "desc": "Quan sát nhịp độ đều đặn xuyên suốt tháng",
        "cls": "washi-pink",
        "tape": "#ea99ba",
        "icon": "🗓️",
        "page": "pages/Month_Tracker.py",
        "label": "Xem lịch 30 ngày",
    },
    {
        "badge": "CÂN BẰNG",
        "title": "Life Audit",
        "desc": "Chấm điểm 4 trụ cột và ưu tiên thời gian",
        "cls": "washi-cream",
        "tape": "#d9c27d",
        "icon": "🧭",
        "page": "pages/Life_Audit.py",
        "label": "Đánh giá ngay",
    },
    {
        "badge": "HÀNG TUẦN",
        "title": "Tổng kết",
        "desc": "Nhìn lại tuần qua và tinh chỉnh lộ trình",
        "cls": "washi-sky",
        "tape": "#9bbbe8",
        "icon": "🗺️",
        "page": "pages/Weekly_Review.py",
        "label": "Xem tổng kết",
    },
]

card_cols = st.columns(7, gap="small")
for col, card in zip(card_cols, FEATURE_CARDS):
    with col:
        st.markdown(
            f"""
            <div class="washi-card {card['cls']}">
                <div class="washi-tape" style="background:{card['tape']}"></div>
                <div>
                    <div class="washi-pill">{escape(card['badge'])}</div>
                    <div class="washi-title">{escape(card['title'])}</div>
                    <div class="washi-desc">{escape(card['desc'])}</div>
                </div>
                <div class="washi-art">
                    <span style="font-size:2.35rem;filter:drop-shadow(0 4px 6px rgba(43,35,24,0.12))">{card['icon']}</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.page_link(card["page"], label=card["label"], use_container_width=True)

st.markdown("<div style='height:0.65rem'></div>", unsafe_allow_html=True)

# 3. Hai khối chính bên dưới: Kế hoạch hôm nay (trái) & Lộ trình (phải)
left_col, right_col = st.columns([1.68, 1], gap="large")

with left_col:
    with st.container(border=True):
        st.markdown('<span class="sand-panel-marker"></span><div class="sand-tape"></div>', unsafe_allow_html=True)
        done_count = sum(1 for t in tasks if t.get("status") == "completed")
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

        if not is_logged_in:
            st.markdown(
                """
                <div class="plan-row active">
                    <div class="plan-row-left">
                        <div class="plan-icon">🔑</div>
                        <div>
                            <div class="plan-cat">Bắt đầu</div>
                            <div class="plan-name">Đăng nhập để xem kế hoạch & điểm danh mỗi ngày</div>
                        </div>
                    </div>
                    <span class="plan-cta-pill">Đăng nhập</span>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.page_link("pages/Auth.py", label="Đăng nhập / Tạo tài khoản ngay", icon="🔑")
        elif not tasks:
            st.markdown(
                """
                <div class="plan-row">
                    <div class="plan-row-left">
                        <div class="plan-icon">✨</div>
                        <div>
                            <div class="plan-cat">Chưa có nhiệm vụ</div>
                            <div class="plan-name">Hãy dùng AI Chuyên gia & Planner để tạo kế hoạch hôm nay</div>
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.page_link("pages/AI_Planner.py", label="Lập kế hoạch với AI", icon="🧠")
        else:
            first_pending_marked = False
            for task in tasks[:6]:
                is_done = task.get("status") == "completed"
                pillar = escape(str(task.get("pillar") or "Nhiệm vụ"))
                title = escape(str(task.get("title") or "Nhiệm vụ chưa đặt tên"))
                goal_parent = escape(str(task.get("goal_parent") or ""))
                mins = int(task.get("estimated_minutes") or 15)
                is_active = (not is_done) and (not first_pending_marked)
                if is_active:
                    first_pending_marked = True

                row_cls = "plan-row active" if is_active else "plan-row"
                name_cls = "plan-name done" if is_done else "plan-name"
                icon = "✅" if is_done else ("🔥" if task.get("is_hard_habit") else "📌")
                subtitle = f" • {goal_parent}" if goal_parent else ""

                if is_done:
                    right_badge = '<span class="plan-badge-done">ĐÃ XONG</span>'
                elif is_active:
                    right_badge = '<span class="plan-cta-pill">Tiếp theo</span>'
                else:
                    right_badge = f'<span class="plan-time">🕒 ~{mins} phút</span>'

                st.markdown(
                    f"""
                    <div class="{row_cls}">
                        <div class="plan-row-left">
                            <div class="plan-icon">{icon}</div>
                            <div>
                                <div class="plan-cat">{pillar}</div>
                                <div class="{name_cls}">{title}{subtitle}</div>
                            </div>
                        </div>
                        {right_badge}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            st.page_link("pages/Dashboard.py", label="Mở toàn bộ danh sách & gửi minh chứng →", icon="📋")

with right_col:
    render_roadmap_card(
        goals_data=goals_data,
        tasks=tasks,
        main_goal_text=str(user.get("main_goal") or ""),
    )
    st.markdown("<div style='height:0.4rem'></div>", unsafe_allow_html=True)
    st.page_link("pages/Goal_Hierarchy.py", label="Mở bản đồ Mục tiêu 4 cấp →", icon="🎯", use_container_width=True)

# 4. Hồ sơ ưu tiên 4 trụ cột (gọn gàng trong expander để giữ bố cục sạch như ảnh mẫu)
if is_logged_in:
    st.markdown("<div style='height:0.7rem'></div>", unsafe_allow_html=True)
    with st.expander("🧭 Thông tin cá nhân & Bản đồ ưu tiên 4 trụ cột (Life Audit)", expanded=False):
        hdr_c1, hdr_c2 = st.columns([2.2, 1], vertical_alignment="center")
        with hdr_c1:
            st.caption("AI tự động phân bổ thời gian và cường độ kế hoạch dựa trên thứ tự ưu tiên Life Audit của bạn.")
        with hdr_c2:
            if st.button("🧭 Làm lại Trắc nghiệm Đầu vào", use_container_width=True):
                st.session_state.force_retake_onboarding = True
                st.session_state.onboarding_step = 0
                st.switch_page("pages/Onboarding.py")
        render_personal_summary(user)