from datetime import date, timedelta
from html import escape

import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="AI Chuyên gia & Planner · AI Personal OS",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

from ui import page_heading, require_login, setup_page

setup_page()
page_heading(
    "AI EXPERT COACH & PERSONALIZED PLANNER",
    "Trò chuyện cùng Chuyên gia & Lập lộ trình chi tiết từng ngày",
    "Chọn một trụ cột để trò chuyện tự nhiên như trên Gemini. AI sẽ hiển thị bảng câu hỏi thăm dò sát với mục tiêu của bạn, "
    "đề xuất chiến lược học/tập cụ thể và chia nhỏ từ Cột mốc Tháng → Tuần → Hành động từng Ngày để bạn tinh chỉnh trước khi lưu.",
)

if not require_login():
    st.stop()

api = st.session_state.api_client

# ---------- Khởi tạo Session State ----------
st.session_state.setdefault("selected_pillar_id", None)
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

# ---------- Tải danh sách Chuyên gia 4 trụ cột & Trọng số Life Audit ----------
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
    # Mặc định chọn trụ cột đang được người dùng đặt làm Trọng tâm (focus) trong Life Audit!
    focus_candidate = next(
        (p["pillar_id"] for p in personas if (p.get("user_snapshot") or {}).get("audit_priority") == "focus"),
        personas[0]["pillar_id"],
    )
    st.session_state.selected_pillar_id = focus_candidate

# ---------- 1. Thanh chọn Trụ cột kèm Nhãn ưu tiên Life Audit ----------
st.markdown('<div class="survey-step" style="margin-bottom:.4rem">1 · Chọn trụ cột tư vấn (tự động gắn trọng số ưu tiên từ Life Audit)</div>', unsafe_allow_html=True)
cols_per_row = min(4, len(personas))
for row_start in range(0, len(personas), cols_per_row):
    row_items = personas[row_start : row_start + cols_per_row]
    p_cols = st.columns(len(row_items), gap="small")
    for col, p_item in zip(p_cols, row_items):
        pid = p_item["pillar_id"]
        p_snap = p_item.get("user_snapshot") or {}
        prio_tag = "🔥" if p_snap.get("audit_priority") == "focus" else ("🌱" if p_snap.get("audit_priority") == "develop" else "🛡️")
        rec_m = p_snap.get("recommended_pillar_daily_minutes", 45)
        src_cnt = p_item.get("active_sources_count", 0)
        src_txt = f" · 📎{src_cnt}" if src_cnt else ""
        btn_label = f"{p_item['icon']} {p_item['pillar_name']} ({prio_tag} ~{rec_m}p){src_txt}"
        with col:
            if st.button(
                btn_label,
                key=f"pick_pillar_{pid}",
                type="primary" if pid == st.session_state.selected_pillar_id else "secondary",
                width="stretch",
                help=f"{p_item['expert_title']} · Ngân sách gợi ý: ~{rec_m} phút/ngày",
            ):
                if st.session_state.selected_pillar_id != pid:
                    st.session_state.selected_pillar_id = pid
                    st.rerun()

active_pillar_id: int = st.session_state.selected_pillar_id
active_persona = persona_map[active_pillar_id]
snap = active_persona.get("user_snapshot") or {}

# ---------- Banner Chuyên gia & Ngân sách thời gian cá nhân hóa ----------
rest_str = ", ".join(snap.get("rest_days_labels") or ["Chủ nhật"])
prio_label = snap.get("audit_priority_label", "🌱 Phát triển đều")
rec_minutes = snap.get("recommended_pillar_daily_minutes", 45)

chips_html = [
    f'<span class="ctx-chip">{escape(str(prio_label))} · <b>~{rec_minutes} phút/ngày</b></span>',
    f'<span class="ctx-chip">⏱ Tổng quỹ rảnh: <b>{snap.get("free_hours_per_day", 3.0)}h/ngày</b> (nghỉ {escape(rest_str)})</span>',
]
if snap.get("occupation") and snap.get("occupation") != "Chưa khai báo":
    chips_html.append(f'<span class="ctx-chip">👤 {escape(str(snap["occupation"]))}</span>')

st.markdown(
    f'<div class="expert-banner">'
    f'  <div style="display:flex;gap:1rem;align-items:flex-start">'
    f'    <div class="expert-avatar" style="background:{escape(active_persona.get("accent_bg", "#f0edff"))}">'
    f'      {escape(active_persona.get("icon", "✨"))}'
    f'    </div>'
    f'    <div>'
    f'      <div class="expert-badge">{escape(active_persona.get("expert_role_badge", "AI Domain Expert"))}</div>'
    f'      <div class="expert-title">{escape(active_persona.get("expert_title", ""))}</div>'
    f'      <div class="expert-tagline">{escape(active_persona.get("tagline", ""))}</div>'
    f'      <div class="ctx-chip-row">{"".join(chips_html)}</div>'
    f'    </div>'
    f'  </div>'
    f'</div>',
    unsafe_allow_html=True,
)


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


sources = api.get_knowledge_sources(pillar_id=active_pillar_id)
session_data = ensure_active_session(active_pillar_id)
current_sid = session_data["session_id"]
messages = session_data.get("messages") or []

# ==========================================================
# BỐ CỤC CHÍNH: TRÁI RỘNG RÃI (CHAT KIỂU GEMINI + BẢNG THĂM DÒ) · PHẢI (NOTEBOOKLM & CÀI ĐẶT)
# ==========================================================
col_main_chat, col_side_tools = st.columns([2.05, 0.95], gap="large")

with col_main_chat:
    with st.container(border=True):
        top_c1, top_c2 = st.columns([2.2, 1], vertical_alignment="center")
        with top_c1:
            st.markdown(f"### {active_persona['icon']} Không gian trao đổi cùng Chuyên gia")
        with top_c2:
            if st.button("➕ Cuộc tư vấn mới", width="stretch", key=f"reset_chat_{active_pillar_id}"):
                fresh = api.create_expert_session(pillar_id=active_pillar_id)
                st.session_state.expert_sessions_by_pillar[active_pillar_id] = fresh["session_id"]
                st.session_state.expert_session_cache[fresh["session_id"]] = fresh
                st.rerun()

        # Luồng tin nhắn tự nhiên như ứng dụng Gemini
        chat_stream = st.container(height=460, border=False)
        with chat_stream:
            for msg in messages:
                is_user = msg.get("role") == "user"
                avatar_icon = "🧑" if is_user else active_persona.get("icon", "🧠")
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
        user_turns_cnt = len([m for m in messages if m.get("role") == "user"])

        # ---------- BẢNG CÂU HỎI THĂM DÒ TƯƠNG TÁC (HIỆN LÊN NGAY SAU KHI ĐẶT MỤC TIÊU) ----------
        if discovery_form and not session_data.get("latest_draft"):
            with st.container(border=True):
                st.markdown("#### 📋 Bảng thông tin thăm dò để AI thiết kế lộ trình sát nhất cho bạn")
                st.caption("Chọn nhanh gợi ý phù hợp hoặc điền cụ thể trường hợp của bạn, sau đó bấm nút gửi bên dưới.")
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
                        "🚀 Gửi thông tin & Tạo Bản đề xuất Kế hoạch chi tiết",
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

        # Gợi ý mở đầu / tinh chỉnh nhanh bằng 1 cú nhấp
        quick_suggestions = (
            active_persona.get("starter_prompts", [])
            if user_turns_cnt == 0
            else (latest_assistant.get("quick_replies") or [])
        )
        if quick_suggestions and not discovery_form:
            st.caption("💡 Gợi ý nhanh (bấm để gửi hoặc nhập tự do vào ô chat bên dưới):")
            s_cols = st.columns(min(2, len(quick_suggestions)))
            for s_idx, s_txt in enumerate(quick_suggestions[:4]):
                with s_cols[s_idx % len(s_cols)]:
                    if st.button(s_txt, key=f"sug_btn_{current_sid}_{len(messages)}_{s_idx}", width="stretch"):
                        st.session_state.pending_quick_message = s_txt
                        st.rerun()

        # Ô nhập tin nhắn tự nhiên như Gemini Web
        typed_msg = st.chat_input(
            "Nhập mục tiêu bạn muốn đạt (VD: Đạt học bổng KKHT kỳ 2...) hoặc nhắn chỉnh sửa kế hoạch...",
            key=f"gemini_like_input_{active_pillar_id}",
            submit_mode="disable",
        )

        if user_turns_cnt > 0 and not discovery_form and not session_data.get("latest_draft"):
            if st.button("✨ Lên Bản đề xuất Kế hoạch chi tiết ngay", type="primary", width="stretch"):
                st.session_state.pending_quick_message = "Hãy tổng hợp thành Bản đề xuất Kế hoạch cá nhân hóa chi tiết từng Tháng → Tuần → Ngày cho mình xem trước nhé!"
                st.session_state.force_plan_next = True
                st.rerun()

# === CỘT PHẢI: TÀI LIỆU NOTEBOOKLM & CÀI ĐẶT KHUNG THỜI GIAN ===
with col_side_tools:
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
                                api.add_knowledge_link({"pillar_id": active_pillar_id, "source_type": stype, "url_or_title": link_url.strip(), "raw_text": link_note.strip() or None})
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
                        api.add_knowledge_link({"pillar_id": active_pillar_id, "source_type": "text", "url_or_title": n_title.strip(), "raw_text": n_body.strip()})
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
    with st.spinner(f"{active_persona['icon']} Chuyên gia đang phân tích và cá nhân hóa đề xuất cho bạn…"):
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
# BƯỚC 3: BẢN ĐỀ XUẤT CÁ NHÂN HÓA TRỰC QUAN (CHƯA LƯU — CHỈNH SỬA THÊM/BỚT TRƯỚC KHI XÁC NHẬN)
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

    # 1. Thông tin định hướng lớn (Root Goal)
    with st.container(border=True):
        st.markdown("#### 🎯 Mục tiêu lớn (Tiêu đề định hướng tổng thể)")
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

    # 2. Chỉnh sửa trực tiếp lộ trình phân cấp: Tháng -> Tuần -> Hành động từng Ngày
    col_m_w, col_daily = st.columns([1.05, 1.15], gap="large")

    with col_m_w:
        with st.container(border=True):
            st.markdown("#### 🗓️ Giai đoạn Tháng (Mốc lớn định hướng)")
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
            st.markdown("#### 📅 Chia nhỏ theo Tuần (Cụ thể hóa từ Tháng)")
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
            st.markdown("#### ☀️ Hành động chi tiết từng Ngày (Quan trọng nhất)")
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

    # 3. Nút Xác nhận & Phân rã vào DB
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
                        st.page_link("pages/Goal_Hierarchy.py", label="Xem ngay Cây Mục tiêu 4 cấp & Hành động hôm nay", icon="🎯")
                        st.page_link("pages/Dashboard.py", label="Mở Dashboard thực thi trong ngày", icon="📊")
