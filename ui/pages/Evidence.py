import streamlit as st

st.set_page_config(
    page_title="Minh chứng · AI Personal OS",
    page_icon="📎",
    layout="wide",
    initial_sidebar_state="expanded",
)

from ui import page_heading, require_login, setup_page

setup_page()
page_heading(
    "EVIDENCE",
    "Gửi minh chứng cho nhiệm vụ",
    "Tải ảnh chụp (trang sách, buổi tập, màn hình kết quả). AI đọc nội dung và đánh giá mức độ tin cậy. "
    "Nếu chưa đủ, bạn có thể bổ sung giải thích.",
)

if not require_login():
    st.stop()

api = st.session_state.api_client
st.session_state.setdefault("last_evidence", None)

try:
    tasks = api.get_today_tasks()
except Exception as exc:
    st.error(f"Không tải được nhiệm vụ: {exc}")
    st.stop()

if not tasks:
    with st.container(border=True):
        st.markdown("### Hôm nay chưa có nhiệm vụ")
        st.write("Khi có nhiệm vụ, bạn có thể gửi minh chứng tại đây.")
    st.stop()

# Show tasks that need evidence first, then the rest.
tasks_sorted = sorted(tasks, key=lambda t: (not t.get("evidence_required"), t.get("title", "")))
task_labels = {
    t["id"]: f"{t.get('title', 'Nhiệm vụ')}" + ("  · cần minh chứng" if t.get("evidence_required") else "")
    for t in tasks_sorted
}

# ---------- Upload ----------
with st.container(border=True):
    st.markdown("### 1 · Tải minh chứng")
    task_id = st.selectbox(
        "Nhiệm vụ",
        options=list(task_labels.keys()),
        format_func=lambda k: task_labels[k],
    )
    file = st.file_uploader(
        "Ảnh minh chứng",
        type=["png", "jpg", "jpeg", "webp"],
        help="Tối đa 10 MB. Ảnh mờ hoặc không liên quan có thể được yêu cầu bổ sung.",
    )
    if st.button("Gửi minh chứng", type="primary", disabled=file is None):
        with st.spinner("AI đang đọc minh chứng…"):
            try:
                st.session_state.last_evidence = {
                    "task_id": task_id,
                    "task_title": task_labels[task_id],
                    **api.upload_evidence(task_id, file),
                }
            except Exception as exc:
                st.session_state.last_evidence = None
                st.error(f"Không gửi được minh chứng: {exc}")

# ---------- Result ----------
ev = st.session_state.last_evidence
if ev:
    status = ev.get("status", "pending")
    confidence = float(ev.get("confidence") or 0.0)
    # Status values come from backend decide_evidence_status():
    # accepted (>=0.8, relevant, clear) | needs_confirmation (0.5-0.8) | needs_supplement (<0.5 or blurry/irrelevant)
    status_text = {
        "accepted": ("✓ Đã chấp nhận minh chứng", st.success),
        "needs_confirmation": ("◷ Chờ bạn xác nhận", st.info),
        "needs_supplement": ("⚠ Cần bổ sung thêm", st.warning),
    }.get(status, (f"Trạng thái: {status}", st.info))

    with st.container(border=True):
        st.markdown(f"### 2 · Kết quả AI — {ev.get('task_title', '')}")
        label, renderer = status_text
        renderer(label)
        st.progress(min(max(confidence, 0.0), 1.0), text=f"Độ tin cậy: {confidence:.0%}")
        if ev.get("ai_extracted"):
            st.markdown("**Dữ liệu AI đọc được**")
            st.write(ev["ai_extracted"])
        if ev.get("message"):
            st.caption(ev["message"])

    evidence_id = ev.get("evidence_id")
    needs_action = status in ("needs_confirmation", "needs_supplement")
    if needs_action and evidence_id:
        with st.container(border=True):
            st.markdown("### 3 · Bổ sung hoặc khiếu nại")
            st.caption(
                "Nếu AI đọc sai hoặc ảnh chưa đủ rõ, hãy giải thích thêm. "
                "Bạn cũng có thể nhập giá trị hoàn thành thực tế."
            )
            with st.form("evidence_appeal_form"):
                note = st.text_area(
                    "Giải thích",
                    placeholder="Ví dụ: Ảnh chụp trang 120–135 của cuốn Clean Code, ảnh gốc bị mờ do đèn.",
                    height=100,
                )
                override = st.number_input(
                    "Giá trị hoàn thành thực tế (tùy chọn, 0 = giữ nguyên)",
                    min_value=0.0, value=0.0, step=1.0,
                )
                submitted = st.form_submit_button("Gửi bổ sung", type="primary")
            if submitted:
                if len(note.strip()) < 5:
                    st.warning("Giải thích cần ít nhất 5 ký tự.")
                else:
                    try:
                        res = api.appeal_evidence(
                            evidence_id, note.strip(), override if override > 0 else None
                        )
                    except Exception as exc:
                        st.error(f"Không gửi được bổ sung: {exc}")
                    else:
                        st.session_state.last_evidence = {**ev, "status": res.get("status", ev["status"]),
                                                          "message": res.get("message", "Đã ghi nhận bổ sung.")}
                        st.rerun()