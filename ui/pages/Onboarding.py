import streamlit as st

st.set_page_config(
    page_title="Khảo sát cá nhân · AI Personal OS",
    page_icon="🧭",
    layout="wide",
    initial_sidebar_state="expanded",
)

from ui import (
    HEALTH_OPTIONS,
    INTEREST_OPTIONS,
    first_name,
    page_heading,
    require_login,
    setup_page,
)

# Trang này không được tự chuyển hướng đến chính nó, nên tắt kiểm tra khảo sát ở setup.
setup_page(enforce_onboarding=False)

if not require_login():
    st.stop()

user = st.session_state.get("user") or {}
if user.get("onboarding_completed") is not False:
    # Đã làm khảo sát (hoặc tài khoản cũ): không cần ở đây nữa.
    st.switch_page("streamlit_app.py")

TOTAL_STEPS = 3
STEP_TITLES = ["Nghề nghiệp & mục tiêu", "Sở thích", "Sức khỏe"]

if "onboarding_step" not in st.session_state:
    st.session_state.onboarding_step = 0
if "onboarding_answers" not in st.session_state:
    st.session_state.onboarding_answers = {}

answers = st.session_state.onboarding_answers
step = st.session_state.onboarding_step

page_heading(
    "KHẢO SÁT BAN ĐẦU",
    f"Chào {first_name(user)}, hãy kể về bạn",
    "Vài câu hỏi ngắn để cá nhân hóa mục tiêu, kế hoạch và lời nhắc cho riêng bạn. "
    "Bạn có thể cập nhật thông tin này sau.",
)

_, center, _ = st.columns([0.45, 2.1, 0.45])
with center:
    st.markdown(
        f'<div class="survey-step">Bước {step + 1}/{TOTAL_STEPS} · {STEP_TITLES[step]}</div>',
        unsafe_allow_html=True,
    )
    st.progress((step + 1) / TOTAL_STEPS)

    with st.container(border=True):
        # ---------- BƯỚC 1: NGHỀ NGHIỆP & MỤC TIÊU ----------
        if step == 0:
            with st.form("onboarding_step_0"):
                occupation = st.text_input(
                    "Bạn đang làm nghề gì?",
                    value=answers.get("occupation", ""),
                    placeholder="VD: Kỹ sư phần mềm, sinh viên năm 3, freelance thiết kế...",
                    key="onb_occupation",
                )
                main_goal = st.text_area(
                    "Mục tiêu lớn nhất của bạn trong năm nay là gì?",
                    value=answers.get("main_goal", ""),
                    placeholder="VD: Đọc 24 cuốn sách, chuyển sang vị trí quản lý, học tiếng Anh đạt IELTS 6.5...",
                    height=130,
                    key="onb_goal",
                )
                submitted = st.form_submit_button("Tiếp tục →", type="primary", use_container_width=True)

            if submitted:
                occupation = occupation.strip()
                main_goal = main_goal.strip()
                if len(occupation) < 2 or len(main_goal) < 5:
                    st.warning("Vui lòng cho biết nghề nghiệp (ít nhất 2 ký tự) và mục tiêu (ít nhất 5 ký tự).")
                else:
                    answers.update(occupation=occupation, main_goal=main_goal)
                    st.session_state.onboarding_step = 1
                    st.rerun()

        # ---------- BƯỚC 2: SỞ THÍCH ----------
        elif step == 1:
            with st.form("onboarding_step_1"):
                interests = st.multiselect(
                    "Bạn thích làm gì trong thời gian rảnh?",
                    options=INTEREST_OPTIONS,
                    default=[i for i in answers.get("interests", []) if i in INTEREST_OPTIONS],
                    placeholder="Chọn một hoặc nhiều sở thích",
                    key="onb_interests",
                )
                col_back, col_next = st.columns(2)
                with col_back:
                    back = st.form_submit_button("← Quay lại", use_container_width=True)
                with col_next:
                    nxt = st.form_submit_button("Tiếp tục →", type="primary", use_container_width=True)

            if back:
                answers["interests"] = interests
                st.session_state.onboarding_step = 0
                st.rerun()
            if nxt:
                answers["interests"] = interests
                st.session_state.onboarding_step = 2
                st.rerun()

        # ---------- BƯỚC 3: SỨC KHỎE & HOÀN TẤT ----------
        else:
            health_codes = list(HEALTH_OPTIONS.keys())
            current_health = answers.get("health_status")
            with st.form("onboarding_step_2"):
                health_status = st.selectbox(
                    "Bạn đánh giá tình trạng sức khỏe hiện tại của mình như thế nào?",
                    options=health_codes,
                    index=health_codes.index(current_health) if current_health in health_codes else None,
                    format_func=lambda code: HEALTH_OPTIONS[code],
                    placeholder="Chọn một mức phù hợp",
                    key="onb_health",
                )
                health_note = st.text_area(
                    "Ghi chú thêm (không bắt buộc)",
                    value=answers.get("health_note", ""),
                    placeholder="VD: Hay đau lưng do ngồi lâu, khó ngủ vào cuối tuần...",
                    height=90,
                    key="onb_health_note",
                )
                st.caption(
                    "Thông tin này chỉ dùng để gợi ý kế hoạch phù hợp hơn với bạn. "
                    "Nó không thay thế tư vấn y tế."
                )
                col_back, col_done = st.columns(2)
                with col_back:
                    back = st.form_submit_button("← Quay lại", use_container_width=True)
                with col_done:
                    finish = st.form_submit_button("Hoàn tất khảo sát", type="primary", use_container_width=True)

            if back:
                answers.update(health_status=health_status, health_note=health_note)
                st.session_state.onboarding_step = 1
                st.rerun()

            if finish:
                if not health_status:
                    st.warning("Vui lòng chọn tình trạng sức khỏe để tiếp tục.")
                else:
                    answers.update(health_status=health_status, health_note=health_note)
                    payload = {
                        "occupation": answers.get("occupation", ""),
                        "main_goal": answers.get("main_goal", ""),
                        "interests": answers.get("interests", []),
                        "health_status": answers["health_status"],
                        "health_note": (answers.get("health_note") or "").strip() or None,
                    }
                    try:
                        saved = st.session_state.api_client.complete_onboarding(payload)
                    except Exception as exc:
                        st.error(f"Không lưu được khảo sát: {exc}")
                    else:
                        # Cập nhật phiên đăng nhập để Tổng quan hiển thị ngay thông tin mới.
                        st.session_state.user = {**user, **(saved or {}), "onboarding_completed": True}
                        st.session_state.pop("onboarding_answers", None)
                        st.session_state.pop("onboarding_step", None)
                        st.switch_page("streamlit_app.py")