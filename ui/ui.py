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
        st.page_link("pages/AI_Planner.py", label="AI Planner", icon="🧠")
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


def first_name(user: dict) -> str:
    """Lấy tên gọi (từ cuối của họ và tên, theo cách xưng hô tiếng Việt)."""
    full = str((user or {}).get("full_name") or "").strip()
    if full:
        return full.split()[-1]
    return str((user or {}).get("username") or "bạn")


def render_personal_summary(user: dict) -> None:
    """Thẻ thông tin cá nhân lấy từ khảo sát."""
    occupation = escape(str(user.get("occupation") or "Chưa cập nhật"))
    main_goal = escape(str(user.get("main_goal") or "Chưa cập nhật"))
    health_label = HEALTH_OPTIONS.get(user.get("health_status") or "", "Chưa cập nhật")
    health_note = (user.get("health_note") or "").strip()
    interests = user.get("interests") or []
    chips = "".join(f'<span class="interest-chip">{escape(str(i))}</span>' for i in interests) or \
        '<span class="muted-small">Chưa chọn sở thích</span>'
    health_html = escape(health_label) + (f'<div class="muted-small">{escape(health_note)}</div>' if health_note else "")
    st.markdown(
        f'<div class="profile-grid">'
        f'<div class="profile-item"><div class="profile-label">Nghề nghiệp</div><div class="profile-value">{occupation}</div></div>'
        f'<div class="profile-item"><div class="profile-label">Sức khỏe</div><div class="profile-value">{health_html}</div></div>'
        f'<div class="profile-item profile-wide"><div class="profile-label">Mục tiêu lớn nhất</div><div class="profile-value">{main_goal}</div></div>'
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
