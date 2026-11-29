"""Shared visual system and navigation for AI Personal OS."""
from html import escape

import streamlit as st


def inject_styles() -> None:
    """Apply the shared light SaaS design system."""
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Manrope:wght@500;600;700;800&display=swap');

        :root {
            --app-bg: #f5f6fa;
            --surface: #ffffff;
            --surface-soft: #fafaff;
            --ink: #20243a;
            --muted: #7b8197;
            --line: #e9eaf2;
            --accent: #7357e8;
            --accent-dark: #5b42c8;
            --accent-soft: #f0edff;
            --navy: #171a2e;
            --navy-soft: #222640;
            --success: #16866a;
            --warning: #c58a28;
            --danger: #cc5e69;
        }

        html, body, [class*="css"] {
            font-family: 'DM Sans', sans-serif;
        }
        [data-testid="stAppViewContainer"] {
            background:
                radial-gradient(circle at 82% 0%, rgba(126, 103, 236, .07), transparent 28rem),
                var(--app-bg);
            color: var(--ink);
        }
        [data-testid="stHeader"] { background: rgba(245, 246, 250, .82); }
        [data-testid="stToolbar"] { right: 1.5rem; }
        [data-testid="stSidebar"] {
            min-width: 270px;
            max-width: 270px;
        }
        [data-testid="stSidebar"] > div:first-child {
            background: linear-gradient(178deg, #171a2e 0%, #1d2139 58%, #24213f 100%);
            border-right: 1px solid rgba(255,255,255,.06);
        }
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"],
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
        [data-testid="stSidebar"] label,
        [data-testid="stSidebar"] small { color: #d8dbeb; }
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { font-size: .88rem; }
        [data-testid="stSidebarNav"] { display: none; }
        [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] {
            border-radius: 12px;
            padding: .63rem .8rem;
            margin: .14rem 0;
            color: #d8dbeb;
            transition: background .18s ease, transform .18s ease;
        }
        [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover {
            background: rgba(255,255,255,.09);
            transform: translateX(2px);
        }
        [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] p { color: inherit !important; }
        [data-testid="stSidebar"] .stButton > button {
            background: rgba(255,255,255,.08);
            border: 1px solid rgba(255,255,255,.12);
            color: #fff;
            border-radius: 11px;
        }
        [data-testid="stSidebar"] .stButton > button:hover {
            background: rgba(255,255,255,.14);
            border-color: rgba(255,255,255,.24);
            color: #fff;
        }
        [data-testid="stSidebar"] [data-testid="stToggle"] label { color: #e6e7f0; }

        .block-container {
            max-width: 1450px;
            padding-top: 2.15rem;
            padding-bottom: 3.5rem;
            padding-left: 2.6rem;
            padding-right: 2.6rem;
        }
        h1, h2, h3, h4 {
            color: var(--ink) !important;
            font-family: 'Manrope', sans-serif !important;
            letter-spacing: -.035em;
        }
        h1 { font-size: clamp(1.8rem, 3vw, 2.5rem) !important; font-weight: 800 !important; }
        h2 { font-size: 1.45rem !important; font-weight: 750 !important; }
        h3 { font-size: 1.08rem !important; font-weight: 750 !important; }
        p, li, label { color: #4f556c; }
        [data-testid="stCaptionContainer"] p { color: var(--muted); }
        [data-testid="stMetric"] {
            background: var(--surface);
            border: 1px solid var(--line);
            padding: 1rem 1.1rem;
            border-radius: 17px;
            box-shadow: 0 5px 18px rgba(28, 30, 62, .035);
        }
        [data-testid="stMetricLabel"] p { color: var(--muted) !important; font-size: .82rem; font-weight: 600; }
        [data-testid="stMetricValue"] { color: var(--ink) !important; font-family: 'Manrope', sans-serif; font-weight: 800; }
        [data-testid="stVerticalBlockBorderWrapper"] {
            border: 1px solid var(--line) !important;
            border-radius: 18px !important;
            background: rgba(255,255,255,.94);
            box-shadow: 0 7px 24px rgba(28, 30, 62, .035);
        }
        [data-testid="stProgressBar"] > div > div > div > div {
            background: linear-gradient(90deg, #8069ed, #a18df5);
            border-radius: 999px;
        }
        [data-testid="stProgressBar"] > div { background: #eeedf5; border-radius: 999px; }
        .stButton > button, .stFormSubmitButton > button {
            border-radius: 11px;
            font-weight: 700;
            min-height: 2.65rem;
            transition: transform .15s ease, box-shadow .15s ease;
        }
        .stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"] {
            background: var(--accent);
            border: 1px solid var(--accent);
            color: white;
            box-shadow: 0 5px 13px rgba(115,87,232,.18);
        }
        .stButton > button[kind="primary"]:hover, .stFormSubmitButton > button[kind="primary"]:hover {
            background: var(--accent-dark);
            border-color: var(--accent-dark);
            transform: translateY(-1px);
            box-shadow: 0 8px 18px rgba(115,87,232,.22);
        }
        .stTextInput input, .stTextArea textarea, .stNumberInput input {
            border-radius: 11px !important;
            border-color: #e5e6ef !important;
            background: #fff !important;
        }
        .stTextInput input:focus, .stTextArea textarea:focus {
            border-color: #9c8cf0 !important;
            box-shadow: 0 0 0 2px rgba(115,87,232,.12) !important;
        }
        [data-baseweb="tab-list"] { gap: .45rem; border-bottom: 1px solid var(--line); }
        [data-baseweb="tab"] { border-radius: 10px 10px 0 0; font-weight: 700; }
        [aria-selected="true"] { color: var(--accent) !important; }
        div[data-testid="stExpander"] {
            border: 1px solid var(--line);
            border-radius: 13px;
            background: #fff;
        }
        hr { border-color: var(--line) !important; }

        .brand-lockup { display:flex; align-items:center; gap:11px; padding:.25rem .15rem 1.35rem; }
        .brand-mark {
            width:39px; height:39px; display:flex; align-items:center; justify-content:center;
            border-radius:13px; color:white; font-size:1.12rem; font-weight:800;
            background:linear-gradient(145deg,#967fff,#644bdd);
            box-shadow:0 7px 20px rgba(115,87,232,.32);
        }
        .brand-name { color:#fff; font:800 1rem 'Manrope',sans-serif; letter-spacing:-.03em; }
        .brand-sub { color:#9da2bf; font-size:.68rem; margin-top:1px; }
        .side-label { color:#8f95b2; text-transform:uppercase; letter-spacing:.12em; font-size:.66rem; font-weight:800; margin:1.15rem .2rem .5rem; }
        .side-user {
            display:flex; align-items:center; gap:10px; padding:.8rem;
            background:rgba(255,255,255,.07); border:1px solid rgba(255,255,255,.08);
            border-radius:14px; margin:.45rem 0 .75rem;
        }
        .avatar {
            width:34px; height:34px; display:flex; align-items:center; justify-content:center;
            border-radius:50%; background:#dcd5ff; color:#5843bb; font-weight:800;
        }
        .side-user-name { color:#fff; font-weight:700; font-size:.82rem; }
        .side-user-role { color:#9da2bf; font-size:.7rem; }
        .side-footnote { color:#8f95b2; font-size:.7rem; line-height:1.55; margin-top:.6rem; }

        .eyebrow { color:var(--accent); font-size:.72rem; font-weight:800; letter-spacing:.13em; text-transform:uppercase; margin-bottom:.45rem; }
        .page-description { color:var(--muted); font-size:.96rem; margin-top:-.7rem; margin-bottom:1.6rem; }
        .hero-panel {
            position:relative; overflow:hidden; padding:1.65rem 1.8rem; border-radius:22px;
            color:#fff; background:linear-gradient(112deg,#29234d 0%,#5140a1 54%,#7863d9 100%);
            box-shadow:0 15px 35px rgba(72,55,151,.16); margin:.3rem 0 1.35rem;
        }
        .hero-panel:after {
            content:''; position:absolute; width:260px; height:260px; right:-65px; top:-135px;
            border:1px solid rgba(255,255,255,.16); border-radius:50%;
            box-shadow:0 0 0 28px rgba(255,255,255,.035),0 0 0 58px rgba(255,255,255,.025);
        }
        .hero-kicker { color:#d8d0ff; text-transform:uppercase; letter-spacing:.13em; font-size:.68rem; font-weight:800; }
        .hero-title { color:#fff; font:800 clamp(1.4rem,2.5vw,2rem) 'Manrope',sans-serif; letter-spacing:-.045em; margin:.45rem 0 .3rem; }
        .hero-copy { color:#e2ddff; max-width:760px; font-size:.91rem; line-height:1.6; }
        .hero-chip { display:inline-flex; margin-top:1rem; padding:.38rem .7rem; border:1px solid rgba(255,255,255,.24); border-radius:999px; color:#fff; font-size:.73rem; font-weight:700; background:rgba(255,255,255,.1); }
        .section-heading { display:flex; align-items:center; gap:.6rem; margin:.3rem 0 .15rem; }
        .section-dot { width:8px; height:8px; border-radius:50%; background:var(--accent); box-shadow:0 0 0 5px var(--accent-soft); }
        .task-title { color:var(--ink); font-weight:750; font-size:.98rem; line-height:1.4; }
        .task-meta { color:var(--muted); font-size:.77rem; line-height:1.55; margin-top:.25rem; }
        .status-pill { display:inline-flex; align-items:center; gap:6px; border-radius:999px; padding:.35rem .62rem; font-size:.71rem; font-weight:800; white-space:nowrap; }
        .status-done { color:#14795f; background:#e8f7f1; }
        .status-active { color:#8a641c; background:#fff5df; }
        .status-pending { color:#687087; background:#f0f1f6; }
        .info-banner { padding:.85rem 1rem; border:1px solid #e7e2ff; border-radius:13px; background:#f7f5ff; color:#6555a8; font-size:.84rem; line-height:1.55; }
        .feature-card { padding:1.1rem; height:100%; border-radius:17px; background:#fff; border:1px solid var(--line); box-shadow:0 6px 18px rgba(28,30,62,.035); }
        .feature-icon { width:38px; height:38px; display:flex; align-items:center; justify-content:center; border-radius:12px; background:var(--accent-soft); font-size:1.1rem; margin-bottom:.75rem; }
        .feature-title { color:var(--ink); font-weight:800; font-size:.95rem; margin-bottom:.35rem; }
        .feature-copy { color:var(--muted); font-size:.8rem; line-height:1.55; }
        .goal-level { padding:.95rem; border-radius:14px; border:1px solid var(--line); background:#fff; }
        .goal-level-kicker { color:var(--muted); font-size:.68rem; text-transform:uppercase; letter-spacing:.1em; font-weight:800; }
        .goal-level-value { color:var(--ink); font:800 1.55rem 'Manrope',sans-serif; margin:.25rem 0; }
        .calendar-day { min-height:88px; padding:.65rem .5rem; border-radius:13px; text-align:center; border:1px solid rgba(31,36,61,.05); margin-bottom:.55rem; }
        .calendar-day-number { font-size:.72rem; opacity:.78; font-weight:700; }
        .calendar-day-rate { font:800 1.12rem 'Manrope',sans-serif; margin-top:.25rem; }
        .legend-item { display:flex; align-items:center; gap:7px; color:var(--muted); font-size:.76rem; }
        .legend-swatch { width:10px; height:10px; border-radius:3px; }
        .auth-panel { padding:1rem 0 .2rem; }
        .muted-small { color:var(--muted); font-size:.77rem; }
        .profile-grid { display:grid; grid-template-columns:1fr 1fr; gap:.8rem; margin-top:.4rem; }
        .profile-item { padding:.9rem 1rem; border-radius:14px; border:1px solid var(--line); background:var(--surface-soft); }
        .profile-wide { grid-column: span 2; }
        .profile-label { color:var(--muted); font-size:.68rem; text-transform:uppercase; letter-spacing:.1em; font-weight:800; }
        .profile-value { color:var(--ink); font-weight:650; font-size:.93rem; line-height:1.5; margin-top:.3rem; }
        .interest-row { display:flex; flex-wrap:wrap; gap:.45rem; margin-top:.4rem; }
        .interest-chip { padding:.3rem .65rem; border-radius:999px; background:var(--accent-soft); color:#5b42c8; font-size:.76rem; font-weight:700; }
        .survey-step { color:var(--accent); font-size:.72rem; font-weight:800; letter-spacing:.12em; text-transform:uppercase; }

        /* --- AI Expert & NotebookLM Components --- */
        .expert-banner {
            display:flex; align-items:flex-start; justify-content:space-between; gap:1.1rem;
            padding:1.2rem 1.4rem; border-radius:18px; background:linear-gradient(135deg,#ffffff 0%,#f7f5ff 100%);
            border:1px solid #e3dcff; box-shadow:0 8px 24px rgba(115,87,232,.06); margin:.45rem 0 1.15rem;
        }
        .expert-avatar {
            width:52px; height:52px; flex-shrink:0; display:flex; align-items:center; justify-content:center;
            border-radius:16px; font-size:1.65rem; background:var(--accent-soft); border:1px solid #dfd7ff;
        }
        .expert-badge {
            display:inline-block; padding:.22rem .6rem; border-radius:999px; font-size:.69rem;
            font-weight:800; letter-spacing:.05em; text-transform:uppercase; background:#ede8ff; color:#5b42c8;
            margin-bottom:.28rem;
        }
        .expert-title { color:var(--ink); font:800 1.12rem 'Manrope',sans-serif; margin:0; }
        .expert-tagline { color:var(--muted); font-size:.85rem; line-height:1.5; margin-top:.22rem; }
        .ctx-chip-row { display:flex; flex-wrap:wrap; gap:.42rem; margin-top:.65rem; }
        .ctx-chip {
            display:inline-flex; align-items:center; gap:5px; padding:.26rem .62rem; border-radius:999px;
            background:#fff; border:1px solid var(--line); color:#4a5068; font-size:.74rem; font-weight:650;
        }
        .source-card {
            padding:.75rem .9rem; border-radius:13px; border:1px solid var(--line); background:var(--surface-soft);
            margin-bottom:.45rem;
        }
        .source-type-pill {
            display:inline-block; padding:.14rem .48rem; border-radius:6px; font-size:.65rem; font-weight:800;
            text-transform:uppercase; letter-spacing:.05em; background:#ece8ff; color:#5b42c8; margin-right:.4rem;
        }
        .citation-box {
            margin-top:.55rem; padding:.55rem .78rem; border-radius:11px; background:#f6f4ff;
            border-left:3px solid var(--accent); font-size:.78rem; color:#4b5068; line-height:1.45;
        }
        .fact-item {
            padding:.48rem .7rem; border-radius:10px; background:var(--surface-soft);
            border:1px solid var(--line); margin-bottom:.38rem; font-size:.8rem;
        }
        .fact-key { color:var(--muted); font-size:.68rem; font-weight:800; text-transform:uppercase; letter-spacing:.06em; }
        .fact-val { color:var(--ink); font-weight:650; margin-top:.12rem; }
        @media (max-width: 700px) {
            .profile-grid { grid-template-columns:1fr; }
            .profile-wide { grid-column: auto; }
        }
        @media (max-width: 900px) {
            .block-container { padding-left:1.2rem; padding-right:1.2rem; }
            [data-testid="stSidebar"] { min-width:245px; max-width:245px; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def init_app_state() -> None:
    """Initialize shared session state once per browser session."""
    from api_client import APIClient

    if "api_client" not in st.session_state:
        st.session_state.api_client = APIClient(use_mock=False)
    if "logged_in" not in st.session_state:
        st.session_state.logged_in = False
    if "user" not in st.session_state:
        st.session_state.user = None
    if "mock_mode" not in st.session_state:
        st.session_state.mock_mode = bool(st.session_state.api_client.use_mock)
    _consume_google_token()

# ➕ MỚI: nhận JWT mà backend trả về sau khi đăng nhập Google
def _consume_google_token() -> None:
    """Nếu backend vừa redirect về kèm ?google_token=..., gắn token và đăng nhập người dùng."""
    token = st.query_params.get("google_token")
    if not token:
        return
    api = st.session_state.api_client
    api.use_mock = False  # token này là thật, nên phải gọi REST API thật
    api.set_token(token)
    try:
        profile = api.get_profile()  # GET /auth/me
        st.session_state.logged_in = True
        st.session_state.user = {
            **profile,
            "username": profile.get("full_name") or profile.get("email") or "User",
        }
    except Exception:
        # Token không dùng được: xoá token và coi như chưa đăng nhập
        api.set_token(None)
        st.session_state.logged_in = False
        st.session_state.user = None
    finally:
        # Xoá token khỏi URL để không lộ trên thanh địa chỉ
        st.query_params.clear()
def render_sidebar() -> None:
    """Render branded navigation and account controls."""
    init_app_state()
    api = st.session_state.api_client

    with st.sidebar:
        st.markdown(
            """
            <div class="brand-lockup">
                <div class="brand-mark">✦</div>
                <div><div class="brand-name">Personal OS</div><div class="brand-sub">AI · PLAN · GROW</div></div>
            </div>
            <div class="side-label">Workspace</div>
            """,
            unsafe_allow_html=True,
        )
        st.page_link("streamlit_app.py", label="Tổng quan", icon="🏠")
        st.page_link("pages/Dashboard.py", label="Dashboard", icon="📊")
        st.page_link("pages/Goal_Hierarchy.py", label="Mục tiêu 4 cấp", icon="🎯")
        st.page_link("pages/Month_Tracker.py", label="Theo dõi 30 ngày", icon="📊")
        st.page_link("pages/AI_Planner.py", label="AI Chuyên gia & Planner", icon="🧠")
        st.page_link("pages/Evidence.py", label="Gửi minh chứng", icon="📎")
        st.page_link("pages/Life_Audit.py", label="Life Audit", icon="🧭")
        st.page_link("pages/Weekly_Review.py", label="Weekly Review", icon="📈")
        st.page_link("pages/Profile.py", label="Hồ sơ & Telegram", icon="👤")

        st.markdown('<div class="side-label">Tài khoản</div>', unsafe_allow_html=True)
        if st.session_state.logged_in and st.session_state.user:
            username = escape(str(st.session_state.user.get("username", "User")))
            initial = escape(username[:1].upper())
            st.markdown(
                f'<div class="side-user"><div class="avatar">{initial}</div>'
                f'<div><div class="side-user-name">{username}</div>'
                '<div class="side-user-role">Personal workspace</div></div></div>',
                unsafe_allow_html=True,
            )
            if st.button("Đăng xuất", use_container_width=True, key="sidebar_logout"):
                st.session_state.logged_in = False
                st.session_state.user = None
                api.set_token(None)
                st.rerun()
        else:
            st.markdown('<div class="side-footnote">Bạn chưa đăng nhập. Đăng nhập để truy cập không gian cá nhân.</div>', unsafe_allow_html=True)
            st.page_link("pages/Auth.py", label="Đăng nhập / Đăng ký", icon="🔑")

        st.markdown('<div class="side-label">Kết nối dữ liệu</div>', unsafe_allow_html=True)
        new_mode = st.toggle(
            "Chế độ dữ liệu mẫu",
            value=bool(api.use_mock),
            key="mock_mode_toggle",
            help="Bật để sử dụng dữ liệu minh họa; tắt để gọi REST API thật.",
        )
        if new_mode != api.use_mock:
            api.use_mock = new_mode
            st.session_state.mock_mode = new_mode
            st.rerun()
        if api.use_mock:
            st.markdown('<div class="side-footnote">● Đang dùng Mock API<br/>Dữ liệu minh họa, không ghi vào máy chủ.</div>', unsafe_allow_html=True)
        else:
            st.markdown('<div class="side-footnote">● Đang kết nối REST API<br/>FastAPI · localhost:8000</div>', unsafe_allow_html=True)
        st.markdown('<div class="side-footnote" style="margin-top:1.6rem">AI Personal OS · Phiên bản 2.0</div>', unsafe_allow_html=True)


ONBOARDING_PAGE = "pages/Onboarding.py"


def needs_onboarding() -> bool:
    """Tài khoản mới (onboarding_completed == False) cần làm khảo sát trước khi dùng app.
    Tài khoản cũ có giá trị None nên không bị chặn."""
    user = st.session_state.get("user") or {}
    return bool(st.session_state.get("logged_in", False)) and user.get("onboarding_completed") is False


def setup_page(enforce_onboarding: bool = True) -> None:
    """Shared setup called at the top of every page.

    enforce_onboarding=False chỉ dùng cho trang khảo sát chính nó, tránh vòng lặp chuyển trang.
    """
    init_app_state()
    if enforce_onboarding and needs_onboarding():
        st.switch_page(ONBOARDING_PAGE)
    inject_styles()
    render_sidebar()


# --- Dữ liệu khảo sát dùng chung giữa trang khảo sát và Tổng quan ---
INTEREST_OPTIONS = [
    "Đọc sách", "Thể thao / Chạy bộ", "Âm nhạc", "Nấu ăn", "Du lịch",
    "Công nghệ", "Nghệ thuật / Thiết kế", "Viết lách", "Thiền / Yoga", "Chơi game",
]

HEALTH_OPTIONS = {
    "healthy": "Khỏe mạnh, không có vấn đề đáng lo",
    "low_activity": "Ít vận động, thường xuyên mệt mỏi",
    "chronic": "Có bệnh mạn tính đang theo dõi",
    "recovering": "Đang hồi phục sau bệnh hoặc chấn thương",
    "prefer_not_say": "Tôi không muốn chia sẻ",
}

OCCUPATION_CHOICES = [
    "🎓 Sinh viên đại học / Cao đẳng",
    "💻 Kỹ sư / Nhân viên văn phòng",
    "🚀 Freelancer / Tự kinh doanh",
    "📚 Học sinh / Đang ôn thi",
    "🎨 Thiết kế / Sáng tạo nội dung",
    "✍️ Khác (tự nhập bên dưới)",
]

FREE_HOURS_CHOICES = {
    1.5: "1.5 giờ/ngày · Lịch bận rộn, ưu tiên chia việc ngắn gọn",
    2.5: "2.5 giờ/ngày · Cân bằng tốt giữa học tập/làm việc và bản thân",
    3.5: "3.5 giờ/ngày · Dư dả năng lượng để bứt phá mục tiêu lớn",
    5.0: "5.0 giờ/ngày · Giai đoạn nước rút hoặc kỳ nghỉ nhiều thời gian",
}

PRIORITY_GROUP_LABELS = {
    "focus": "🔥 Trọng tâm ưu tiên #1",
    "develop": "🌱 Phát triển đều đặn",
    "maintain": "🛡️ Duy trì nhẹ nhàng",
}

PILLAR_QUIZ_BANK = {
    "finance": {
        "icon": "💼",
        "states": [
            ("Đang đi học / tích lũy nền tảng, chưa có nguồn thu nhập ổn định", 5),
            ("Đã có công việc / thu nhập cơ bản nhưng chưa rõ lộ trình thăng tiến", 6),
            ("Chi tiêu chưa kỷ luật, cần quản lý tài chính & tiết kiệm tốt hơn", 4),
            ("Công việc và quản lý tài chính đang ổn định, đi đúng hướng", 8),
        ],
        "gaps": [
            "Hoàn thiện dự án thực tế & nâng cấp CV để xin thực tập / việc làm tốt",
            "Xây dựng thói quen tiết kiệm hàng tháng & lập quỹ dự phòng",
            "Tăng thu nhập chính hoặc phát triển thêm kỹ năng kiếm tiền phụ",
            "Giữ nhịp công việc hiện tại ổn định để ưu tiên trụ cột khác",
        ],
    },
    "intellect": {
        "icon": "📚",
        "states": [
            ("Đang bị ngợp kiến thức trên trường/chỗ làm, học trước quên sau", 4),
            ("Vẫn học đều nhưng dễ mất tập trung, muốn bứt phá GPA / Học bổng", 6),
            ("Có nền tảng ổn, muốn chinh phục ngoại ngữ hoặc kỹ năng chuyên sâu mới", 7),
            ("Duy trì kỷ luật tự học sâu và đọc sách rất tốt mỗi ngày", 9),
        ],
        "gaps": [
            "Đạt Học bổng KKHT / nâng cao điểm GPA trong học kỳ tới",
            "Chinh phục chứng chỉ ngoại ngữ (IELTS / TOEIC / Giao tiếp tự tin)",
            "Làm chủ mảng kiến thức chuyên ngành / công nghệ mới có chiều sâu",
            "Duy trì thói quen đọc sách 20-30 phút mỗi ngày",
        ],
    },
    "health": {
        "icon": "🏋️",
        "states": [
            ("Ít vận động, ngồi máy tính nhiều, hay thức khuya và mệt mỏi", 4),
            ("Sức khỏe bình thường nhưng tập luyện ngắt quãng, chưa thành thói quen", 6),
            ("Đang vận động cơ bản, muốn cải thiện hình thể (giảm mỡ / săn chắc cơ)", 7),
            ("Đang duy trì lịch tập luyện, ăn uống và giấc ngủ khá kỷ luật", 9),
        ],
        "gaps": [
            "Giảm mỡ, tăng cơ săn chắc & cải thiện vóc dáng rõ rệt",
            "Ngủ sớm đúng giờ, khắc phục đau mỏi lưng/vai gáy và tăng năng lượng",
            "Rèn sức bền tim mạch (chạy bộ, bơi lội hoặc thể thao hàng tuần)",
            "Duy trì vận động nhẹ nhàng 15-20 phút mỗi ngày",
        ],
    },
    "family": {
        "icon": "🤝",
        "states": [
            ("Lịch bận chạy deadline nên ít trò chuyện sâu cùng gia đình/người thân", 4),
            ("Vẫn giữ liên lạc cơ bản nhưng muốn có thêm thời gian chất lượng thực sự", 6),
            ("Gia đình êm ấm, muốn mở rộng thêm bạn bè tốt và mối quan hệ tích cực", 7),
            ("Các mối quan hệ gia đình và bạn bè đều gắn kết, ấm áp", 9),
        ],
        "gaps": [
            "Dành thời gian chất lượng không điện thoại bên gia đình mỗi tuần",
            "Duy trì thói quen gọi điện hỏi thăm bố mẹ / người thân đều đặn",
            "Rèn kỹ năng giao tiếp tinh tế, lắng nghe sâu & kết nối bạn đồng hành",
            "Giữ cân bằng cảm xúc, không mang áp lực công việc về nhà",
        ],
    },
    "default": {
        "icon": "✨",
        "states": [
            ("Mới bắt đầu quan tâm, chưa có thói quen hay kế hoạch rõ ràng", 4),
            ("Đang thực hiện ở mức cơ bản nhưng chưa đều đặn hàng tuần", 6),
            ("Đang tiến bộ khá tốt, muốn nâng cao chất lượng đầu ra", 8),
        ],
        "gaps": [
            "Xây dựng lộ trình bài bản từ cơ bản đến nâng cao",
            "Duy trì thói quen kỷ luật đều đặn mỗi tuần",
            "Giữ mức duy trì nhẹ nhàng, vừa sức",
        ],
    },
}


def resolve_quiz_key(pillar: dict) -> str:
    code = str(pillar.get("code") or "").lower()
    name = str(pillar.get("name") or "").lower()
    if code in PILLAR_QUIZ_BANK:
        return code
    if any(k in name for k in ["sức khỏe", "thể chất", "health"]):
        return "health"
    if any(k in name for k in ["tài chính", "sự nghiệp", "finance"]):
        return "finance"
    if any(k in name for k in ["gia đình", "quan hệ", "family"]):
        return "family"
    if any(k in name for k in ["trí tuệ", "tri thức", "phát triển", "học"]):
        return "intellect"
    return "default"


def first_name(user: dict) -> str:
    """Lấy tên gọi (từ cuối của họ và tên, theo cách xưng hô tiếng Việt)."""
    full = str((user or {}).get("full_name") or "").strip()
    if full:
        return full.split()[-1]
    return str((user or {}).get("username") or "bạn")


def render_personal_summary(user: dict) -> None:
    """Thẻ thông tin cá nhân & thứ tự ưu tiên 4 trụ cột lấy từ khảo sát."""
    occupation = escape(str(user.get("occupation") or "Chưa cập nhật"))
    main_goal = escape(str(user.get("main_goal") or "Chưa cập nhật"))
    health_label = HEALTH_OPTIONS.get(user.get("health_status") or "", "Chưa cập nhật")
    health_note = (user.get("health_note") or "").strip()
    interests = user.get("interests") or []
    chips = "".join(f'<span class="interest-chip">{escape(str(i))}</span>' for i in interests) or \
        '<span class="muted-small">Chưa chọn sở thích</span>'
    health_html = escape(health_label) + (f'<div class="muted-small">{escape(health_note)}</div>' if health_note else "")

    priorities = user.get("pillar_priorities") or []
    prio_html = ""
    if priorities:
        badge_map = {"focus": ("🔥 Trọng tâm", "#fff1eb", "#c04b1d"), "develop": ("🌱 Phát triển", "#eefaf5", "#14795f"), "maintain": ("🛡️ Duy trì", "#f2f3f8", "#5b627a")}
        p_badges = []
        for p in priorities:
            lbl, bg, fg = badge_map.get(p.get("priority_group", "develop"), ("🌱 Phát triển", "#eefaf5", "#14795f"))
            p_badges.append(
                f'<span style="display:inline-flex;align-items:center;gap:5px;padding:.3rem .68rem;'
                f'border-radius:999px;background:{bg};color:{fg};font-size:.76rem;font-weight:750">'
                f'{escape(str(p.get("pillar_name", "")))}: {lbl} ({p.get("score", 6)}/10)</span>'
            )
        prio_html = (
            f'<div class="profile-item profile-wide"><div class="profile-label">Thứ tự ưu tiên 4 trụ cột (Life Audit)</div>'
            f'<div class="interest-row">{"".join(p_badges)}</div></div>'
        )

    st.markdown(
        f'<div class="profile-grid">'
        f'<div class="profile-item"><div class="profile-label">Nghề nghiệp & Quỹ giờ rảnh</div>'
        f'<div class="profile-value">{occupation} · {user.get("free_hours_per_day", 3.0)}h/ngày</div></div>'
        f'<div class="profile-item"><div class="profile-label">Sức khỏe</div><div class="profile-value">{health_html}</div></div>'
        f'{prio_html}'
        f'<div class="profile-item profile-wide"><div class="profile-label">Định hướng trọng tâm</div><div class="profile-value">{main_goal}</div></div>'
        f'<div class="profile-item profile-wide"><div class="profile-label">Sở thích</div><div class="interest-row">{chips}</div></div>'
        f'</div>',
        unsafe_allow_html=True,
    )

def flatten_goal_tree(nodes, depth: int = 0):
    """Duỗi cây mục tiêu thành danh sách (độ sâu, nút) theo thứ tự hiển thị."""
    rows = []
    for node in nodes or []:
        rows.append((depth, node))
        rows.extend(flatten_goal_tree(node.get("children", []), depth + 1))
    return rows

def page_heading(eyebrow: str, title: str, description: str) -> None:
    st.markdown(
        f'<div class="eyebrow">{escape(eyebrow)}</div>'
        f'<h1 style="margin:0 0 .8rem">{escape(title)}</h1>'
        f'<div class="page-description">{escape(description)}</div>',
        unsafe_allow_html=True,
    )


def status_pill(status: str) -> str:
    labels = {
        "completed": ("Hoàn thành", "status-done", "✓"),
        "in_progress": ("Đang thực hiện", "status-active", "◷"),
    }
    label, css_class, icon = labels.get(status, ("Chưa bắt đầu", "status-pending", "○"))
    return f'<span class="status-pill {css_class}">{icon} {label}</span>'


def require_login() -> bool:
    if not st.session_state.get("logged_in", False):
        st.markdown(
            '<div class="info-banner">🔐 Khu vực này cần đăng nhập. Hãy đăng nhập để mở không gian làm việc cá nhân.</div>',
            unsafe_allow_html=True,
        )
        st.page_link("pages/Auth.py", label="Đi đến đăng nhập", icon="🔑")
        return False
    return True
