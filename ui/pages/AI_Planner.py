from datetime import date, timedelta
from html import escape

import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="AI Chuyên gia & Planner · AI Personal OS",
    page_icon="🛸",
    layout="wide",
    initial_sidebar_state="expanded",
)

from ui import require_login, setup_page

setup_page()

if not require_login():
    st.stop()

api = st.session_state.api_client

# ---------- CSS giao diện Chat kiểu Gemini/Claude + Tin nhắn người dùng căn phải & cố định ----------
st.markdown(
    """
    <style>
    /* Tối ưu không gian full màn hình ở giữa 2 thanh sidebar trái và phải */
    .block-container {
        padding-top: 1.1rem !important;
        padding-bottom: 1.2rem !important;
        padding-right: 312px !important;
        max-width: 100% !important;
    }
    [data-testid="stToolbar"] {
        right: 304px !important;
    }

    /* Thanh menu bên phải tách thành sidebar độc lập toàn chiều cao giống thanh menu bên trái */
    .st-key-ai_right_menu {
        position: fixed !important;
        top: 0 !important;
        right: 0 !important;
        left: auto !important;
        bottom: 0 !important;
        height: 100vh !important;
        transform: none !important;
        width: 292px !important;
        z-index: 999990 !important;
        background: linear-gradient(180deg, #0c1228 0%, #090e20 100%) !important;
        border: none !important;
        border-left: 1px solid rgba(148, 163, 224, 0.22) !important;
        border-radius: 0 !important;
        box-shadow: -6px 0 28px rgba(2, 6, 23, 0.55) !important;
        padding: 1rem 0.9rem 1.25rem !important;
        overflow-y: auto !important;
        overflow-x: hidden !important;
        display: flex !important;
        flex-direction: column !important;
    }
    .st-key-ai_right_menu::-webkit-scrollbar {
        width: 5px;
    }
    .st-key-ai_right_menu::-webkit-scrollbar-thumb {
        background: rgba(148, 163, 224, 0.25);
        border-radius: 999px;
    }
    .ai-right-menu-shell { display: none; }

    /* Thu gọn nhẹ nút & khoảng cách trong menu phải để vừa khít màn hình không cần lướt */
    .st-key-ai_right_menu .stButton > button {
        min-height: 2.02rem !important;
        padding: 0.2rem 0.65rem !important;
        font-size: 0.8rem !important;
        border-radius: 10px !important;
    }
    .st-key-ai_right_menu div[data-testid="stExpander"] {
        margin-bottom: 0.25rem !important;
        border-radius: 12px !important;
    }

    .rm-brand {
        display: flex;
        align-items: center;
        gap: 0.5rem;
        font-family: 'Plus Jakarta Sans', 'Be Vietnam Pro', sans-serif;
        font-size: 1rem;
        font-weight: 800;
        color: #f8fafc;
        padding: 0.1rem 0.2rem 0.45rem;
        border-bottom: 1px solid rgba(148, 163, 224, 0.18);
        margin-bottom: 0.45rem;
    }
    .rm-brand-star {
        color: #38bdf8;
        font-size: 1.1rem;
    }
    .rm-section-lbl {
        font-size: 0.64rem;
        font-weight: 800;
        letter-spacing: 0.1em;
        text-transform: uppercase;
        color: #8d9bc2;
        margin: 0.45rem 0.15rem 0.22rem;
    }
    .rm-divider {
        height: 1px;
        background: rgba(148, 163, 224, 0.18);
        margin: 0.45rem 0.1rem;
    }

    .claude-hero {
        text-align: center;
        max-width: 680px;
        margin: 12vh auto 2rem;
    }
    .claude-hero-title {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        gap: 0.65rem;
        flex-wrap: wrap;
        font-family: Georgia, 'Plus Jakarta Sans', 'Be Vietnam Pro', serif;
        font-size: clamp(1.55rem, 2.7vw, 2.2rem);
        font-weight: 600;
        color: #f8fafc;
        letter-spacing: -0.02em;
        line-height: 1.24;
        margin-bottom: 0.45rem;
    }
    .claude-starburst {
        color: #e07a5f;
        font-size: 1.75rem;
        line-height: 1;
        filter: drop-shadow(0 0 10px rgba(224, 122, 95, 0.45));
    }
    .claude-hero-sub {
        font-size: 0.9rem;
        color: #94a3b8;
        line-height: 1.55;
    }
    .chat-active-pill {
        display: inline-flex;
        align-items: center;
        gap: 0.45rem;
        padding: 0.24rem 0.75rem;
        border-radius: 999px;
        background: rgba(139, 92, 246, 0.16);
        border: 1px solid rgba(167, 139, 250, 0.35);
        color: #ddd6fe;
        font-size: 0.75rem;
        font-weight: 650;
        margin-bottom: 0.55rem;
    }

    /* Giữ cố định khung nhập chat ở đáy màn hình, căn trái theo vùng chat */
    [data-testid="stBottom"] {
        background: linear-gradient(180deg, rgba(7, 11, 26, 0) 0%, rgba(7, 11, 26, 0.92) 32%, #070b1a 100%) !important;
        padding-top: 0.75rem !important;
        padding-bottom: 0.65rem !important;
        padding-right: 312px !important;
    }
    [data-testid="stBottomBlockContainer"] {
        background: transparent !important;
        max-width: 100% !important;
        margin-left: 0 !important;
        margin-right: 0 !important;
    }
    [data-testid="stChatInput"] {
        background: rgba(16, 23, 47, 0.96) !important;
        border: 1px solid rgba(167, 139, 250, 0.42) !important;
        border-radius: 18px !important;
        box-shadow: 0 10px 28px rgba(3, 7, 24, 0.65) !important;
    }
    @media (max-width: 1000px) {
        .block-container { padding-right: 1rem !important; }
        [data-testid="stBottom"] { padding-right: 1rem !important; }
        [data-testid="stToolbar"] { right: 1.4rem !important; }
        .st-key-ai_right_menu {
            position: static !important;
            width: 100% !important;
            height: auto !important;
        }
    }

    /* Bong bóng tin nhắn người dùng lệch sang phải trong luồng chat */
    .user-msg-row {
        display: flex;
        justify-content: flex-end;
        align-items: flex-end;
        gap: 0.5rem;
        margin: 0.55rem 0 0.8rem;
    }
    .user-msg-bubble {
        max-width: 78%;
        background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 100%);
        border: 1px solid rgba(196, 181, 253, 0.35);
        color: #ffffff;
        padding: 0.65rem 1rem;
        border-radius: 18px 18px 4px 18px;
        font-size: 0.9rem;
        line-height: 1.5;
        box-shadow: 0 4px 14px rgba(79, 70, 229, 0.25);
        white-space: pre-wrap;
        word-break: break-word;
    }
    .user-msg-avatar {
        width: 30px;
        height: 30px;
        border-radius: 50%;
        background: rgba(56, 189, 248, 0.22);
        border: 1px solid rgba(56, 189, 248, 0.5);
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 0.9rem;
        flex-shrink: 0;
    }

    /* ---------------- Interactive Cosmic Quiz ---------------- */
    .st-key-cosmic_quiz_card {
        background: linear-gradient(145deg, rgba(16, 23, 47, 0.96) 0%, rgba(28, 22, 66, 0.94) 100%) !important;
        border: 1px solid rgba(167, 139, 250, 0.42) !important;
        border-radius: 22px !important;
        padding: 1.25rem 1.45rem !important;
        box-shadow: 0 14px 34px rgba(3, 7, 24, 0.55), 0 0 22px rgba(139, 92, 246, 0.14) !important;
        margin: 0.75rem 0 1rem !important;
    }
    .quiz-top-bar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 0.55rem;
    }
    .quiz-step-pill {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 0.22rem 0.72rem;
        border-radius: 999px;
        background: rgba(56, 189, 248, 0.16);
        border: 1px solid rgba(56, 189, 248, 0.4);
        color: #7dd3fc;
        font-size: 0.72rem;
        font-weight: 800;
        letter-spacing: 0.08em;
        text-transform: uppercase;
    }
    .quiz-pct-lbl {
        font-size: 0.76rem;
        font-weight: 800;
        color: #c4b5fd;
    }
    .quiz-track {
        width: 100%;
        height: 7px;
        border-radius: 999px;
        background: rgba(148, 163, 224, 0.18);
        overflow: hidden;
        margin-bottom: 1.05rem;
    }
    .quiz-fill {
        height: 100%;
        border-radius: 999px;
        background: linear-gradient(90deg, #38bdf8 0%, #8b5cf6 55%, #f472b6 100%);
        box-shadow: 0 0 10px rgba(139, 92, 246, 0.55);
        transition: width 0.25s ease;
    }
    .quiz-question {
        font-family: 'Plus Jakarta Sans', 'Be Vietnam Pro', sans-serif;
        font-size: 1.12rem;
        font-weight: 800;
        color: #f8fafc;
        line-height: 1.42;
        margin-bottom: 0.85rem;
    }
    .st-key-cosmic_quiz_card .stButton > button {
        text-align: left !important;
        justify-content: flex-start !important;
        border-radius: 14px !important;
        padding: 0.65rem 0.95rem !important;
        min-height: 2.85rem !important;
        font-size: 0.88rem !important;
        font-weight: 650 !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------- Khởi tạo Session State ----------
st.session_state.setdefault("selected_pillar_id", None)
st.session_state.setdefault("chat_mode", "free")  # "free" (Chat tự do) hoặc "pillar" (4 trụ cột)
st.session_state.setdefault("survey_requested_for_sid", None)
st.session_state.setdefault("expert_sessions_by_pillar", {})
st.session_state.setdefault("expert_session_cache", {})
st.session_state.setdefault("free_chat_session_id", None)
st.session_state.setdefault("pending_quick_message", None)
st.session_state.setdefault("force_plan_next", False)
st.session_state.setdefault("pending_lock_goal_id", None)
st.session_state.setdefault("plan_start_date", date.today())
st.session_state.setdefault("plan_deadline_date", date.today() + timedelta(days=90))
st.session_state.setdefault("plan_is_hard_habit", False)

if st.session_state.pending_lock_goal_id is not None:
    with st.container(border=True):
        st.warning("Kế hoạch vừa lưu chưa được khóa phiên bản gốc.")
        if st.button("🔒 Khóa kế hoạch ngay", type="primary", key="retry_lock_btn"):
            try:
                api.lock_goal(st.session_state.pending_lock_goal_id)
            except Exception as exc:
                st.error(f"Chưa khóa được: {exc}")
            else:
                st.session_state.pending_lock_goal_id = None
                st.success("Đã khóa kế hoạch thành công!")

# ---------- Tải danh sách Chuyên gia 4 trụ cột ----------
try:
    personas = api.get_expert_personas()
except Exception as exc:
    st.error(f"Không tải được danh sách Chuyên gia AI: {exc}")
    st.stop()

if not personas:
    st.info("Chưa có dữ liệu trụ cột.")
    st.stop()

persona_map = {p["pillar_id"]: p for p in personas}
if st.session_state.selected_pillar_id not in persona_map:
    focus_candidate = next(
        (p["pillar_id"] for p in personas if (p.get("user_snapshot") or {}).get("audit_priority") == "focus"),
        personas[0]["pillar_id"],
    )
    st.session_state.selected_pillar_id = focus_candidate


def start_fresh_free_chat() -> dict:
    """Tạo cuộc trò chuyện mới ở trạng thái Chat tự do."""
    base_pid = personas[0]["pillar_id"]
    fresh = api.create_expert_session(pillar_id=base_pid, title="Chat tự do")
    new_sid = fresh["session_id"]
    st.session_state.chat_mode = "free"
    st.session_state.selected_pillar_id = base_pid
    st.session_state.free_chat_session_id = new_sid
    st.session_state.expert_session_cache[new_sid] = fresh
    st.session_state.survey_requested_for_sid = None
    st.session_state.pending_quick_message = None
    st.session_state.force_plan_next = False
    return fresh


# Mỗi lần điều hướng vào trang AI Chuyên gia & Planner từ trang khác -> tự tạo cuộc trò chuyện mới ở chế độ Chat tự do
if st.session_state.get("_last_page") != "AI_Planner.py":
    st.session_state["_last_page"] = "AI_Planner.py"
    start_fresh_free_chat()


def ensure_active_session() -> dict:
    if st.session_state.chat_mode == "free":
        sid = st.session_state.free_chat_session_id
        if sid and sid in st.session_state.expert_session_cache:
            return st.session_state.expert_session_cache[sid]
        return start_fresh_free_chat()

    pillar_id = st.session_state.selected_pillar_id
    sid = st.session_state.expert_sessions_by_pillar.get(pillar_id)
    if sid and sid in st.session_state.expert_session_cache:
        return st.session_state.expert_session_cache[sid]

    if not sid:
        existing_list = api.get_expert_sessions(pillar_id=pillar_id)
        if existing_list:
            sid = existing_list[0]["id"]

    if sid:
        try:
            detail = api.get_expert_session_detail(sid)
            st.session_state.expert_sessions_by_pillar[pillar_id] = sid
            st.session_state.expert_session_cache[sid] = detail
            return detail
        except Exception:
            pass

    created = api.create_expert_session(pillar_id=pillar_id)
    new_sid = created["session_id"]
    st.session_state.expert_sessions_by_pillar[pillar_id] = new_sid
    st.session_state.expert_session_cache[new_sid] = created
    return created


def _fallback_survey_for_pillar(pillar_name: str) -> list:
    """Bảng khảo sát chỉ dùng khi người dùng bấm chọn 1 trong 4 trụ cột."""
    return [
        {
            "question": f"1. Mục tiêu cụ thể bạn muốn đạt được trong lĩnh vực {pillar_name} là gì?",
            "suggested_options": [
                "Xây dựng thói quen kỷ luật đều đặn mỗi ngày",
                "Đạt một cột mốc kết quả rõ ràng trong 1–3 tháng tới",
                "Cải thiện toàn diện từ nền tảng hiện tại",
            ],
            "placeholder": "VD: Đạt IELTS 7.0, chạy bộ 5km, tiết kiệm 10 triệu...",
        },
        {
            "question": "2. Trạng thái / điểm xuất phát hiện tại của bạn ra sao?",
            "suggested_options": [
                "Mới bắt đầu, cần lộ trình từ cơ bản",
                "Đã có nền tảng nhưng thiếu đều đặn",
                "Đang làm tốt, muốn tăng tốc bứt phá",
            ],
            "placeholder": "Mô tả ngắn tình trạng hiện tại của bạn...",
        },
        {
            "question": "3. Bạn có thể dành bao nhiêu buổi/tuần & khung giờ nào thuận tiện nhất?",
            "suggested_options": [
                "3–4 buổi/tuần (30–45 phút/buổi) vào buổi tối",
                "5–6 buổi/tuần (45–60 phút/buổi) vào buổi sáng",
                "Mỗi ngày một ít (15–30 phút/ngày)",
            ],
            "placeholder": "VD: Thứ 2-4-6 từ 20:00 đến 21:00...",
        },
    ]


is_free_mode = st.session_state.chat_mode == "free"
active_pillar_id: int = st.session_state.selected_pillar_id
active_persona = persona_map[active_pillar_id]
snap = active_persona.get("user_snapshot") or {}

sources = api.get_knowledge_sources(pillar_id=None if is_free_mode else active_pillar_id)
session_data = ensure_active_session()
current_sid = session_data["session_id"]
messages = session_data.get("messages") or []
user_messages = [m for m in messages if m.get("role") == "user"]
user_turns_cnt = len(user_messages)

# ==============================================================================
# BỐ CỤC CHÍNH: TRÁI (KHUNG CHAT CỐ ĐỊNH LỆNH HỎI) · PHẢI (MENU: CHAT MỚI, CHAT TỰ DO, 4 TRỤ CỘT, LỊCH SỬ CHAT)
# ==============================================================================
col_chat = st.container()
with col_chat:
        if is_free_mode:
            st.markdown(
                '<div class="chat-active-pill">💬 Chat tự do · Trò chuyện trực tiếp cùng AI</div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                f'<div class="chat-active-pill">✹ {escape(active_persona["icon"])} {escape(active_persona["pillar_name"])}'
                f' · {escape(active_persona.get("expert_title", ""))}</div>',
                unsafe_allow_html=True,
            )

        # Khi cuộc trò chuyện mới bắt đầu -> hiện màn chào gọn gàng
        if user_turns_cnt == 0 and st.session_state.survey_requested_for_sid == current_sid:
            pass
        elif user_turns_cnt == 0:
            st.markdown(
                """
                <div class="claude-hero">
                    <div class="claude-hero-title">
                        <span class="claude-starburst">✹</span>
                        <span>Tôi có thể giúp gì cho bạn hôm nay?</span>
                    </div>
                    <div class="claude-hero-sub">
                        Bạn đang ở chế độ <b>Chat tự do</b>. Hãy nhắn trực tiếp bên dưới, hoặc chọn 1 trong <b>4 trụ cột</b> ở menu bên phải để AI gửi khảo sát lập mục tiêu.
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            # Vùng cuộn riêng cho nội dung trả lời của AI & lịch sử hội thoại
            chat_stream = st.container(border=False)
            with chat_stream:
                for m_idx, msg in enumerate(messages):
                    if is_free_mode and m_idx == 0 and msg.get("role") != "user":
                        continue
                    is_user = msg.get("role") == "user"
                    if is_user:
                        # Lệnh người dùng hỏi lệch sang bên phải như Gemini / Claude / ChatGPT
                        safe_u = escape(str(msg.get("content", "")))
                        st.markdown(
                            f'<div class="user-msg-row">'
                            f'  <div class="user-msg-bubble">{safe_u}</div>'
                            f'  <div class="user-msg-avatar">👨‍🚀</div>'
                            f'</div>',
                            unsafe_allow_html=True,
                        )
                    else:
                        ai_avatar = "✨" if is_free_mode else active_persona.get("icon", "✨")
                        with st.chat_message("assistant", avatar=ai_avatar):
                            st.markdown(msg.get("content", ""))
                            citations = msg.get("citations") or []
                            if citations:
                                cite_html = "".join(
                                    f'<div class="citation-box">'
                                    f'<b>📖 Nguồn: {escape(str(c.get("source_title", "")))}</b> · <i>{escape(str(c.get("locator", "")))}</i><br/>'
                                    f'<span>“{escape(str(c.get("snippet", "")))}”</span></div>'
                                    for c in citations[:3]
                                )
                                st.markdown(cite_html, unsafe_allow_html=True)

        discovery_form = []
        # Hiển thị Quiz tương tác ngay khi chọn 1 trong 4 trụ cột hoặc khi AI trả về discovery_form
        if not is_free_mode:
            latest_assistant = next((m for m in reversed(messages) if m.get("role") == "assistant"), {})
            discovery_form = latest_assistant.get("discovery_form") or []
            if st.session_state.survey_requested_for_sid == current_sid and not discovery_form:
                discovery_form = _fallback_survey_for_pillar(active_persona["pillar_name"])
            if session_data.get("latest_draft") and st.session_state.survey_requested_for_sid != current_sid:
                discovery_form = []

            if discovery_form:
                quiz_id = f"quiz_{current_sid}_{len(messages)}"
                quiz_store = st.session_state.setdefault("cosmic_quiz_store", {})
                if quiz_id not in quiz_store:
                    quiz_store[quiz_id] = {
                        "step": 0,
                        "answers": {},
                        "details": {},
                        "extra_wish": "",
                    }
                q_state = quiz_store[quiz_id]
                total_q = len(discovery_form)
                total_steps = total_q + 1  # Bước cuối: hỏi tài liệu tham khảo (Link / File)
                step = max(0, min(int(q_state["step"]), total_steps - 1))
                q_state["step"] = step
                pct = int(round(((step + 1) / total_steps) * 100))

                with st.container(key="cosmic_quiz_card", border=True):
                    if step < total_q:
                        q_item = discovery_form[step]
                        q_text = str(q_item.get("question") or f"Câu hỏi {step + 1}")
                        opts = list(q_item.get("suggested_options") or [])

                        st.markdown(
                            f'<div class="quiz-top-bar">'
                            f'  <span class="quiz-step-pill">✨ QUIZ ĐỊNH HƯỚNG · CÂU {step + 1}/{total_q}</span>'
                            f'  <span class="quiz-pct-lbl">{pct}%</span>'
                            f'</div>'
                            f'<div class="quiz-track"><div class="quiz-fill" style="width:{pct}%"></div></div>'
                            f'<div class="quiz-question">{escape(q_text)}</div>',
                            unsafe_allow_html=True,
                        )

                        letters = ["A", "B", "C", "D", "E", "F"]
                        current_choice = q_state["answers"].get(step, "")
                        for o_idx, opt_txt in enumerate(opts):
                            badge = letters[o_idx] if o_idx < len(letters) else str(o_idx + 1)
                            is_picked = current_choice == opt_txt
                            prefix = f"✓ [{badge}] " if is_picked else f"[{badge}] "
                            if st.button(
                                f"{prefix}{opt_txt}",
                                key=f"{quiz_id}_opt_{step}_{o_idx}",
                                type="primary" if is_picked else "secondary",
                                use_container_width=True,
                            ):
                                q_state["answers"][step] = opt_txt
                                q_state["step"] = step + 1
                                st.rerun()

                        detail_val = st.text_input(
                            "Hoặc nhập thêm chi tiết riêng của bạn (tùy chọn)",
                            value=q_state["details"].get(step, ""),
                            placeholder=q_item.get("placeholder", "Nhập thêm con số/môn học/lịch trình cụ thể nếu muốn..."),
                            key=f"{quiz_id}_det_{step}",
                        )
                        q_state["details"][step] = detail_val

                        st.markdown("<div style='height:0.35rem'></div>", unsafe_allow_html=True)
                        nav_prev, nav_mid, nav_next = st.columns([1.1, 1.4, 1.6], vertical_alignment="center")
                        with nav_prev:
                            if step > 0:
                                if st.button("← Câu trước", key=f"{quiz_id}_prev_{step}", use_container_width=True):
                                    q_state["step"] = step - 1
                                    st.rerun()
                        with nav_mid:
                            answered_cnt = sum(
                                1 for i in range(total_q)
                                if (q_state["answers"].get(i) or q_state["details"].get(i, "").strip())
                            )
                            st.caption(f"Đã trả lời {answered_cnt}/{total_q} câu")
                        with nav_next:
                            next_lbl = "Tiếp: Tài liệu tham khảo →" if step == total_q - 1 else "Câu tiếp theo →"
                            if st.button(next_lbl, type="primary", key=f"{quiz_id}_next_{step}", use_container_width=True):
                                q_state["step"] = step + 1
                                st.rerun()
                    else:
                        # Bước cuối: Hỏi người dùng có tài liệu tham khảo (Link hoặc File) để AI dựa vào lập kế hoạch không
                        st.markdown(
                            f'<div class="quiz-top-bar">'
                            f'  <span class="quiz-step-pill">📎 BƯỚC CUỐI · TÀI LIỆU THAM KHẢO</span>'
                            f'  <span class="quiz-pct-lbl">{pct}%</span>'
                            f'</div>'
                            f'<div class="quiz-track"><div class="quiz-fill" style="width:{pct}%"></div></div>'
                            f'<div class="quiz-question">Bạn có tài liệu tham khảo cho mục tiêu này không?</div>',
                            unsafe_allow_html=True,
                        )
                        st.caption(
                            "Gửi link (YouTube, bài viết, khóa học) hoặc tải file (PDF, DOCX, TXT, MD, CSV) để AI đọc và lập kế hoạch bám sát tài liệu của bạn. Nếu không có, bạn có thể bấm tạo kế hoạch ngay."
                        )

                        q_tab_link, q_tab_file = st.tabs(["🔗 Gửi Link tài liệu", "📄 Tải File tài liệu"])
                        with q_tab_link:
                            with st.form(f"{quiz_id}_ref_link_form", clear_on_submit=True):
                                q_link_url = st.text_input(
                                    "Đường dẫn (YouTube / Web / Tài liệu online)",
                                    placeholder="https://youtube.com/watch?v=... hoặc link khóa học, bài viết",
                                )
                                q_link_note = st.text_input(
                                    "Ghi chú cho AI (tùy chọn)",
                                    placeholder="VD: Bám sát lộ trình 8 tuần trong link này...",
                                )
                                if st.form_submit_button("📥 Thêm link tài liệu", type="secondary", use_container_width=True):
                                    if len(q_link_url.strip()) >= 6:
                                        stype = "youtube" if ("youtube.com" in q_link_url.lower() or "youtu.be" in q_link_url.lower()) else "web"
                                        with st.spinner("Đang đọc & phân tích link tài liệu…"):
                                            try:
                                                api.add_knowledge_link(
                                                    {
                                                        "pillar_id": active_pillar_id,
                                                        "source_type": stype,
                                                        "url_or_title": q_link_url.strip(),
                                                        "raw_text": q_link_note.strip() or None,
                                                    }
                                                )
                                            except Exception as exc:
                                                st.error(f"Lỗi đọc link: {exc}")
                                            else:
                                                st.success("Đã thêm link tài liệu thành công!")
                                                st.rerun()
                                    else:
                                        st.warning("Vui lòng nhập đường dẫn hợp lệ (tối thiểu 6 ký tự).")

                        with q_tab_file:
                            q_up_doc = st.file_uploader(
                                "Chọn file tài liệu tham khảo (PDF, DOCX, TXT, MD, CSV)",
                                type=["pdf", "docx", "doc", "txt", "md", "csv"],
                                key=f"{quiz_id}_ref_file",
                            )
                            if q_up_doc is not None:
                                if st.button(
                                    f"📥 Tải lên & Phân tích '{q_up_doc.name[:28]}'",
                                    type="secondary",
                                    key=f"{quiz_id}_upload_btn",
                                    use_container_width=True,
                                ):
                                    with st.spinner("AI đang đọc file tài liệu…"):
                                        try:
                                            api.upload_knowledge_file(active_pillar_id, q_up_doc)
                                        except Exception as exc:
                                            st.error(f"Lỗi tải file: {exc}")
                                        else:
                                            st.success(f"Đã đính kèm '{q_up_doc.name}'!")
                                            st.rerun()

                        active_quiz_sources = [s for s in sources if s.get("is_active")]
                        if active_quiz_sources:
                            src_titles = " · ".join(
                                f"{str(s.get('title', 'Tài liệu'))[:36]}" for s in active_quiz_sources[:4]
                            )
                            more_txt = f" (+{len(active_quiz_sources) - 4})" if len(active_quiz_sources) > 4 else ""
                            st.info(f"📎 Đang đính kèm {len(active_quiz_sources)} tài liệu cho AI: **{src_titles}{more_txt}**")

                        wish_val = st.text_input(
                            "Yêu cầu riêng thêm cho AI (không bắt buộc)",
                            value=q_state.get("extra_wish", ""),
                            placeholder="VD: Muốn học theo Pomodoro, ưu tiên buổi tối, không xếp lịch tối Thứ 6...",
                            key=f"{quiz_id}_wish",
                        )
                        q_state["extra_wish"] = wish_val

                        st.markdown("<div style='height:0.35rem'></div>", unsafe_allow_html=True)
                        nav_prev, nav_mid, nav_next = st.columns([1.05, 1.25, 1.8], vertical_alignment="center")
                        with nav_prev:
                            if st.button("← Câu trước", key=f"{quiz_id}_prev_ref", use_container_width=True):
                                q_state["step"] = total_q - 1
                                st.rerun()
                        with nav_mid:
                            if active_quiz_sources:
                                st.caption(f"📎 {len(active_quiz_sources)} tài liệu đã gắn")
                            else:
                                st.caption("Không gắn tài liệu (tùy chọn)")
                        with nav_next:
                            if st.button("🚀 Hoàn tất & Lập kế hoạch", type="primary", key=f"{quiz_id}_submit", use_container_width=True):
                                lines = ["Kết quả Quiz định hướng mục tiêu của mình:"]
                                for i, item_q in enumerate(discovery_form):
                                    qt = item_q.get("question", f"Câu hỏi {i + 1}")
                                    p_opt = str(q_state["answers"].get(i) or "").strip()
                                    c_det = str(q_state["details"].get(i) or "").strip()
                                    ans_val = (
                                        f"{p_opt} ({c_det})" if (p_opt and c_det)
                                        else (c_det or p_opt or "Theo gợi ý tối ưu của chuyên gia")
                                    )
                                    lines.append(f"- {qt} -> {ans_val}")
                                if active_quiz_sources:
                                    ref_list = ", ".join(str(s.get("title") or "Tài liệu") for s in active_quiz_sources)
                                    lines.append(
                                        f"- Tài liệu tham khảo đính kèm: {ref_list}. Hãy dựa trực tiếp vào nội dung các tài liệu tham khảo này để xây dựng kế hoạch chi tiết."
                                    )
                                if str(q_state.get("extra_wish") or "").strip():
                                    lines.append(f"- Yêu cầu thêm: {q_state['extra_wish'].strip()}")
                                # Ghi nhớ tên mục tiêu gốc của người dùng từ câu hỏi 1 của Quiz (không để AI tự ý đổi)
                                q0_det = str(q_state["details"].get(0) or "").strip()
                                q0_opt = str(q_state["answers"].get(0) or "").strip()
                                exact_goal = q0_det or q0_opt
                                if exact_goal:
                                    st.session_state.setdefault("user_exact_goal_titles", {})[current_sid] = exact_goal
                                quiz_store.pop(quiz_id, None)
                                st.session_state.survey_requested_for_sid = None
                                st.session_state.pending_quick_message = "\n".join(lines)
                                st.session_state.force_plan_next = True
                                st.rerun()



        if user_turns_cnt > 0 and not session_data.get("latest_draft") and not discovery_form:
            if st.button("🎯 Chuyển kế hoạch này thành Mục tiêu 4 cấp để lưu", type="primary", key=f"btn_gen_draft_{current_sid}"):
                st.session_state.pending_quick_message = "Hãy tổng hợp kế hoạch trên thành Bản đề xuất chi tiết Tháng → Tuần → Ngày để mình lưu vào Mục tiêu 4 cấp."
                st.session_state.force_plan_next = True
                st.rerun()

# ==============================================================================
# MENU BÊN PHẢI: CUỘC TRÒ CHUYỆN MỚI · CHAT TỰ DO · 4 TRỤ CỘT · LỊCH SỬ CHAT · NOTEBOOK
# ==============================================================================
with st.container(key="ai_right_menu", border=True):
        st.markdown('<span class="ai-right-menu-shell"></span>', unsafe_allow_html=True)
        st.markdown(
            '<div class="rm-brand"><span class="rm-brand-star">✦</span><span>AI Planner</span></div>',
            unsafe_allow_html=True,
        )

        # 1. Cuộc trò chuyện mới (mặc định mở Chat tự do)
        if st.button("✏️ Cuộc trò chuyện mới", use_container_width=True, key="rm_new_chat"):
            start_fresh_free_chat()
            st.rerun()

        # 2. Chế độ Chat tự do
        st.markdown('<div class="rm-section-lbl">Chế độ trò chuyện</div>', unsafe_allow_html=True)
        if st.button(
            "💬 Chat tự do",
            key="rm_mode_free",
            type="primary" if is_free_mode else "secondary",
            use_container_width=True,
            help="Hỏi đáp tự do với AI, không bật form khảo sát",
        ):
            start_fresh_free_chat()
            st.rerun()

        # 3. 4 Trụ cột (bấm để chọn lĩnh vực & mở khảo sát lập mục tiêu)
        st.markdown('<div class="rm-section-lbl">4 Trụ cột (Tạo mục tiêu)</div>', unsafe_allow_html=True)
        for p_item in personas[:4]:
            pid = p_item["pillar_id"]
            is_active_p = (not is_free_mode) and (pid == active_pillar_id)
            if st.button(
                f"{p_item['icon']} {p_item['pillar_name']}",
                key=f"rm_pillar_{pid}",
                type="primary" if is_active_p else "secondary",
                use_container_width=True,
                help=f"Bắt đầu khảo sát mục tiêu {p_item['pillar_name']}",
            ):
                fresh = api.create_expert_session(pillar_id=pid)
                new_sid = fresh["session_id"]
                st.session_state.chat_mode = "pillar"
                st.session_state.selected_pillar_id = pid
                st.session_state.expert_sessions_by_pillar[pid] = new_sid
                st.session_state.expert_session_cache[new_sid] = fresh
                st.session_state.survey_requested_for_sid = new_sid
                st.session_state.pending_quick_message = None
                st.rerun()

        st.markdown('<div class="rm-divider"></div>', unsafe_allow_html=True)

        # 5. Thêm tài liệu tham khảo
        active_src_cnt = len([s for s in sources if s.get("is_active")])
        with st.expander(f"📎 Thêm tài liệu ({active_src_cnt}/{len(sources)})", expanded=False):
            st.caption("Gắn link YouTube, PDF, DOCX hoặc ghi chú cho AI.")
            t_link, t_file, t_note = st.tabs(["🔗 Link", "📄 File", "📝 Ghi chú"])
            with t_link:
                with st.form(f"side_link_form_{active_pillar_id}", clear_on_submit=True):
                    link_url = st.text_input("Link YouTube / Web", placeholder="https://youtube.com/watch?v=...")
                    link_note = st.text_input("Lưu ý (tùy chọn)", placeholder="VD: Áp dụng phương pháp ở phút thứ 4")
                    if st.form_submit_button("Thêm nguồn", type="primary", width="stretch"):
                        if len(link_url.strip()) >= 6:
                            stype = "youtube" if ("youtube.com" in link_url.lower() or "youtu.be" in link_url.lower()) else "web"
                            with st.spinner("Đang đọc nguồn…"):
                                try:
                                    api.add_knowledge_link(
                                        {
                                            "pillar_id": active_pillar_id,
                                            "source_type": stype,
                                            "url_or_title": link_url.strip(),
                                            "raw_text": link_note.strip() or None,
                                        }
                                    )
                                except Exception as exc:
                                    st.error(f"Lỗi đọc nguồn: {exc}")
                                else:
                                    st.rerun()

            with t_file:
                up_doc = st.file_uploader(
                    "Tải PDF, DOCX, TXT, MD",
                    type=["pdf", "docx", "doc", "txt", "md", "csv"],
                    key=f"side_doc_{active_pillar_id}",
                )
                if up_doc is not None:
                    if st.button(f"📥 Phân tích '{up_doc.name[:20]}'", type="primary", width="stretch"):
                        with st.spinner("AI đang đọc tài liệu…"):
                            try:
                                api.upload_knowledge_file(active_pillar_id, up_doc)
                            except Exception as exc:
                                st.error(f"Lỗi tải file: {exc}")
                            else:
                                st.rerun()

            with t_note:
                with st.form(f"side_note_form_{active_pillar_id}", clear_on_submit=True):
                    n_title = st.text_input("Tiêu đề", placeholder="VD: Đề cương môn Cấu trúc dữ liệu")
                    n_body = st.text_area("Nội dung", height=80, placeholder="Dán đề cương, giáo án...")
                    if st.form_submit_button("Lưu ghi chú", width="stretch"):
                        if len(n_title.strip()) >= 2 and len(n_body.strip()) >= 10:
                            api.add_knowledge_link(
                                {
                                    "pillar_id": active_pillar_id,
                                    "source_type": "text",
                                    "url_or_title": n_title.strip(),
                                    "raw_text": n_body.strip(),
                                }
                            )
                            st.rerun()

            for src in sources:
                sid_src = src["id"]
                sc1, sc2, sc3 = st.columns([0.18, 0.64, 0.18], vertical_alignment="center")
                chk = sc1.checkbox("Bật", value=bool(src.get("is_active", True)), key=f"chk_s_{sid_src}", label_visibility="collapsed")
                if chk != bool(src.get("is_active", True)):
                    api.toggle_knowledge_source(sid_src, chk)
                    st.rerun()
                sc2.markdown(
                    f'<span class="source-type-pill">{escape(str(src.get("source_type", "DOC")).upper())}</span>'
                    f'<span style="font-size:.78rem;font-weight:700">{escape(str(src.get("title", ""))[:32])}</span>',
                    unsafe_allow_html=True,
                )
                if sc3.button("✕", key=f"del_s_{sid_src}"):
                    api.delete_knowledge_source(sid_src)
                    st.rerun()

        st.markdown('<div class="rm-divider"></div>', unsafe_allow_html=True)

        # 4. Lịch sử chat
        st.markdown('<div class="rm-section-lbl">Lịch sử chat</div>', unsafe_allow_html=True)
        try:
            history_sessions = api.get_expert_sessions(pillar_id=None if is_free_mode else active_pillar_id) or []
        except Exception:
            history_sessions = []

        if not history_sessions:
            st.caption("Chưa có cuộc trò chuyện nào.")
        else:
            for h_sess in history_sessions[:5]:
                h_sid = h_sess.get("id") or h_sess.get("session_id")
                h_title = str(h_sess.get("title") or f"Phiên #{h_sid}").strip()
                if len(h_title) > 26:
                    h_title = h_title[:24].rstrip() + "…"
                is_curr = h_sid == current_sid
                hc1, hc2 = st.columns([4.4, 1.0], vertical_alignment="center")
                with hc1:
                    if st.button(
                        f"{'● ' if is_curr else ''}{h_title}",
                        key=f"hist_open_{h_sid}",
                        type="primary" if is_curr else "secondary",
                        use_container_width=True,
                    ):
                        try:
                            detail = api.get_expert_session_detail(h_sid)
                            st.session_state.expert_session_cache[h_sid] = detail
                            h_t_raw = str(h_sess.get("title") or "").strip()
                            is_hist_free = (
                                (detail.get("extracted_context") or {}).get("chat_mode") == "free"
                                or h_t_raw.lower() == "chat tự do"
                                or h_t_raw.startswith("💬")
                            )
                            if is_hist_free:
                                st.session_state.chat_mode = "free"
                                st.session_state.free_chat_session_id = h_sid
                            else:
                                h_pid = detail.get("pillar_id") or active_pillar_id
                                st.session_state.chat_mode = "pillar"
                                st.session_state.selected_pillar_id = h_pid
                                st.session_state.expert_sessions_by_pillar[h_pid] = h_sid
                            st.session_state.survey_requested_for_sid = None
                            st.rerun()
                        except Exception as exc:
                            st.error(f"Không mở được phiên chat: {exc}")
                with hc2:
                    if st.button("✕", key=f"hist_del_{h_sid}", use_container_width=True, help="Xóa cuộc trò chuyện"):
                        try:
                            api.delete_expert_session(h_sid)
                        except Exception:
                            pass
                        st.session_state.expert_session_cache.pop(h_sid, None)
                        if st.session_state.free_chat_session_id == h_sid:
                            st.session_state.free_chat_session_id = None
                        if st.session_state.expert_sessions_by_pillar.get(active_pillar_id) == h_sid:
                            st.session_state.expert_sessions_by_pillar.pop(active_pillar_id, None)
                        st.rerun()


# ---------- Ô nhập chat ghim cố định ở đáy màn hình (không bao giờ cuộn theo tin nhắn AI) ----------
typed_msg = st.chat_input(
    "Hỏi AI bất kỳ điều gì..." if is_free_mode else f"Nhắn cho chuyên gia {active_persona['pillar_name']}...",
    key=f"claude_chat_input_{current_sid}",
    submit_mode="disable",
)

# ---------- Xử lý gửi tin nhắn vào Boxchat ----------
outgoing_text = typed_msg or st.session_state.pending_quick_message
if outgoing_text:
    if typed_msg and current_sid not in st.session_state.get("user_exact_goal_titles", {}):
        st.session_state.setdefault("user_exact_goal_titles", {})[current_sid] = typed_msg.strip()[:160]
    force_flag = bool(st.session_state.force_plan_next)
    st.session_state.pending_quick_message = None
    st.session_state.force_plan_next = False

    active_src_ids = [s["id"] for s in sources if s.get("is_active")]
    chat_payload = {
        "session_id": current_sid,
        "pillar_id": active_pillar_id,
        "message": outgoing_text.strip(),
        "source_ids": active_src_ids,
        "force_generate_plan": force_flag,
        "start_date": st.session_state.plan_start_date.isoformat(),
        "deadline": st.session_state.plan_deadline_date.isoformat(),
        "is_hard_habit": bool(st.session_state.plan_is_hard_habit),
        "daily_throughput_limit": None,
    }
    with st.spinner("✨ AI đang phản hồi…"):
        try:
            turn_res = api.send_expert_chat(chat_payload)
        except Exception as exc:
            st.error(f"Chuyên gia AI chưa phản hồi được: {exc}")
        else:
            refreshed = api.get_expert_session_detail(turn_res["session_id"])
            if is_free_mode:
                st.session_state.free_chat_session_id = turn_res["session_id"]
            else:
                st.session_state.expert_sessions_by_pillar[active_pillar_id] = turn_res["session_id"]
            st.session_state.expert_session_cache[turn_res["session_id"]] = refreshed
            st.rerun()

# ==========================================================
# BƯỚC 3: BẢN ĐỀ XUẤT CÁ NHÂN HÓA TRỰC QUAN (CHỈ HIỆN KHI Ở CHẾ ĐỘ 4 TRỤ CỘT)
# ==========================================================
latest_draft = session_data.get("latest_draft")
if latest_draft:
    st.markdown("---")
    st.markdown(
        '<div class="survey-step">Bản đề xuất cá nhân hóa (Chưa lưu — Bạn tự do thêm/bớt/sửa trước khi xác nhận)</div>',
        unsafe_allow_html=True,
    )

    capacity = session_data.get("capacity_warning") or {}
    if capacity.get("is_overloaded"):
        st.warning(
            f"⚠ Lịch dự kiến vượt quỹ thời gian rảnh ở {capacity.get('overloaded_days_count', 0)} ngày. "
            "Bạn có thể giảm số buổi/tuần hoặc giảm số phút của các đầu việc ngày ở bảng dưới."
        )
    else:
        st.success(
            f"✓ Bản đề xuất khớp tốt với quỹ rảnh ({snap.get('free_hours_per_day', 3.0)} giờ/ngày) và độ ưu tiên Life Audit của bạn. "
            "Chưa có gì lưu vào DB cho tới khi bạn bấm Xác nhận ở cuối trang."
        )

    draft_dates = session_data.get("draft_dates") or {}
    try:
        def_start = date.fromisoformat(draft_dates["start_date"]) if draft_dates.get("start_date") else st.session_state.plan_start_date
        def_end = date.fromisoformat(draft_dates["deadline"]) if draft_dates.get("deadline") else st.session_state.plan_deadline_date
    except Exception:
        def_start = st.session_state.plan_start_date
        def_end = st.session_state.plan_deadline_date

    with st.container(border=True):
        st.markdown("#### 🌌 Mục tiêu lớn (Tiêu đề định hướng tổng thể)")
        if latest_draft.get("strategy_overview"):
            st.info(f"**Phương pháp & Chiến lược Chuyên gia:** {latest_draft['strategy_overview']}")

        r1, r2, r3, r4 = st.columns([2.2, 0.8, 1.0, 1.0])
        locked_user_title = (st.session_state.get("user_exact_goal_titles") or {}).get(current_sid, "").strip()
        default_big_title = locked_user_title or latest_draft.get("suggested_title", "")
        edited_title = r1.text_input(
            "Tên mục tiêu lớn (giữ nguyên theo tên bạn đặt)",
            value=default_big_title,
            key=f"ed_title_{current_sid}",
            help="AI không tự ý thay đổi tên mục tiêu lớn bạn đã nhập; bạn có thể tự chỉnh lại tại đây nếu muốn.",
        )
        edited_freq = r2.number_input(
            "Số buổi / tuần",
            min_value=1,
            max_value=7,
            value=int(latest_draft.get("frequency_per_week") or 4),
            key=f"ed_freq_{current_sid}",
        )
        edited_start = r3.date_input("Bắt đầu từ", value=def_start, key=f"ed_start_{current_sid}")
        edited_end = r4.date_input("Hạn hoàn thành", value=def_end, key=f"ed_end_{current_sid}")

        opt1, opt2 = st.columns([1.2, 1.4])
        edited_hard = opt1.checkbox(
            "📌 Ghim làm Hard Habit (luôn ưu tiên đầu ngày, không bị cắt khi bận)",
            value=bool(latest_draft.get("is_hard_habit", True)),
            key=f"ed_hard_{current_sid}",
        )
        edited_verify = opt2.segmented_control(
            "Chế độ xác thực minh chứng",
            options=["encouraged", "required", "auto"],
            default="encouraged",
            format_func=lambda k: {"encouraged": "Khuyến khích nộp", "required": "Bắt buộc nộp minh chứng", "auto": "Tự động"}[k],
            key=f"ed_ver_{current_sid}",
        ) or "encouraged"

    col_m_w, col_daily = st.columns([1.05, 1.15], gap="large")

    with col_m_w:
        with st.container(border=True):
            st.markdown("#### 🌙 Giai đoạn Tháng (Mốc lớn định hướng)")
            st.caption("Nhấp đúp vào ô bất kỳ để sửa nội dung, hoặc bấm dấu `+` ở cuối bảng để thêm giai đoạn.")
            m_rows = latest_draft.get("monthly_roadmap") or [
                {"month_index": 1, "title": "Tháng 1: Xây dựng nền tảng & nhịp kỷ luật", "focus_summary": "Nắm chắc kiến thức cốt lõi", "target_metric": "Hoàn thành 100% buổi tuần đầu"}
            ]
            df_months = pd.DataFrame(
                [
                    {
                        "Tháng": int(m.get("month_index", idx + 1)),
                        "Tiêu đề giai đoạn tháng": str(m.get("title", "")),
                        "Kết quả cần đạt cuối tháng": str(m.get("target_metric") or m.get("focus_summary", "")),
                    }
                    for idx, m in enumerate(m_rows)
                ]
            )
            edited_df_months = st.data_editor(
                df_months,
                num_rows="dynamic",
                width="stretch",
                hide_index=True,
                key=f"editor_months_{current_sid}",
            )

        with st.container(border=True):
            st.markdown("#### ☄️ Chia nhỏ theo Tuần (Cụ thể hóa từ Tháng)")
            w_rows = latest_draft.get("weekly_roadmap") or [
                {"week_index": 1, "month_index": 1, "title": "Tuần 1: Khởi động & chuẩn hóa phương pháp", "focus_actions": "Thực hiện đều đặn các đầu việc ngày"}
            ]
            df_weeks = pd.DataFrame(
                [
                    {
                        "Tuần": int(w.get("week_index", idx + 1)),
                        "Thuộc Tháng": int(w.get("month_index", (idx // 4) + 1)),
                        "Trọng tâm cụ thể của tuần": str(w.get("title", "")),
                    }
                    for idx, w in enumerate(w_rows)
                ]
            )
            edited_df_weeks = st.data_editor(
                df_weeks,
                num_rows="dynamic",
                width="stretch",
                hide_index=True,
                key=f"editor_weeks_{current_sid}",
            )

    with col_daily:
        with st.container(border=True):
            st.markdown("#### 🚀 Hành động chi tiết từng Ngày (Quan trọng nhất)")
            st.caption(
                "Đây chính là những đầu việc cụ thể sẽ xuất hiện trong danh sách **Hành động hôm nay** của bạn. "
                "Bạn có thể sửa tên việc, đổi phương pháp, chỉnh số phút hoặc thêm/xóa dòng tùy ý!"
            )
            d_rows = latest_draft.get("daily_sample_tasks") or [
                {"title": "Phiên thực hành trọng tâm theo lộ trình", "method_guide": "Deep Work tập trung cao", "estimated_minutes": 45, "is_hard_habit": True}
            ]
            df_daily = pd.DataFrame(
                [
                    {
                        "Đầu việc hành động cụ thể trong ngày": str(d.get("title", "")),
                        "Phương pháp / Cách làm": str(d.get("method_guide", "")),
                        "Phút": int(d.get("estimated_minutes") or 45),
                        "Ghim ưu tiên": bool(d.get("is_hard_habit", False)),
                    }
                    for d in d_rows
                ]
            )
            edited_df_daily = st.data_editor(
                df_daily,
                num_rows="dynamic",
                width="stretch",
                hide_index=True,
                key=f"editor_daily_{current_sid}",
            )
            st.caption("💬 *Mẹo: Nếu muốn AI tự viết lại toàn bộ bảng này theo ý khác, bạn chỉ cần nhắn yêu cầu vào ô chat phía trên!*")

    if st.button(
        "✅ Xác nhận Bản đề xuất & Phân rã thành Mục tiêu Tháng → Tuần → Lịch từng Ngày",
        type="primary",
        width="stretch",
        key=f"final_confirm_btn_{current_sid}",
    ):
        if edited_end <= edited_start:
            st.warning("Hạn hoàn thành phải sau ngày bắt đầu.")
        else:
            def _safe_int(val, default: int) -> int:
                try:
                    if val is None or pd.isna(val):
                        return default
                    return int(float(val))
                except (ValueError, TypeError):
                    return default

            def _safe_str(val) -> str:
                if val is None or pd.isna(val):
                    return ""
                return str(val).strip()

            clean_months = []
            for idx_m, row in edited_df_months.iterrows():
                t_m = _safe_str(row.get("Tiêu đề giai đoạn tháng"))
                if t_m:
                    m_metric = _safe_str(row.get("Kết quả cần đạt cuối tháng"))
                    clean_months.append(
                        {
                            "month_index": _safe_int(row.get("Tháng"), len(clean_months) + 1),
                            "title": t_m,
                            "focus_summary": m_metric,
                            "target_metric": m_metric,
                        }
                    )

            clean_weeks = []
            for idx_w, row in edited_df_weeks.iterrows():
                t_w = _safe_str(row.get("Trọng tâm cụ thể của tuần"))
                if t_w:
                    clean_weeks.append(
                        {
                            "week_index": _safe_int(row.get("Tuần"), len(clean_weeks) + 1),
                            "month_index": _safe_int(row.get("Thuộc Tháng"), 1),
                            "title": t_w,
                            "focus_actions": t_w,
                        }
                    )

            clean_daily = []
            for idx_d, row in edited_df_daily.iterrows():
                t_d = _safe_str(row.get("Đầu việc hành động cụ thể trong ngày"))
                if t_d:
                    raw_hard = row.get("Ghim ưu tiên", False)
                    clean_daily.append(
                        {
                            "day_offset": len(clean_daily),
                            "title": t_d,
                            "method_guide": _safe_str(row.get("Phương pháp / Cách làm")),
                            "estimated_minutes": max(10, _safe_int(row.get("Phút"), 45)),
                            "is_hard_habit": False if pd.isna(raw_hard) else bool(raw_hard),
                        }
                    )

            if not clean_daily:
                st.warning("Vui lòng giữ ít nhất 1 đầu việc hành động cụ thể trong ngày trước khi lưu.")
            else:
                confirmed_draft = dict(latest_draft)
                confirmed_draft["suggested_title"] = edited_title.strip() or latest_draft.get("suggested_title", "Mục tiêu cá nhân")
                confirmed_draft["frequency_per_week"] = int(edited_freq)
                confirmed_draft["is_hard_habit"] = bool(edited_hard)
                confirmed_draft["target_value"] = float(max(1, len(clean_months)) * 4 * int(edited_freq))
                confirmed_draft["unit"] = latest_draft.get("unit") or "phiên hoàn thành"
                confirmed_draft["monthly_roadmap"] = clean_months
                confirmed_draft["weekly_roadmap"] = clean_weeks
                confirmed_draft["daily_sample_tasks"] = clean_daily

                target_pid = active_pillar_id
                confirm_payload = {
                    "pillar_id": target_pid,
                    "start_date": edited_start.isoformat(),
                    "deadline": edited_end.isoformat(),
                    "verification_level": edited_verify,
                    "confirmed_draft": confirmed_draft,
                }
                with st.spinner("Đang phân rã lộ trình Tháng → Tuần → Lịch hành động từng ngày…"):
                    try:
                        saved = api.planner_confirm(confirm_payload)
                    except Exception as exc:
                        st.error(f"Lưu kế hoạch thất bại: {exc}")
                    else:
                        year_goal_id = (saved.get("plan_summary") or {}).get("year_goal_id")
                        if year_goal_id is not None:
                            try:
                                api.lock_goal(year_goal_id)
                            except Exception:
                                st.session_state.pending_lock_goal_id = year_goal_id
                        st.success(
                            "🎉 Đã lưu và phân rã thành công! Toàn bộ các mốc Tháng, Tuần và Hành động cụ thể hôm nay đã sẵn sàng."
                        )
                        st.page_link("pages/Goal_Hierarchy.py", label="Xem ngay Cây Mục tiêu 4 cấp & Hành động hôm nay", icon="🌌")
                        st.page_link("pages/Dashboard.py", label="Mở Dashboard thực thi trong ngày", icon="🚀")