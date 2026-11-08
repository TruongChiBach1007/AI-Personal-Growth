import streamlit as st

st.set_page_config(
    page_title="Đăng nhập · AI Personal OS",
    page_icon="🔑",
    layout="wide",
    initial_sidebar_state="expanded",
)

from ui import setup_page

setup_page()

st.markdown('<div class="eyebrow">YOUR PERSONAL WORKSPACE</div>', unsafe_allow_html=True)
st.title("Chào mừng bạn quay trở lại")
st.markdown('<div class="page-description">Đăng nhập để tiếp tục hành trình phát triển cá nhân, hoặc tạo tài khoản mới trong vài bước.</div>', unsafe_allow_html=True)

_, center, _ = st.columns([0.65, 1.7, 0.65])
with center:
    with st.container(border=True):
        st.markdown('<div class="auth-panel">', unsafe_allow_html=True)
        if st.session_state.get("logged_in", False) and st.session_state.get("user"):
            st.success(f"Bạn đang đăng nhập với tài khoản {st.session_state.user.get('username', 'User')}.")
            st.page_link("pages/Dashboard.py", label="Đi đến Dashboard", icon="➡️")
        else:
            tab_login, tab_register = st.tabs(["Đăng nhập", "Tạo tài khoản"])

            with tab_login:
                st.markdown("### Tiếp tục hành trình của bạn")
                st.caption("Sử dụng thông tin tài khoản đã đăng ký.")
                with st.form("login_form", clear_on_submit=False):
                    username = st.text_input("Tên đăng nhập", placeholder="Nhập tên đăng nhập", key="login_user")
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
                            st.switch_page("pages/Dashboard.py")
                        except Exception as exc:
                            st.error(f"Không thể đăng nhập: {exc}")

            with tab_register:
                st.markdown("### Tạo không gian cá nhân")
                st.caption("Điền thông tin bên dưới để đăng ký tài khoản.")
                with st.form("register_form", clear_on_submit=False):
                    reg_user = st.text_input("Tên đăng nhập", placeholder="Ví dụ: minhnguyen", key="reg_user")
                    reg_email = st.text_input("Email", placeholder="name@example.com", key="reg_email")
                    reg_pass = st.text_input("Mật khẩu", type="password", placeholder="Tạo mật khẩu", key="reg_pass")
                    reg_submit = st.form_submit_button("Tạo tài khoản", type="primary", use_container_width=True)
                if reg_submit:
                    if not reg_user.strip() or not reg_email.strip() or not reg_pass:
                        st.warning("Vui lòng điền đầy đủ tên đăng nhập, email và mật khẩu.")
                    else:
                        try:
                            st.session_state.api_client.register({
                                "username": reg_user.strip(),
                                "email": reg_email.strip(),
                                "password": reg_pass,
                            })
                            st.success("Tạo tài khoản thành công. Chuyển sang tab Đăng nhập để tiếp tục.")
                        except Exception as exc:
                            st.error(f"Không thể tạo tài khoản: {exc}")
        st.markdown('</div>', unsafe_allow_html=True)

if st.session_state.api_client.use_mock:
    st.caption("Đang ở chế độ dữ liệu mẫu: hệ thống mô phỏng đăng nhập và chấp nhận thông tin không để trống.")
