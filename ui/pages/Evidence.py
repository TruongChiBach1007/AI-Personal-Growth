import streamlit as st

st.set_page_config(
    page_title="Xác thực Minh chứng · AI Personal OS",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded",
)

from ui import page_heading, require_login, setup_page

setup_page()
page_heading(
    "AI MULTIMODAL EVIDENCE VERIFICATION",
    "Gửi & Xác thực Minh chứng bằng AI",
    "Hỗ trợ 3 hình thức xác thực thực tế: (1) Ảnh chụp kết quả qua AI Vision, (2) Link bài làm / GitHub / Google Docs, "
    "hoặc (3) Nhật ký thu hoạch Active Recall. Hệ thống chống nộp trùng ảnh bằng mã băm SHA-256.",
)

if not require_login():
    st.stop()

api = st.session_state.api_client
st.session_state.setdefault("last_evidence", None)

try:
    tasks = api.get_today_tasks()
except Exception as exc:
    st.error(f"Không tải được nhiệm vụ hôm nay: {exc}")
    st.stop()

if not tasks:
    with st.container(border=True):
        st.markdown("### Hôm nay chưa có nhiệm vụ cần xác thực")
        st.write("Hãy tạo lộ trình mới tại mục **🛸 AI Chuyên gia & Planner** để bắt đầu.")
        st.page_link("pages/AI_Planner.py", label="Mở AI Chuyên gia & Planner", icon="🛸")
    st.stop()

tasks_sorted = sorted(tasks, key=lambda t: (not t.get("evidence_required"), t.get("title", "")))
task_labels = {
    t["id"]: f"{t.get('title', 'Nhiệm vụ')}" + (" · 📌 bắt buộc minh chứng" if t.get("evidence_required") else "")
    for t in tasks_sorted
}

with st.container(border=True):
    st.markdown("### 1 · Chọn nhiệm vụ & Hình thức minh chứng")
    task_id = st.selectbox(
        "Nhiệm vụ cần xác thực hôm nay",
        options=list(task_labels.keys()),
        format_func=lambda k: task_labels[k],
    )

    ev_type = st.segmented_control(
        "Hình thức nộp minh chứng phù hợp nhất với đầu việc này",
        options=["image", "link", "note"],
        default="image",
        format_func=lambda t: {
            "image": "📷 Ảnh chụp kết quả (AI Vision đọc ảnh)",
            "link": "🔗 Đường dẫn bài làm (GitHub / Google Docs / Notion)",
            "note": "📝 Nhật ký thu hoạch (Tóm tắt Active Recall nội dung vừa làm)",
        }[t],
    ) or "image"

    uploaded_file = None
    text_or_url = ""

    if ev_type == "image":
        st.caption(
            "💡 *Ví dụ ảnh hợp lệ:* Ảnh chụp vở ghi chép/giải bài tập, ảnh màn hình điểm thi thử/Anki, "
            "ảnh đồng hồ chạy bộ Strava/phòng Gym, ảnh màn hình code chạy thành công."
        )
        uploaded_file = st.file_uploader(
            "Tải lên ảnh chụp minh chứng (JPG, PNG, WEBP)",
            type=["png", "jpg", "jpeg", "webp"],
        )
        if uploaded_file is not None:
            st.image(uploaded_file, alt="Ảnh minh chứng tải lên", width=360)
    elif ev_type == "link":
        text_or_url = st.text_input(
            "Dán liên kết minh chứng công việc đã hoàn thành",
            placeholder="VD: https://github.com/username/repo/commit/... hoặc link Google Docs bài tập lớn",
        )
    else:
        text_or_url = st.text_area(
            "Viết ngắn gọn 3 ý chính bạn vừa học/thực hiện được trong buổi hôm nay",
            height=110,
            placeholder="VD: Đã nắm vững thuật toán Dijkstra, tự code lại bằng C++ không nhìn tài liệu và giải xong 4 bài trên LeetCode...",
        )

    can_submit = (uploaded_file is not None) if ev_type == "image" else (len(text_or_url.strip()) >= 10)
    if st.button("🔍 Gửi AI Kiểm tra & Xác thực Hoàn thành", type="primary", disabled=not can_submit, width="stretch"):
        with st.spinner("AI đang phân tích minh chứng và đối chiếu với nhiệm vụ…"):
            try:
                res = api.upload_evidence(
                    task_id=task_id,
                    file=uploaded_file,
                    evidence_type=ev_type,
                    text_or_url=text_or_url.strip() or None,
                )
                st.session_state.last_evidence = {
                    "task_id": task_id,
                    "task_title": task_labels[task_id],
                    **res,
                }
            except Exception as exc:
                st.session_state.last_evidence = None
                st.error(f"Không gửi được minh chứng: {exc}")

ev = st.session_state.last_evidence
if ev:
    status = ev.get("status", "pending")
    confidence = float(ev.get("confidence") or 0.0)
    status_text = {
        "accepted": ("✓ Đã chấp nhận minh chứng — Nhiệm vụ đã được tự động tính Hoàn thành!", st.success),
        "needs_confirmation": ("◷ AI cần bạn xác nhận thêm chi tiết", st.info),
        "needs_supplement": ("⚠ Minh chứng chưa rõ hoặc chưa khớp — Vui lòng bổ sung", st.warning),
    }.get(status, (f"Trạng thái: {status}", st.info))

    with st.container(border=True):
        st.markdown(f"### 2 · Kết quả đánh giá của AI — {ev.get('task_title', '')}")
        label, renderer = status_text
        renderer(label)
        st.progress(min(max(confidence, 0.0), 1.0), text=f"Độ tin cậy AI chấm: {confidence:.0%}")
        if ev.get("reasoning"):
            st.markdown(f"**Nhận xét của AI:** {ev['reasoning']}")
        if ev.get("ai_extracted"):
            with st.expander("Xem chi tiết dữ liệu AI trích xuất được", expanded=True):
                st.json(ev["ai_extracted"]) if isinstance(ev["ai_extracted"], dict) else st.write(ev["ai_extracted"])

    evidence_id = ev.get("evidence_id")
    if status in ("needs_confirmation", "needs_supplement") and evidence_id:
        with st.container(border=True):
            st.markdown("### 3 · Giải trình / Bổ sung ngữ cảnh cho AI")
            with st.form("evidence_appeal_form"):
                note = st.text_area(
                    "Giải thích thêm về bằng chứng của bạn",
                    placeholder="VD: Đây là trang vở nháp mình giải 5 bài tích phân, góc chụp hơi thiếu sáng...",
                    height=90,
                )
                override = st.number_input(
                    "Giá trị hoàn thành thực tế (0 = giữ theo mặc định nhiệm vụ)",
                    min_value=0.0,
                    value=0.0,
                    step=1.0,
                )
                submitted = st.form_submit_button("Xác nhận bổ sung & Hoàn thành nhiệm vụ", type="primary")
            if submitted:
                if len(note.strip()) < 5:
                    st.warning("Vui lòng nhập giải thích tối thiểu 5 ký tự.")
                else:
                    try:
                        res_ap = api.appeal_evidence(evidence_id, note.strip(), override if override > 0 else None)
                    except Exception as exc:
                        st.error(f"Lỗi gửi bổ sung: {exc}")
                    else:
                        st.session_state.last_evidence = {
                            **ev,
                            "status": res_ap.get("status", "accepted"),
                            "reasoning": "Đã được duyệt sau khi bạn bổ sung giải trình.",
                        }
                        st.rerun()
