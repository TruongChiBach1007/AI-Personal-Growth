from html import escape

import streamlit as st

from ui import (
    render_greeting_streak_header,
    render_personal_summary,
    setup_page,
)

st.set_page_config(
    page_title="AI Personal OS · Trang chủ",
    page_icon="🪐",
    layout="wide",
    initial_sidebar_state="expanded",
)

setup_page()

api = st.session_state.api_client
user = st.session_state.get("user") or {}
is_logged_in = bool(st.session_state.get("logged_in", False) and user)

tasks = []
tracker_data = {}
if is_logged_in:
    try:
        tasks = api.get_today_tasks() or []
    except Exception:
        tasks = []
    try:
        tracker_data = api.get_monthly_tracker_data() or {}
    except Exception:
        tracker_data = {}

# 1. Header lời chào + chuỗi điểm danh 7 ngày
render_greeting_streak_header(user if is_logged_in else None, tasks, tracker_data)

# 2. Dải thẻ điều hướng nhanh ("Hôm nay làm gì?")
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
        "tape": "#38bdf8",
        "icon": "🚀",
        "page": "pages/Dashboard.py",
        "label": "Mở nhiệm vụ",
    },
    {
        "badge": "4 CẤP ĐỘ",
        "title": "Mục tiêu",
        "desc": "Chia tầm nhìn năm thành từng bước tuần",
        "cls": "washi-purple",
        "tape": "#a78bfa",
        "icon": "🌌",
        "page": "pages/Goal_Hierarchy.py",
        "label": "Xem mục tiêu",
    },
    {
        "badge": "4 TRỤ CỘT",
        "title": "AI Chuyên gia",
        "desc": "Hỏi đáp cùng cố vấn, lập kế hoạch riêng",
        "cls": "washi-peach",
        "tape": "#fb923c",
        "icon": "🛸",
        "page": "pages/AI_Planner.py",
        "label": "Mở AI Planner",
    },
    {
        "badge": "30 NGÀY",
        "title": "Chuỗi tiến độ",
        "desc": "Quan sát nhịp độ đều đặn xuyên suốt tháng",
        "cls": "washi-pink",
        "tape": "#f472b6",
        "icon": "🌙",
        "page": "pages/Month_Tracker.py",
        "label": "Xem lịch 30 ngày",
    },
    {
        "badge": "CÂN BẰNG",
        "title": "Life Audit",
        "desc": "Chấm điểm 4 trụ cột và ưu tiên thời gian",
        "cls": "washi-cream",
        "tape": "#fbbf24",
        "icon": "🔭",
        "page": "pages/Life_Audit.py",
        "label": "Đánh giá ngay",
    },
]

card_cols = st.columns(len(FEATURE_CARDS), gap="small")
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
                    <span style="font-size:2.35rem;filter:drop-shadow(0 4px 10px rgba(56,189,248,0.35))">{card['icon']}</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.page_link(card["page"], label=card["label"], use_container_width=True)

st.markdown("<div style='height:0.85rem'></div>", unsafe_allow_html=True)

# 3. Phần giới thiệu chính trên Trang chủ
st.markdown(
    """
    <style>
    .cosmic-intro-card {
        position: relative;
        overflow: hidden;
        background: linear-gradient(135deg, rgba(16, 23, 47, 0.96) 0%, rgba(30, 22, 68, 0.94) 55%, rgba(14, 30, 58, 0.96) 100%);
        border: 1px solid rgba(167, 139, 250, 0.38);
        border-radius: 24px;
        padding: 2.1rem 2.3rem;
        box-shadow: 0 14px 36px rgba(3, 7, 24, 0.55), 0 0 28px rgba(139, 92, 246, 0.14);
        margin-bottom: 1rem;
    }
    .cosmic-intro-glow {
        position: absolute;
        top: -60px;
        right: -40px;
        width: 280px;
        height: 280px;
        border-radius: 50%;
        background: radial-gradient(circle, rgba(56, 189, 248, 0.22) 0%, rgba(139, 92, 246, 0.12) 45%, transparent 72%);
        pointer-events: none;
    }
    .cosmic-intro-headline {
        font-family: 'Plus Jakarta Sans', 'Be Vietnam Pro', sans-serif;
        font-size: clamp(1.55rem, 2.8vw, 2.25rem);
        font-weight: 800;
        letter-spacing: 0.02em;
        background: linear-gradient(90deg, #38bdf8 0%, #c4b5fd 52%, #f472b6 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0 0 0.85rem 0;
        line-height: 1.2;
    }
    .cosmic-intro-lead {
        font-size: 1.08rem;
        font-weight: 750;
        color: #f1f5ff;
        margin-bottom: 0.85rem;
    }
    .cosmic-intro-body {
        font-size: 0.96rem;
        color: #c8d2f0;
        line-height: 1.72;
        max-width: 920px;
    }
    .cosmic-intro-body p {
        margin: 0 0 0.78rem 0;
        color: #c8d2f0;
    }
    .cosmic-intro-highlight {
        display: inline-block;
        margin: 0.25rem 0 0.85rem;
        padding: 0.65rem 1.05rem;
        border-radius: 14px;
        background: rgba(139, 92, 246, 0.16);
        border-left: 3px solid #38bdf8;
        color: #f1f5ff;
        font-weight: 750;
        font-size: 0.98rem;
    }
    .cosmic-intro-closing {
        margin: 0.2rem 0 0 0 !important;
        color: #93c5fd !important;
        font-weight: 650;
    }
    </style>

    <div class="cosmic-intro-card">
        <div class="cosmic-intro-glow"></div>
        <h1 class="cosmic-intro-headline">YOUR LIFE. YOUR GOALS. YOUR GROWTH.</h1>
        <div class="cosmic-intro-lead">Mọi hành trình vĩ đại đều bắt đầu từ một mục tiêu.</div>
        <div class="cosmic-intro-body">
            <p>Bạn có những ước mơ muốn chinh phục, những mục tiêu muốn hoàn thành, nhưng đôi khi lại chưa biết bắt đầu từ đâu?</p>
            <p><strong>AI Personal OS</strong> ra đời để giúp bạn thay đổi điều đó.</p>
            <p>Không chỉ là một nền tảng quản lý công việc, AI Personal OS là hệ thống phát triển bản thân tích hợp trí tuệ nhân tạo, giúp bạn biến những mục tiêu lớn thành kế hoạch cụ thể, chia nhỏ hành trình thành từng nhiệm vụ mỗi ngày và theo dõi tiến trình phát triển của chính mình.</p>
            <p>Từ định hướng dài hạn đến những hành động nhỏ nhất hôm nay, AI sẽ đồng hành cùng bạn trong việc lập kế hoạch, quản lý thời gian, theo dõi tiến độ và đánh giá kết quả.</p>
            <div class="cosmic-intro-highlight">Bạn đặt mục tiêu. AI giúp bạn vạch lộ trình. Bạn biến nó thành hiện thực.</div>
            <p class="cosmic-intro-closing">Đừng chỉ chờ đợi một phiên bản tốt hơn của chính mình. Hãy bắt đầu xây dựng nó ngay hôm nay.</p>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# 4. Hồ sơ ưu tiên 4 trụ cột (gọn gàng trong expander)
if is_logged_in:
    st.markdown("<div style='height:0.5rem'></div>", unsafe_allow_html=True)
    with st.expander("🔭 Thông tin cá nhân & Bản đồ ưu tiên 4 trụ cột (Life Audit)", expanded=False):
        hdr_c1, hdr_c2 = st.columns([2.2, 1], vertical_alignment="center")
        with hdr_c1:
            st.caption("AI tự động phân bổ thời gian và cường độ kế hoạch dựa trên thứ tự ưu tiên Life Audit của bạn.")
        with hdr_c2:
            if st.button("🔭 Làm lại Trắc nghiệm Đầu vào", use_container_width=True):
                st.session_state.force_retake_onboarding = True
                st.session_state.onboarding_step = 0
                st.switch_page("pages/Onboarding.py")
        render_personal_summary(user)   