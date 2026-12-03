import streamlit as st
from ui import page_heading, require_login, setup_page

st.set_page_config(page_title="Hồ sơ · AI Personal OS", page_icon="👨‍🚀", layout="wide")
setup_page()
page_heading(
    "HỒ SƠ",
    "Hồ sơ & thông báo",
    "Múi giờ, giờ rảnh và ngày nghỉ dùng để lập kế hoạch và gửi nhắc việc.",
)

if not require_login():
    st.stop()

api = st.session_state.api_client
TIMEZONES = ["Asia/Ho_Chi_Minh", "Asia/Bangkok", "Asia/Tokyo", "Europe/London", "America/New_York", "UTC"]
WEEKDAYS = {0: "Thứ 2", 1: "Thứ 3", 2: "Thứ 4", 3: "Thứ 5", 4: "Thứ 6", 5: "Thứ 7", 6: "Chủ nhật"}

try:
    profile = api.get_profile()
except Exception as exc:
    st.error(f"Không tải được hồ sơ: {exc}")
    st.stop()

with st.form("profile_form"):
    full_name = st.text_input("Họ và tên", value=profile.get("full_name", ""))
    tz_value = profile.get("timezone", "Asia/Ho_Chi_Minh")
    timezone = st.selectbox(
        "Múi giờ", TIMEZONES,
        index=TIMEZONES.index(tz_value) if tz_value in TIMEZONES else 0,
    )
    free_hours = st.slider(
        "Giờ rảnh mỗi ngày", 0.5, 16.0,
        float(profile.get("free_hours_per_day", 3.0)), 0.5,
    )
    rest_days = st.multiselect(
        "Ngày nghỉ", list(WEEKDAYS),
        default=profile.get("rest_days", [6]), format_func=WEEKDAYS.get,
    )
    save = st.form_submit_button("Lưu hồ sơ", type="primary")

if save:
    try:
        api.update_profile({
            "full_name": full_name.strip(),
            "timezone": timezone,
            "free_hours_per_day": free_hours,
            "rest_days": sorted(rest_days),
        })
        st.success("Đã lưu hồ sơ.")
    except Exception as exc:
        st.error(f"Không lưu được hồ sơ: {exc}")

st.divider()
st.subheader("Liên kết Telegram")
if profile.get("telegram_chat_id"):
    st.success("Tài khoản đã liên kết với Telegram.")
else:
    st.write("Tạo mã, sau đó mở Telegram Bot và gửi đúng lệnh hiển thị.")
    if st.button("Tạo mã liên kết"):
        try:
            code = api.get_telegram_link_code()
            st.code(f"/start {code}")
        except Exception as exc:
            st.error(f"Không tạo được mã: {exc}")