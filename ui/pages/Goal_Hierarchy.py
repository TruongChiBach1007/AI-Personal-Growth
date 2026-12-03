from html import escape

import streamlit as st

st.set_page_config(
    page_title="Mục tiêu 4 cấp · AI Personal OS",
    page_icon="🌌",
    layout="wide",
    initial_sidebar_state="expanded",
)

from ui import page_heading, require_login, setup_page

setup_page()
page_heading(
    "GOAL ARCHITECTURE",
    "Cây mục tiêu 4 cấp (Định hướng lớn → Tháng → Tuần → Hành động ngày)",
    "Mốc thời gian lớn giữ vai trò tiêu đề định hướng; càng đi xuống Tháng, Tuần và Ngày thì đầu việc càng cụ thể để bắt tay làm ngay.",
)

if not require_login():
    st.stop()

api = st.session_state.api_client

try:
    data = api.get_goal_hierarchy_data()
except Exception as exc:
    st.error(f"Không thể tải dữ liệu mục tiêu: {exc}")
    st.stop()

year_goals = data.get("year_goals", [])
month_tasks = data.get("month_tasks", [])
week_tasks = data.get("week_tasks", [])
day_tasks = data.get("day_tasks", [])
raw_trees = data.get("raw_trees") or []

avg_year = sum(float(item.get("progress", 0)) for item in year_goals) / len(year_goals) if year_goals else 0
avg_month = sum(float(item.get("progress", 0)) for item in month_tasks) / len(month_tasks) if month_tasks else 0
avg_week = sum(float(item.get("progress", 0)) for item in week_tasks) / len(week_tasks) if week_tasks else 0
day_done_initial = sum(1 for item in day_tasks if item.get("completed"))
day_rate = day_done_initial / len(day_tasks) if day_tasks else 0

levels = st.columns(4, gap="medium")
level_data = [
    ("01 · MỤC TIÊU ĐỊNH HƯỚNG", f"{avg_year:.0%}", f"{len(year_goals)} mục tiêu gốc", "#1e1640", "#a78bfa"),
    ("02 · GIAI ĐOẠN THÁNG", f"{avg_month:.0%}", f"{len(month_tasks)} chặng tháng", "#12244a", "#38bdf8"),
    ("03 · TRỌNG TÂM TUẦN", f"{avg_week:.0%}", f"{len(week_tasks)} chặng tuần", "#0f2e38", "#34d399"),
    ("04 · HÀNH ĐỘNG HÔM NAY", f"{day_rate:.0%}", f"{day_done_initial}/{len(day_tasks)} hoàn thành", "#2f1b3f", "#f472b6"),
]
for col, (label, value, sub, bg, fg) in zip(levels, level_data):
    with col:
        st.markdown(
            f'<div class="goal-level"><div class="goal-level-kicker">{label}</div>'
            f'<div class="goal-level-value">{value}</div>'
            f'<div style="color:{fg};font-size:.76rem;font-weight:700">{sub}</div>'
            f'<div style="height:5px;background:rgba(148,163,224,0.2);border-radius:99px;margin-top:.75rem;overflow:hidden">'
            f'<div style="height:5px;width:{max(0,min(100,float(value.strip("%")))):.1f}%;background:{fg};border-radius:99px"></div></div></div>',
            unsafe_allow_html=True,
        )

st.markdown("<br>", unsafe_allow_html=True)
col_tree, col_today = st.columns([1.35, 1], gap="large")

# ==========================================================
# CỘT TRÁI: CÂY PHÂN RÃ LỒNG NHAU (MỤC TIÊU LỚN ➔ THÁNG ➔ TUẦN)
# ==========================================================
with col_tree:
    with st.container(border=True):
        st.markdown("### 🌌 Lộ trình chia nhỏ (Từ Mốc lớn đến Chi tiết)")
        st.caption("Bấm vào từng mục tiêu lớn để xem cách AI chia nhỏ dần xuống từng Tháng và từng Tuần.")

        if not raw_trees and not year_goals:
            st.info("Chưa có mục tiêu nào. Hãy sang mục **🛸 AI Chuyên gia & Planner** để thiết kế lộ trình cá nhân hóa!")
            st.page_link("pages/AI_Planner.py", label="Mở AI Chuyên gia & Planner", icon="🛸")

        for root in raw_trees:
            r_id = root["id"]
            r_pct = float(root.get("progress_percent", 0)) / 100.0
            with st.container(border=True):
                h1, h2 = st.columns([4.2, 1], vertical_alignment="center")
                with h1:
                    st.markdown(f"#### 🪐 {root.get('title', 'Mục tiêu')}")
                    st.caption(f"Hạn hoàn thành: {root.get('deadline', '—')} · Tiến độ tổng: {r_pct:.0%}")
                with h2:
                    if st.button("🗑 Xóa", key=f"del_root_{r_id}", help="Xóa mục tiêu này và các việc con", width="stretch"):
                        try:
                            api.delete_goal(r_id)
                        except Exception as exc:
                            st.error(f"Không xóa được: {exc}")
                        else:
                            st.rerun()

                st.progress(max(0.0, min(1.0, r_pct)))

                months = root.get("children") or []
                for m_idx, m_node in enumerate(months):
                    m_pct = float(m_node.get("progress_percent", 0))
                    with st.expander(f"🌙 {m_node.get('title', '')} ({m_pct:.0f}%)", expanded=(m_idx == 0)):
                        weeks = m_node.get("children") or []
                        for w_node in weeks:
                            w_pct = float(w_node.get("progress_percent", 0))
                            st.markdown(
                                f'<div style="padding:.5rem .75rem;margin-bottom:.4rem;border-radius:10px;'
                                f'background:#151e3d;border:1px solid rgba(148,163,224,0.22)">'
                                f'<b style="font-size:.88rem;color:#f1f5ff">☄️ {escape(str(w_node.get("title", "")))}</b> '
                                f'<span style="color:#38bdf8;font-size:.78rem;font-weight:700">· {w_pct:.0f}%</span></div>',
                                unsafe_allow_html=True,
                            )
                            w_tasks = w_node.get("tasks") or []
                            for wt in w_tasks[:3]:
                                icon_done = "🌟" if wt.get("status") == "completed" else "◦"
                                st.caption(f"&nbsp;&nbsp;&nbsp;&nbsp;{icon_done} *{wt.get('due_date', '')}*: {wt.get('title', '')} ({wt.get('estimated_minutes', 45)}p)")

# ==========================================================
# CỘT PHẢI: HÀNH ĐỘNG CỤ THỂ HÔM NAY (TÍCH HOÀN THÀNH + NỘP MINH CHỨNG ĐA NĂNG)
# ==========================================================
with col_today:
    with st.container(border=True):
        st.markdown("### 🚀 Hành động cụ thể hôm nay")
        st.caption("Các đầu việc chi tiết cần làm trong hôm nay. Đánh dấu hoàn thành hoặc gửi minh chứng để AI xác thực.")

        if not day_tasks:
            st.info("Hôm nay chưa có đầu việc nào đến hạn (hoặc hôm nay là ngày nghỉ của bạn).")

        completed_count = 0
        for task in day_tasks:
            tid = task["id"]
            is_done = bool(task.get("completed", False))
            if is_done:
                completed_count += 1

            with st.container(border=True):
                t_col, ev_col = st.columns([3.1, 1.3], vertical_alignment="center")
                with t_col:
                    new_checked = st.checkbox(
                        task.get("title", "Nhiệm vụ"),
                        value=is_done,
                        key=f"goal_day_chk_{tid}",
                    )
                    st.caption(
                        f"⏱ ~{task.get('estimated_minutes', 45)} phút · Thuộc: *{task.get('goal_parent', 'Mục tiêu cá nhân')[:55]}*"
                    )
                    if new_checked and not is_done:
                        try:
                            api.complete_task(tid, float(task.get("target_value") or 1.0))
                        except Exception as exc:
                            st.error(f"Lỗi cập nhật tiến độ: {exc}")
                        else:
                            st.rerun()

                with ev_col:
                    with st.popover("📡 Minh chứng", width="stretch"):
                        st.markdown(f"**Xác thực:** {task.get('title', '')[:70]}")
                        ev_mode = st.segmented_control(
                            "Loại minh chứng",
                            options=["image", "note", "link"],
                            default="image",
                            format_func=lambda m: {"image": "📷 Ảnh chụp", "note": "📝 Ghi chú", "link": "🔗 Link"}[m],
                            key=f"pop_ev_mode_{tid}",
                        ) or "image"

                        if ev_mode == "image":
                            uploaded = st.file_uploader(
                                "Tải ảnh kết quả (vở ghi, điểm số, Strava...)",
                                type=["jpg", "jpeg", "png", "webp"],
                                key=f"pop_ev_file_{tid}",
                            )
                            if uploaded is not None:
                                st.image(uploaded, alt="Ảnh xem trước minh chứng", width="stretch")
                                if st.button("Gửi AI Vision kiểm tra", key=f"pop_send_img_{tid}", type="primary", width="stretch"):
                                    with st.spinner("AI Vision đang đọc ảnh…"):
                                        try:
                                            res = api.upload_evidence(tid, file=uploaded, evidence_type="image")
                                            st.success(f"{res.get('message')} (Độ tin cậy: {float(res.get('confidence', 0)):.0%})")
                                            if res.get("reasoning"):
                                                st.caption(res["reasoning"])
                                        except Exception as exc:
                                            st.error(f"Lỗi: {exc}")
                        else:
                            txt_input = st.text_area(
                                "Dán Link kết quả (GitHub/Docs) hoặc Tóm tắt 3 ý vừa học/làm được",
                                height=85,
                                key=f"pop_ev_txt_{tid}",
                            )
                            if st.button("Gửi AI xác thực", key=f"pop_send_txt_{tid}", type="primary", width="stretch"):
                                if len(txt_input.strip()) < 10:
                                    st.warning("Vui lòng nhập nội dung tối thiểu 10 ký tự.")
                                else:
                                    with st.spinner("AI đang đối chiếu…"):
                                        try:
                                            res = api.upload_evidence(tid, evidence_type=ev_mode, text_or_url=txt_input.strip())
                                            st.success(f"{res.get('message')} (Độ tin cậy: {float(res.get('confidence', 0)):.0%})")
                                        except Exception as exc:
                                            st.error(f"Lỗi: {exc}")

        day_progress = completed_count / len(day_tasks) if day_tasks else 0
        st.markdown("---")
        st.markdown(f"**Tiến độ hôm nay · {completed_count}/{len(day_tasks)} đầu việc ({day_progress:.0%})**")
        st.progress(day_progress)
