import re
from datetime import date
from html import escape
from typing import Any, Dict, List

import streamlit as st

st.set_page_config(
    page_title="Mục tiêu 4 cấp · AI Personal OS",
    page_icon="🌌",
    layout="wide",
    initial_sidebar_state="expanded",
)

from ui import page_heading, require_login, setup_page

setup_page()

st.markdown(
    """
    <style>
    /* Card chung cho 4 bảng Mục tiêu */
    .gh4-year-card {
        background: rgba(16, 23, 47, 0.92);
        border: 1px solid rgba(167, 139, 250, 0.28);
        border-radius: 16px;
        padding: 0.95rem 1.15rem;
        margin-bottom: 0.65rem;
        box-shadow: 0 6px 20px rgba(3, 7, 24, 0.4);
    }
    .gh4-year-top {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 0.75rem;
        margin-bottom: 0.45rem;
    }
    .gh4-year-title {
        font-family: 'Plus Jakarta Sans', 'Be Vietnam Pro', sans-serif;
        font-size: 0.98rem;
        font-weight: 800;
        color: #f8fafc;
        line-height: 1.35;
    }
    .gh4-year-meta {
        font-size: 0.74rem;
        color: #8d9bc2;
        margin-bottom: 0.55rem;
    }
    .gh4-pct-pill {
        display: inline-flex;
        align-items: center;
        padding: 0.18rem 0.62rem;
        border-radius: 999px;
        background: rgba(139, 92, 246, 0.2);
        border: 1px solid rgba(167, 139, 250, 0.45);
        color: #ddd6fe;
        font-size: 0.76rem;
        font-weight: 800;
        white-space: nowrap;
    }
    .gh4-track {
        width: 100%;
        height: 8px;
        border-radius: 999px;
        background: rgba(148, 163, 224, 0.18);
        overflow: hidden;
    }
    .gh4-fill-year {
        height: 100%;
        border-radius: 999px;
        background: linear-gradient(90deg, #8b5cf6 0%, #38bdf8 100%);
        box-shadow: 0 0 10px rgba(139, 92, 246, 0.45);
    }
    .gh4-fill-month {
        height: 100%;
        border-radius: 999px;
        background: linear-gradient(90deg, #38bdf8 0%, #34d399 100%);
    }
    .gh4-fill-week {
        height: 100%;
        border-radius: 999px;
        background: linear-gradient(90deg, #34d399 0%, #fbbf24 100%);
    }

    /* Lưới 12 Tháng gọn gàng */
    .gh4-month-box {
        background: rgba(16, 23, 47, 0.9);
        border: 1px solid rgba(148, 163, 224, 0.22);
        border-radius: 16px;
        padding: 0.85rem 0.95rem;
        min-height: 168px;
        margin-bottom: 0.85rem;
        box-shadow: 0 6px 18px rgba(3, 7, 24, 0.36);
    }
    .gh4-month-box.current {
        border: 1.6px solid #38bdf8;
        box-shadow: 0 0 18px rgba(56, 189, 248, 0.22);
    }
    .gh4-month-hdr {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding-bottom: 0.45rem;
        margin-bottom: 0.5rem;
        border-bottom: 1px solid rgba(148, 163, 224, 0.16);
    }
    .gh4-month-name {
        font-family: 'Plus Jakarta Sans', 'Be Vietnam Pro', sans-serif;
        font-size: 0.86rem;
        font-weight: 800;
        color: #7dd3fc;
        letter-spacing: 0.04em;
        text-transform: uppercase;
    }
    .gh4-month-cnt {
        font-size: 0.68rem;
        font-weight: 700;
        color: #8d9bc2;
    }
    .gh4-month-item {
        background: rgba(24, 34, 70, 0.72);
        border: 1px solid rgba(148, 163, 224, 0.16);
        border-radius: 10px;
        padding: 0.42rem 0.55rem;
        margin-bottom: 0.4rem;
    }
    .gh4-month-item-top {
        display: flex;
        justify-content: space-between;
        gap: 0.4rem;
        font-size: 0.78rem;
        font-weight: 650;
        color: #f1f5ff;
        line-height: 1.32;
        margin-bottom: 0.28rem;
    }
    .gh4-month-item-pct {
        color: #34d399;
        font-weight: 800;
        font-size: 0.72rem;
        white-space: nowrap;
    }
    .gh4-empty {
        color: #64748b;
        font-size: 0.76rem;
        font-style: italic;
        padding-top: 0.35rem;
    }

    /* Card Mục tiêu Tuần */
    .gh4-week-card {
        background: rgba(16, 23, 47, 0.9);
        border: 1px solid rgba(52, 211, 153, 0.26);
        border-radius: 15px;
        padding: 0.85rem 1rem;
        margin-bottom: 0.7rem;
    }
    .gh4-week-parent {
        font-size: 0.68rem;
        font-weight: 700;
        color: #7dd3fc;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-bottom: 0.2rem;
    }
    .gh4-week-title {
        font-size: 0.9rem;
        font-weight: 750;
        color: #f8fafc;
        line-height: 1.35;
        margin-bottom: 0.45rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

page_heading(
    "GOAL ARCHITECTURE",
    "Mục tiêu 4 cấp",
    "Tách gọn thành 4 bảng độc lập (Năm · 12 Tháng · Tuần · Ngày) giúp bạn theo dõi tiến độ rõ ràng, không bị rối chữ.",
)

if not require_login():
    st.stop()

api = st.session_state.api_client

try:
    data = api.get_goal_hierarchy_data() or {}
except Exception as exc:
    st.error(f"Không thể tải dữ liệu mục tiêu: {exc}")
    st.stop()

year_goals = data.get("year_goals") or []
month_tasks = data.get("month_tasks") or []
week_tasks = data.get("week_tasks") or []
day_tasks = data.get("day_tasks") or []
raw_trees = data.get("raw_trees") or []

# Chuẩn hóa dữ liệu cho từng bảng từ raw_trees (ưu tiên chi tiết đầy đủ) và fallback sang danh sách phẳng
year_items: List[Dict[str, Any]] = []
month_items: List[Dict[str, Any]] = []
week_items: List[Dict[str, Any]] = []

if raw_trees:
    for root in raw_trees:
        r_title = str(root.get("title") or "Mục tiêu năm")
        r_pct = max(0.0, min(100.0, float(root.get("progress_percent", 0))))
        year_items.append(
            {
                "id": root.get("id"),
                "title": r_title,
                "deadline": str(root.get("deadline") or "—"),
                "pct": r_pct,
                "deletable": True,
            }
        )
        for m_idx, m_node in enumerate(root.get("children") or []):
            m_title = str(m_node.get("title") or f"Tháng {m_idx + 1}")
            m_pct = max(0.0, min(100.0, float(m_node.get("progress_percent", 0))))
            month_items.append(
                {
                    "title": m_title,
                    "parent": r_title,
                    "deadline": str(m_node.get("deadline") or ""),
                    "pct": m_pct,
                    "order": m_idx,
                }
            )
            for w_node in m_node.get("children") or []:
                week_items.append(
                    {
                        "title": str(w_node.get("title") or "Mục tiêu tuần"),
                        "parent": f"{r_title} · {m_title}",
                        "pct": max(0.0, min(100.0, float(w_node.get("progress_percent", 0)))),
                    }
                )
else:
    for g in year_goals:
        year_items.append(
            {
                "id": g.get("id"),
                "title": str(g.get("title") or "Mục tiêu năm"),
                "deadline": str(g.get("deadline") or "—"),
                "pct": max(0.0, min(100.0, float(g.get("progress", 0)) * 100.0)),
                "deletable": False,
            }
        )
    for idx, m in enumerate(month_tasks):
        month_items.append(
            {
                "title": str(m.get("title") or f"Mục tiêu tháng {idx + 1}"),
                "parent": "",
                "deadline": str(m.get("deadline") or ""),
                "pct": max(0.0, min(100.0, float(m.get("progress", 0)) * 100.0)),
                "order": idx,
            }
        )
    for w in week_tasks:
        week_items.append(
            {
                "title": str(w.get("title") or "Mục tiêu tuần"),
                "parent": "",
                "pct": max(0.0, min(100.0, float(w.get("progress", 0)) * 100.0)),
            }
        )

avg_year = sum(i["pct"] for i in year_items) / len(year_items) if year_items else 0.0
avg_month = sum(i["pct"] for i in month_items) / len(month_items) if month_items else 0.0
avg_week = sum(i["pct"] for i in week_items) / len(week_items) if week_items else 0.0
day_done_cnt = sum(1 for item in day_tasks if item.get("completed"))
day_rate = (day_done_cnt / len(day_tasks) * 100.0) if day_tasks else 0.0

# 4 thẻ KPI tổng quan gọn trên cùng
levels = st.columns(4, gap="medium")
level_data = [
    ("01 · MỤC TIÊU NĂM", f"{avg_year:.0f}%", f"{len(year_items)} mục tiêu năm", "#a78bfa"),
    ("02 · MỤC TIÊU THÁNG", f"{avg_month:.0f}%", f"{len(month_items)} mục tiêu trong 12 tháng", "#38bdf8"),
    ("03 · MỤC TIÊU TUẦN", f"{avg_week:.0f}%", f"{len(week_items)} mục tiêu tuần", "#34d399"),
    ("04 · MỤC TIÊU NGÀY", f"{day_rate:.0f}%", f"{day_done_cnt}/{len(day_tasks)} hoàn thành", "#f472b6"),
]
for col, (label, value, sub, fg) in zip(levels, level_data):
    with col:
        pct_num = max(0.0, min(100.0, float(value.strip("%"))))
        st.markdown(
            f'<div class="goal-level"><div class="goal-level-kicker">{label}</div>'
            f'<div class="goal-level-value">{value}</div>'
            f'<div style="color:{fg};font-size:.76rem;font-weight:700">{sub}</div>'
            f'<div style="height:5px;background:rgba(148,163,224,0.2);border-radius:99px;margin-top:.7rem;overflow:hidden">'
            f'<div style="height:5px;width:{pct_num:.1f}%;background:{fg};border-radius:99px"></div></div></div>',
            unsafe_allow_html=True,
        )

st.markdown("<div style='height:0.9rem'></div>", unsafe_allow_html=True)

# 4 bảng độc lập bằng Tab rõ ràng, thoáng mắt
tab_year, tab_month, tab_week, tab_day = st.tabs(
    [
        f"🪐 Bảng Mục tiêu Năm ({len(year_items)})",
        f"🌙 Bảng Mục tiêu Tháng (12 tháng)",
        f"☄️ Bảng Mục tiêu Tuần ({len(week_items)})",
        f"🚀 Bảng Mục tiêu Ngày ({day_done_cnt}/{len(day_tasks)})",
    ]
)

# ==============================================================================
# BẢNG 1: MỤC TIÊU NĂM (MỖI MỤC TIÊU KÈM THANH TIẾN ĐỘ BÊN DƯỚI)
# ==============================================================================
with tab_year:
    if not year_items:
        st.info("Chưa có mục tiêu năm nào. Hãy sang mục **🛸 AI Chuyên gia & Planner** để tạo lộ trình cá nhân hóa!")
        st.page_link("pages/AI_Planner.py", label="Mở AI Chuyên gia & Planner →", icon="🛸")
    else:
        for idx, g in enumerate(year_items):
            c_card, c_del = st.columns([11, 1], vertical_alignment="center")
            with c_card:
                st.markdown(
                    f"""
                    <div class="gh4-year-card">
                        <div class="gh4-year-top">
                            <div class="gh4-year-title">🪐 {escape(g['title'])}</div>
                            <span class="gh4-pct-pill">{g['pct']:.0f}%</span>
                        </div>
                        <div class="gh4-year-meta">Hạn hoàn thành: {escape(g['deadline'])}</div>
                        <div class="gh4-track">
                            <div class="gh4-fill-year" style="width:{max(g['pct'], 2 if g['pct'] > 0 else 0):.1f}%"></div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            with c_del:
                if g.get("deletable") and g.get("id") is not None:
                    if st.button("🗑", key=f"del_year_{g['id']}_{idx}", help="Xóa mục tiêu này", use_container_width=True):
                        try:
                            api.delete_goal(g["id"])
                        except Exception as exc:
                            st.error(f"Không xóa được: {exc}")
                        else:
                            st.rerun()

# ==============================================================================
# BẢNG 2: MỤC TIÊU THÁNG (HIỂN THỊ ĐỦ 12 THÁNG TỪ THÁNG 1 ĐẾN THÁNG 12)
# ==============================================================================
with tab_month:
    current_month = date.today().month

    def _resolve_month_num(item: Dict[str, Any]) -> int:
        # 1. Tìm "Tháng X" hoặc "Month X" trong tiêu đề
        m_match = re.search(r"(?:tháng|month)\s*(\d{1,2})", item["title"], flags=re.IGNORECASE)
        if m_match:
            val = int(m_match.group(1))
            if 1 <= val <= 12:
                return val
        # 2. Thử lấy tháng từ deadline (YYYY-MM-DD)
        dl = item.get("deadline") or ""
        if len(dl) >= 7 and dl[4] == "-":
            try:
                val = int(dl[5:7])
                if 1 <= val <= 12:
                    return val
            except ValueError:
                pass
        # 3. Fallback phân bổ theo thứ tự bắt đầu từ tháng 1
        return (int(item.get("order", 0)) % 12) + 1

    months_bucket: Dict[int, List[Dict[str, Any]]] = {m: [] for m in range(1, 13)}
    for item in month_items:
        m_num = _resolve_month_num(item)
        # Cắt bỏ tiền tố "Tháng X:" lặp lại để hiển thị gọn trong ô tháng
        clean_lbl = re.sub(r"^(?:tháng|month)\s*\d{1,2}\s*[:\-–·]\s*", "", item["title"], flags=re.IGNORECASE).strip()
        months_bucket[m_num].append({**item, "short_title": clean_lbl or item["title"]})

    # Hiển thị 12 tháng dạng lưới 4 cột × 3 hàng
    for row_start in range(1, 13, 4):
        m_cols = st.columns(4, gap="medium")
        for col, m_num in zip(m_cols, range(row_start, row_start + 4)):
            m_list = months_bucket[m_num]
            is_curr = m_num == current_month
            box_cls = "gh4-month-box current" if is_curr else "gh4-month-box"
            if m_list:
                items_html = "".join(
                    f'<div class="gh4-month-item">'
                    f'  <div class="gh4-month-item-top">'
                    f'    <span>• {escape(it["short_title"])}</span>'
                    f'    <span class="gh4-month-item-pct">{it["pct"]:.0f}%</span>'
                    f'  </div>'
                    f'  <div class="gh4-track" style="height:4px">'
                    f'    <div class="gh4-fill-month" style="width:{it["pct"]:.1f}%"></div>'
                    f'  </div>'
                    f'</div>'
                    for it in m_list
                )
            else:
                items_html = '<div class="gh4-empty">Chưa có mục tiêu</div>'

            curr_tag = " · Hiện tại" if is_curr else ""
            with col:
                st.markdown(
                    f'<div class="{box_cls}">'
                    f'  <div class="gh4-month-hdr">'
                    f'    <span class="gh4-month-name">Tháng {m_num}{curr_tag}</span>'
                    f'    <span class="gh4-month-cnt">{len(m_list)} mục tiêu</span>'
                    f'  </div>'
                    f'  {items_html}'
                    f'</div>',
                    unsafe_allow_html=True,
                )

# ==============================================================================
# BẢNG 3: MỤC TIÊU TUẦN
# ==============================================================================
with tab_week:
    if not week_items:
        st.info("Chưa có mục tiêu tuần nào. Hãy tạo kế hoạch tại **🛸 AI Chuyên gia & Planner**.")
    else:
        for start in range(0, len(week_items), 2):
            w_cols = st.columns(2, gap="medium")
            for col, w_item in zip(w_cols, week_items[start : start + 2]):
                parent_html = f'<div class="gh4-week-parent">{escape(w_item["parent"][:70])}</div>' if w_item["parent"] else ""
                with col:
                    st.markdown(
                        f"""
                        <div class="gh4-week-card">
                            {parent_html}
                            <div class="gh4-year-top" style="margin-bottom:0.35rem">
                                <div class="gh4-week-title" style="margin:0">☄️ {escape(w_item['title'])}</div>
                                <span class="gh4-pct-pill" style="background:rgba(52,211,153,0.16);border-color:rgba(52,211,153,0.45);color:#6ee7b7">{w_item['pct']:.0f}%</span>
                            </div>
                            <div class="gh4-track" style="height:6px">
                                <div class="gh4-fill-week" style="width:{w_item['pct']:.1f}%"></div>
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

# ==============================================================================
# BẢNG 4: MỤC TIÊU NGÀY
# ==============================================================================
with tab_day:
    if not day_tasks:
        st.info("Hôm nay chưa có mục tiêu ngày nào đến hạn.")
    else:
        for task in day_tasks:
            tid = task["id"]
            is_done = bool(task.get("completed", False))
            with st.container(border=True):
                t_col, ev_col = st.columns([3.8, 1.1], vertical_alignment="center")
                with t_col:
                    new_checked = st.checkbox(
                        task.get("title", "Nhiệm vụ"),
                        value=is_done,
                        key=f"goal_day_chk_{tid}",
                    )
                    st.caption(
                        f"⏳ ~{task.get('estimated_minutes', 45)} phút · Thuộc: *{task.get('goal_parent', 'Mục tiêu cá nhân')[:65]}*"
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
                                "Tải ảnh kết quả",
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
                                        except Exception as exc:
                                            st.error(f"Lỗi: {exc}")
                        else:
                            txt_input = st.text_area(
                                "Dán Link kết quả hoặc Tóm tắt ngắn",
                                height=80,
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