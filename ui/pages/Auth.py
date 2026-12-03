import streamlit as st

st.set_page_config(
    page_title="Đăng nhập · AI Personal OS",
    page_icon="🛰️",
    layout="wide",
    initial_sidebar_state="expanded",
)

from ui import setup_page, needs_onboarding

setup_page()

# Đăng nhập Google qua token (thường đã được xử lý trong init_app_state, đây là dự phòng)
google_token = st.query_params.get("google_token")
if google_token:
    try:
        user = st.session_state.api_client.login_with_token(google_token)
        st.session_state.logged_in = True
        st.session_state.user = user
        st.query_params.clear()
        # Tài khoản mới phải làm khảo sát cá nhân hóa trước khi vào Dashboard.
        st.switch_page("pages/Onboarding.py" if needs_onboarding() else "pages/Dashboard.py")
    except Exception as exc:
        st.query_params.clear()
        st.error(f"Đăng nhập Google thất bại: {exc}")

st.markdown('<div class="eyebrow">YOUR PERSONAL WORKSPACE</div>', unsafe_allow_html=True)
st.title("Chào mừng bạn quay trở lại")
st.markdown('<div class="page-description">Đăng nhập để tiếp tục hành trình phát triển cá nhân, hoặc tạo tài khoản mới trong vài bước.</div>', unsafe_allow_html=True)
st.divider()
_, center, _ = st.columns([0.65, 1.7, 0.65])

# ➕ MỚI: thông báo lỗi trả về từ luồng Google
GOOGLE_ERRORS = {
    "invalid_state": "Phiên đăng nhập Google đã hết hạn. Vui lòng thử lại.",
    "email_not_verified": "Tài khoản Google chưa xác minh email nên không thể đăng nhập.",
    "exchange_failed": "Không thể xác thực với Google. Vui lòng thử lại sau.",
    "missing_code": "Bạn đã huỷ đăng nhập Google.",
    "access_denied": "Bạn đã huỷ đăng nhập Google.",
}

_google_error = st.query_params.get("google_error")
if _google_error:
    st.error(GOOGLE_ERRORS.get(_google_error, f"Đăng nhập Google thất bại ({_google_error})."))
    st.query_params.clear()

# ➕ MỚI: CSS cho nút Google và đường kẻ "hoặc"
_GOOGLE_BUTTON_CSS = """
<style>
.google-login-btn {
    display: flex; align-items: center; justify-content: center; gap: .6rem;
    width: 100%; box-sizing: border-box; padding: .62rem 1rem;
    background: #151e3d; color: #f1f5ff !important; text-decoration: none !important;
    border: 1px solid rgba(167, 139, 250, 0.42); border-radius: 11px; font-weight: 600; font-size: .95rem;
    box-shadow: 0 4px 12px rgba(3, 7, 24, 0.35); transition: background .15s ease, box-shadow .15s ease, border-color .15s ease;
}
.google-login-btn:hover { background: #1e2952; border-color: #38bdf8; box-shadow: 0 0 14px rgba(56, 189, 248, 0.25); }
.google-login-btn svg { width: 18px; height: 18px; flex-shrink: 0; }
.auth-or { display: flex; align-items: center; gap: .75rem; margin: 1rem 0 .4rem;
    color: #8d9bc2; font-size: .8rem; font-weight: 600; }
.auth-or::before, .auth-or::after { content: ""; flex: 1; height: 1px; background: rgba(148, 163, 224, 0.22); }
</style>
"""

# ➕ MỚI: logo G nhiều màu của Google (SVG)
_GOOGLE_ICON = (
    '<svg viewBox="0 0 48 48"><path fill="#EA4335" d="M24 9.5c3.5 0 6.6 1.2 9.1 3.2l6.8-6.8C35.9 2.4 30.4 0 24 0 14.6 0 6.5 5.4 2.6 13.2l7.9 6.1C12.4 13.4 17.7 9.5 24 9.5z"/><path fill="#4285F4" d="M46.5 24.5c0-1.6-.1-3.1-.4-4.5H24v9h12.7c-.6 3-2.3 5.5-4.7 7.2l7.5 5.8c4.4-4 7-10 7-17.5z"/><path fill="#FBBC05" d="M10.5 28.7c-.5-1.4-.8-2.9-.8-4.7s.3-3.3.8-4.7l-7.9-6.1C.9 16.5 0 20.1 0 24s.9 7.5 2.6 10.8l7.9-6.1z"/><path fill="#34A853" d="M24 48c6.5 0 11.9-2.1 15.9-5.8l-7.5-5.8c-2.1 1.4-4.8 2.3-8.4 2.3-6.3 0-11.6-4.2-13.5-9.9l-7.9 6.1C6.5 42.6 14.6 48 24 48z"/></svg>'
)

# ➕ MỚI: nạp CSS trước khi vẽ giao diện
st.markdown(_GOOGLE_BUTTON_CSS, unsafe_allow_html=True)
with center:
    with st.container(border=True):
        st.markdown('<div class="auth-panel">', unsafe_allow_html=True)
        if st.session_state.get("logged_in", False) and st.session_state.get("user"):
            st.success(f"Bạn đang đăng nhập với tài khoản {st.session_state.user.get('username', 'User')}.")
            st.page_link("pages/Dashboard.py", label="Đi đến Dashboard", icon="🚀")
        else:
            tab_login, tab_register = st.tabs(["Đăng nhập", "Tạo tài khoản"])

            with tab_login:
                st.markdown("### Tiếp tục hành trình của bạn")
                st.caption("Sử dụng thông tin tài khoản đã đăng ký.")
                # ➕ MỚI: nút đăng nhập Google.
                # target="_self" để mở trong cùng tab, giữ nguyên session Streamlit.
                st.markdown(
                    f'<a class="google-login-btn" href="{st.session_state.api_client.google_login_url()}" target="_self">'
                    f'{_GOOGLE_ICON}<span>Đăng nhập bằng Google</span></a>'
                    '<div class="auth-or">hoặc</div>',
                    unsafe_allow_html=True,
                )
                with st.form("login_form", clear_on_submit=False):
                    username = st.text_input("Email", placeholder="name@example.com", key="login_user")
                    password = st.text_input("Mật khẩu", type="password", placeholder="Nhập mật khẩu", key="login_pass")
                    submitted = st.form_submit_button("Đăng nhập", type="primary", use_container_width=True)
                if submitted:
                    if not username.strip() or not password:
                        st.warning("Vui lòng nhập đầy đủ tên đăng nhập và mật khẩu.")
                    else:
                        try:
                            response = st.session_state.api_client.login(username.strip(), password)
                            st.session_state.logged_in = True
                            st.session_state.user = response.get("user", {"username": username.strip()})
                            st.success("Đăng nhập thành công. Đang mở không gian cá nhân...")
                            # Tài khoản mới phải làm khảo sát cá nhân hóa trước khi vào Dashboard.
                            st.switch_page("pages/Onboarding.py" if needs_onboarding() else "pages/Dashboard.py")
                        except Exception as exc:
                            st.error(f"Không thể đăng nhập: {exc}")

            with tab_register:
                st.markdown("### Tạo không gian cá nhân")
                st.caption("Điền thông tin bên dưới để đăng ký tài khoản.")
                with st.form("register_form", clear_on_submit=False):
                    reg_user = st.text_input("Họ và tên", placeholder="Ví dụ: Nguyễn Văn Minh", key="reg_user")
                    reg_email = st.text_input("Email", placeholder="name@example.com", key="reg_email")
                    reg_pass = st.text_input("Mật khẩu", type="password", placeholder="Tạo mật khẩu", key="reg_pass")
                    reg_submit = st.form_submit_button("Tạo tài khoản", type="primary", use_container_width=True)
                if reg_submit:
                    if not reg_user.strip() or not reg_email.strip() or not reg_pass:
                        st.warning("Vui lòng điền đầy đủ họ tên, email và mật khẩu.")
                    else:
                        try:
                            st.session_state.api_client.register({
                                "full_name": reg_user.strip(),
                                "email": reg_email.strip(),
                                "password": reg_pass,
                            })
                            st.success("Tạo tài khoản thành công. Đăng nhập để bắt đầu khảo sát cá nhân hóa.")
                        except Exception as exc:
                            st.error(f"Không thể tạo tài khoản: {exc}")
        st.markdown('</div>', unsafe_allow_html=True)

if st.session_state.api_client.use_mock:
    st.caption("Đang ở chế độ dữ liệu mẫu: hệ thống mô phỏng đăng nhập và chấp nhận thông tin không để trống.")