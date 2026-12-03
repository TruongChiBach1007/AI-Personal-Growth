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

# ---------- CSS phong cách Claude thống nhất (không nhảy trang) ----------
st.markdown(
    """
    <style>
    .claude-top-badge {
        display: flex;
        justify-content: center;
        margin: 0.2rem 0 1.1rem;
    }
    .claude-pill {
        display: inline-flex;
        align-items: center;
        gap: 0.45rem;
        padding: 0.3rem 0.9rem;
        border-radius: 999px;
        background: rgba(21, 30, 61, 0.85);
        border: 1px solid rgba(148, 163, 224, 0.28);
        color: #c8d2f0;
        font-size: 0.78rem;
        font-weight: 600;
    }
    .claude-pill span.accent {
        color: #7dd3fc;
        font-weight: 700;
    }
    .claude-hero {
        text-align: center;
        max-width: 760px;
        margin: 0.35rem auto 1.25rem;
    }
    .claude-hero-title {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        gap: 0.7rem;
        flex-wrap: wrap;
        font-family: Georgia, 'Plus Jakarta Sans', 'Be Vietnam Pro', serif;
        font-size: clamp(1.55rem, 2.7vw, 2.2rem);
        font-weight: 600;
        color: #f8fafc;
        letter-spacing: -0.02em;
        line-height: 1.22;
        margin-bottom: 0.35rem;
    }
    .claude-starburst {
        color: #e07a5f;
        font-size: 1.75rem;
        line-height: 1;
        filter: drop-shadow(0 0 10px rgba(224, 122, 95, 0.45));
    }
    .claude-hero-sub {
        font-size: 0.88rem;
        color: #94a3b8;
    }
    /* Khung chat chính kiểu Claude */
    [data-testid="stVerticalBlockBorderWrapper"]:has(.claude-chat-shell) {
        background: rgba(16, 23, 47, 0.9) !important;
        border: 1px solid rgba(148, 163, 224, 0.26) !important;
        border-radius: 22px !important;
        box-shadow: 0 14px 36px rgba(3, 7, 24, 0.52) !important;
        padding: 1rem 1.25rem !important;
    }
    .claude-chat-shell { display: none; }
    .claude-mode-chip {
        display: inline-flex;
        align-items: center;
        gap: 0.35rem;
        padding: 0.2rem 0.65rem;
        border-radius: 999px;
        background: rgba(139, 92, 246, 0.16);
        border: 1px solid rgba(167, 139, 250, 0.35);
        color: #ddd6fe;
        font-size: 0.73rem;
        font-weight: 650;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------- Khởi tạo Session State ----------
st.session_state.setdefault("selected_pillar_id", None)
st.session_state.setdefault("has_picked_pillar", False)
st.session_state.setdefault("expert_sessions_by_pillar", {})
st.session_state.setdefault("expert_session_cache", {})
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


def ensure_active_session(pillar_id: int) -> dict:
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
    """Bảng khảo sát dự phòng nếu API (hoặc Mock API) chưa trả sẵn discovery_form."""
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


active_pillar_id: int = st.session_state.selected_pillar_id
active_persona = persona_map[active_pillar_id]
snap = active_persona.get("user_snapshot") or {}

sources = api.get_knowledge_sources(pillar_id=active_pillar_id)
session_data = ensure_active_session(active_pillar_id)
current_sid = session_data["session_id"]
messages = session_data.get("messages") or []

# ==============================================================================
# BỐ CỤC DUY NHẤT PHONG CÁCH CLAUDE (TRÁI: CHAT CLAUDE + KHẢO SÁT · PHẢI: TÀI LIỆU NOTEBOOK)
# ==============================================================================
col_claude, col_notebook = st.columns([2.05, 0.95], gap="large")

with col_claude:
    # Header kiểu Claude luôn cố định ở trên
    st.markdown(
        '<div class="claude-top-badge">'
        '<div class="claude-pill">AI Personal OS · <span class="accent">Chuyên gia & Planner</span></div>'
        '</div>'
        '<div class="claude-hero">'
        '  <div class="claude-hero-title">'
        '    <span class="claude-starburst">✹</span>'
        '    <span>Bạn muốn tạo mục tiêu trong lĩnh vực gì?</span>'
        '  </div>'
        '  <div class="claude-hero-sub">'
        '    Chọn 1 trong 4 trụ cột bên dưới để AI gửi khảo sát ngay, hoặc trò chuyện trực tiếp như trên Claude.'
        '  </div>'
        '</div>',
        unsafe_allow_html=True,
    )

    # Dải 4 nút trụ cột kiểu pill của Claude (giữ nguyên tại chỗ khi bấm chọn)
    four_pillars = personas[:4]
    p_cols = st.columns(len(four_pillars), gap="small")
    for col, p_item in zip(p_cols, four_pillars):
        pid = p_item["pillar_id"]
        is_selected = st.session_state.has_picked_pillar and (pid == active_pillar_id)
        with col:
            if st.button(
                f"{p_item['icon']} {p_item['pillar_name']}",
                key=f"claude_pick_{pid}",
                type="primary" if is_selected else "secondary",
                use_container_width=True,
                help=p_item.get("expert_title", ""),
            ):
                fresh = api.create_expert_session(pillar_id=pid)
                st.session_state.selected_pillar_id = pid
                st.session_state.has_picked_pillar = True
                st.session_state.expert_sessions_by_pillar[pid] = fresh["session_id"]
                st.session_state.expert_session_cache[fresh["session_id"]] = fresh
                st.session_state.pending_quick_message = (
                    f"Tôi muốn tạo mục tiêu trong lĩnh vực {p_item['pillar_name']}. "
                    "Hãy gửi bảng khảo sát để thiết kế lộ trình cho tôi."
                )
                st.rerun()

    st.markdown("<div style='height:0.55rem'></div>", unsafe_allow_html=True)

    # Khung hội thoại Claude thống nhất ngay bên dưới 4 nút trụ cột
    with st.container(border=True):
        st.markdown('<span class="claude-chat-shell"></span>', unsafe_allow_html=True)
        bar_l, bar_r = st.columns([2.5, 1], vertical_alignment="center")
        with bar_l:
            if st.session_state.has_picked_pillar:
                st.markdown(
                    f'<span class="claude-mode-chip">💬 {escape(active_persona["icon"])} {escape(active_persona["pillar_name"])} · {escape(active_persona.get("expert_title", ""))}</span>',
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    '<span class="claude-mode-chip">💬 Chat cùng AI Chuyên gia</span>',
                    unsafe_allow_html=True,
                )
        with bar_r:
            if st.button("➕ Cuộc trò chuyện mới", use_container_width=True, key=f"reset_chat_{active_pillar_id}"):
                fresh = api.create_expert_session(pillar_id=active_pillar_id)
                st.session_state.expert_sessions_by_pillar[active_pillar_id] = fresh["session_id"]
                st.session_state.expert_session_cache[fresh["session_id"]] = fresh
                st.session_state.has_picked_pillar = False
                st.rerun()

        # Chỉ hiển thị luồng hội thoại sau khi người dùng đã chọn lĩnh vực hoặc đã có tin nhắn trao đổi
        user_turns_cnt = len([m for m in messages if m.get("role") == "user"])
        if st.session_state.has_picked_pillar or user_turns_cnt > 0:
            chat_stream = st.container(height=390, border=False)
            with chat_stream:
                for msg in messages:
                    is_user = msg.get("role") == "user"
                    avatar_icon = "👨‍🚀" if is_user else active_persona.get("icon", "✨")
                    with st.chat_message(msg.get("role", "assistant"), avatar=avatar_icon):
                        st.markdown(msg.get("content", ""))
                        citations = msg.get("citations") or []
                        if citations and not is_user:
                            cite_html = "".join(
                                f'<div class="citation-box">'
                                f'<b>📖 Nguồn: {escape(str(c.get("source_title", "")))}</b> · <i>{escape(str(c.get("locator", "")))}</i><br/>'
                                f'<span>“{escape(str(c.get("snippet", "")))}”</span></div>'
                                for c in citations[:3]
                            )
                            st.markdown(cite_html, unsafe_allow_html=True)

            latest_assistant = next((m for m in reversed(messages) if m.get("role") == "assistant"), {})
            discovery_form = latest_assistant.get("discovery_form") or []
            if not discovery_form and user_turns_cnt >= 1 and not session_data.get("latest_draft"):
                discovery_form = _fallback_survey_for_pillar(active_persona["pillar_name"])

            # Bảng khảo sát hiện ngay trong cùng luồng chat Claude
            if discovery_form and not session_data.get("latest_draft"):
                with st.container(border=True):
                    st.markdown("#### 📋 Khảo sát nhanh để AI thiết kế lộ trình sát nhất cho bạn")
                    st.caption("Chọn gợi ý phù hợp hoặc nhập chi tiết của bạn, rồi bấm gửi để AI tạo bản đề xuất.")
                    with st.form(f"discovery_survey_form_{current_sid}_{len(messages)}"):
                        compiled_pairs = []
                        for q_idx, q_item in enumerate(discovery_form):
                            q_text = q_item.get("question", f"Câu hỏi {q_idx + 1}")
                            opts = q_item.get("suggested_options") or []
                            st.markdown(f"**{q_text}**")
                            picked_opt = ""
                            if opts:
                                choice_list = opts + ["✍️ Tự nhập chi tiết bên dưới"]
                                picked_opt = st.radio(
                                    q_text,
                                    options=choice_list,
                                    index=0,
                                    label_visibility="collapsed",
                                    key=f"disc_opt_{current_sid}_{len(messages)}_{q_idx}",
                                )
                            custom_detail = st.text_input(
                                "Chi tiết cụ thể của bạn (tùy chọn bổ sung)",
                                placeholder=q_item.get("placeholder", "Nhập thêm con số/môn học/lịch trình cụ thể nếu muốn..."),
                                key=f"disc_txt_{current_sid}_{len(messages)}_{q_idx}",
                            )
                            compiled_pairs.append((q_text, picked_opt, custom_detail))

                        extra_wish = st.text_input(
                            "Yêu cầu riêng thêm cho AI (không bắt buộc)",
                            placeholder="VD: Muốn học theo Pomodoro, ưu tiên buổi tối, không xếp lịch tối Thứ 6...",
                        )
                        submit_discovery = st.form_submit_button(
                            "🚀 Gửi khảo sát & Tạo Bản đề xuất Kế hoạch chi tiết",
                            type="primary",
                            width="stretch",
                        )

                    if submit_discovery:
                        lines = ["Thông tin hiện tại của mình cho mục tiêu này:"]
                        for q_text, p_opt, c_det in compiled_pairs:
                            clean_det = c_det.strip()
                            clean_opt = "" if "Tự nhập" in p_opt else p_opt.strip()
                            ans_val = f"{clean_opt} ({clean_det})" if (clean_opt and clean_det) else (clean_det or clean_opt or "Theo gợi ý tối ưu của chuyên gia")
                            lines.append(f"- {q_text} -> {ans_val}")
                        if extra_wish.strip():
                            lines.append(f"- Yêu cầu thêm: {extra_wish.strip()}")
                        st.session_state.pending_quick_message = "\n".join(lines)
                        st.session_state.force_plan_next = True
                        st.rerun()

        # Ô chat giống Claude nằm cố định ở đáy khung
        typed_msg = st.chat_input(
            "Tôi có thể giúp gì cho mục tiêu của bạn hôm nay?",
            key=f"claude_like_input_{active_pillar_id}",
            submit_mode="disable",
        )

        if user_turns_cnt > 0 and not session_data.get("latest_draft"):
            if st.button("✨ Lên Bản đề xuất Kế hoạch chi tiết ngay", type="primary", width="stretch"):
                st.session_state.pending_quick_message = "Hãy tổng hợp thành Bản đề xuất Kế hoạch cá nhân hóa chi tiết từng Tháng → Tuần → Ngày cho mình xem trước nhé!"
                st.session_state.force_plan_next = True
                st.rerun()

# === CỘT PHẢI: TÀI LIỆU NOTEBOOK & KHUNG THỜI GIAN MẶC ĐỊNH (LUÔN HIỂN THỊ CỐ ĐỊNH) ===
with col_notebook:
    with st.container(border=True):
        active_src_cnt = len([s for s in sources if s.get("is_active")])
        st.markdown(f"### 📚 Tài liệu Notebook ({active_src_cnt}/{len(sources)})")
        st.caption("Gắn link YouTube, PDF, DOCX hoặc bài viết để AI cá nhân hóa sát nội dung tài liệu.")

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
                if st.button(f"📥 Phân tích '{up_doc.name[:22]}'", type="primary", width="stretch"):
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
                n_body = st.text_area("Nội dung", height=85, placeholder="Dán đề cương, giáo án hoặc điều kiện học bổng...")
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
            sc1, sc2, sc3 = st.columns([0.16, 0.68, 0.16], vertical_alignment="center")
            chk = sc1.checkbox("Bật", value=bool(src.get("is_active", True)), key=f"chk_s_{sid_src}", label_visibility="collapsed")
            if chk != bool(src.get("is_active", True)):
                api.toggle_knowledge_source(sid_src, chk)
                st.rerun()
            sc2.markdown(
                f'<span class="source-type-pill">{escape(str(src.get("source_type", "DOC")).upper())}</span>'
                f'<span style="font-size:.82rem;font-weight:700">{escape(str(src.get("title", ""))[:42])}</span>',
                unsafe_allow_html=True,
            )
            if sc3.button("✕", key=f"del_s_{sid_src}"):
                api.delete_knowledge_source(sid_src)
                st.rerun()

    with st.container(border=True):
        st.markdown("### ⚙️ Khung thời gian mặc định")
        st.session_state.plan_start_date = st.date_input("Ngày bắt đầu", value=st.session_state.plan_start_date)
        st.session_state.plan_deadline_date = st.date_input("Hạn hoàn thành", value=st.session_state.plan_deadline_date)
        st.session_state.plan_is_hard_habit = st.checkbox(
            "📌 Ưu tiên ghim làm Hard Habit",
            value=bool(st.session_state.plan_is_hard_habit or snap.get("audit_priority") == "focus"),
        )

# ---------- Xử lý gửi tin nhắn vào Boxchat ----------
outgoing_text = typed_msg or st.session_state.pending_quick_message
if outgoing_text:
    force_flag = bool(st.session_state.force_plan_next)
    st.session_state.pending_quick_message = None
    st.session_state.force_plan_next = False
    st.session_state.has_picked_pillar = True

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
    with st.spinner(f"{active_persona['icon']} Chuyên gia đang phân tích và chuẩn bị khảo sát/đề xuất…"):
        try:
            turn_res = api.send_expert_chat(chat_payload)
        except Exception as exc:
            st.error(f"Chuyên gia AI chưa phản hồi được: {exc}")
        else:
            refreshed = api.get_expert_session_detail(turn_res["session_id"])
            st.session_state.expert_sessions_by_pillar[active_pillar_id] = turn_res["session_id"]
            st.session_state.expert_session_cache[turn_res["session_id"]] = refreshed
            st.rerun()

# ==========================================================
# BƯỚC 3: BẢN ĐỀ XUẤT CÁ NHÂN HÓA TRỰC QUAN
# ==========================================================
latest_draft = session_data.get("latest_draft")
if latest_draft:
    st.markdown("---")
    st.markdown(
        '<div class="survey-step">2 · Bản đề xuất cá nhân hóa (Chưa lưu — Bạn tự do thêm/bớt/sửa trước khi xác nhận)</div>',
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
        edited_title = r1.text_input(
            "Tên mục tiêu tổng thể",
            value=latest_draft.get("suggested_title", ""),
            key=f"ed_title_{current_sid}",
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
            clean_months = []
            for idx_m, row in edited_df_months.iterrows():
                t_m = str(row.get("Tiêu đề giai đoạn tháng") or "").strip()
                if t_m:
                    clean_months.append(
                        {
                            "month_index": int(row.get("Tháng") or (len(clean_months) + 1)),
                            "title": t_m,
                            "focus_summary": str(row.get("Kết quả cần đạt cuối tháng") or "").strip(),
                            "target_metric": str(row.get("Kết quả cần đạt cuối tháng") or "").strip(),
                        }
                    )

            clean_weeks = []
            for idx_w, row in edited_df_weeks.iterrows():
                t_w = str(row.get("Trọng tâm cụ thể của tuần") or "").strip()
                if t_w:
                    clean_weeks.append(
                        {
                            "week_index": int(row.get("Tuần") or (len(clean_weeks) + 1)),
                            "month_index": int(row.get("Thuộc Tháng") or 1),
                            "title": t_w,
                            "focus_actions": t_w,
                        }
                    )

            clean_daily = []
            for idx_d, row in edited_df_daily.iterrows():
                t_d = str(row.get("Đầu việc hành động cụ thể trong ngày") or "").strip()
                if t_d:
                    clean_daily.append(
                        {
                            "day_offset": len(clean_daily),
                            "title": t_d,
                            "method_guide": str(row.get("Phương pháp / Cách làm") or "").strip(),
                            "estimated_minutes": max(10, int(row.get("Phút") or 45)),
                            "is_hard_habit": bool(row.get("Ghim ưu tiên", False)),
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

                confirm_payload = {
                    "pillar_id": active_pillar_id,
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