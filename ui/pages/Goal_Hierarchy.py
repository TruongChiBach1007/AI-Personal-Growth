import re
from datetime import date, timedelta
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

    /* Bảng lịch 12 Tháng (mỗi mục tiêu là một gạch đầu dòng rõ ràng, dễ đọc) */
    .gh4-cal-table {
        width: 100%;
        border-collapse: separate;
        border-spacing: 0;
        background: rgba(16, 23, 47, 0.92);
        border: 1px solid rgba(148, 163, 224, 0.26);
        border-radius: 16px;
        overflow: hidden;
        table-layout: fixed;
        box-shadow: 0 10px 28px rgba(3, 7, 24, 0.45);
    }
    .gh4-cal-table td {
        vertical-align: top;
        padding: 0.85rem 0.95rem;
        height: 165px;
        border-right: 1px solid rgba(148, 163, 224, 0.16);
        border-bottom: 1px solid rgba(148, 163, 224, 0.16);
        background: rgba(13, 19, 41, 0.72);
    }
    .gh4-cal-table tr:last-child td { border-bottom: none; }
    .gh4-cal-table td:last-child { border-right: none; }
    .gh4-cal-table td.current {
        background: rgba(24, 34, 72, 0.9);
        box-shadow: inset 0 0 0 1.6px #38bdf8;
    }
    .gh4-month-hdr {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding-bottom: 0.42rem;
        margin-bottom: 0.5rem;
        border-bottom: 1px solid rgba(148, 163, 224, 0.18);
    }
    .gh4-month-name {
        font-family: 'Plus Jakarta Sans', 'Be Vietnam Pro', sans-serif;
        font-size: 0.86rem;
        font-weight: 800;
        color: #7dd3fc;
        letter-spacing: 0.03em;
    }
    .gh4-now-badge {
        font-size: 0.62rem;
        font-weight: 800;
        padding: 0.1rem 0.45rem;
        border-radius: 999px;
        background: rgba(56, 189, 248, 0.2);
        color: #7dd3fc;
        border: 1px solid rgba(56, 189, 248, 0.45);
    }
    .gh4-bullet-list {
        list-style: none;
        padding: 0;
        margin: 0;
    }
    .gh4-bullet-list li {
        display: flex;
        align-items: flex-start;
        justify-content: space-between;
        gap: 0.45rem;
        font-size: 0.8rem;
        color: #e2e8ff;
        line-height: 1.42;
        padding: 0.22rem 0;
        border-bottom: 1px dashed rgba(148, 163, 224, 0.12);
    }
    .gh4-bullet-list li:last-child { border-bottom: none; }
    .gh4-bullet-text {
        word-break: break-word;
    }
    .gh4-bullet-parent {
        color: #c4b5fd;
        font-weight: 700;
    }
    .gh4-month-item-pct {
        color: #34d399;
        font-weight: 800;
        font-size: 0.72rem;
        white-space: nowrap;
        flex-shrink: 0;
    }
    .gh4-empty {
        color: #64748b;
        font-size: 0.76rem;
        font-style: italic;
        padding-top: 0.3rem;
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
        sorted_children = sorted(
            root.get("children") or [],
            key=lambda x: (str(x.get("start_date") or x.get("deadline") or "9999-99-99"), int(x.get("id") or 0)),
        )
        for m_idx, m_node in enumerate(sorted_children):
            m_title = str(m_node.get("title") or f"Tháng {m_idx + 1}")
            m_pct = max(0.0, min(100.0, float(m_node.get("progress_percent", 0))))
            month_items.append(
                {
                    "id": int(m_node.get("id") or m_idx),
                    "title": m_title,
                    "parent": r_title,
                    "start_date": str(m_node.get("start_date") or ""),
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
# BẢNG 2: MỤC TIÊU THÁNG (BẢNG LỊCH 12 THÁNG TỪ THÁNG HIỆN TẠI · MỖI MỤC TIÊU 1 GẠCH ĐẦU DÒNG)
# ==============================================================================
with tab_month:
    today_dt = date.today()
    current_month = today_dt.month
    current_year = today_dt.year

    # Danh sách 12 tháng liên tiếp bắt đầu từ tháng hiện tại (VD: Tháng 12/2026 -> Tháng 1/2027 -> ... -> Tháng 11/2027)
    twelve_slots = []
    for offset in range(12):
        m_val = ((current_month - 1 + offset) % 12) + 1
        y_val = current_year + ((current_month - 1 + offset) // 12)
        twelve_slots.append((y_val, m_val))

    def _resolve_month_num(item: Dict[str, Any]) -> int:
        sd_str = str(item.get("start_date") or "").strip()
        if len(sd_str) >= 10 and sd_str[4] == "-":
            try:
                return date.fromisoformat(sd_str[:10]).month
            except ValueError:
                pass
        dl_str = str(item.get("deadline") or "").strip()
        if len(dl_str) >= 10 and dl_str[4] == "-":
            try:
                approx_start = date.fromisoformat(dl_str[:10]) - timedelta(days=29)
                return approx_start.month
            except ValueError:
                pass
        m_match = re.search(r"(?:tháng|month)\s*(\d{1,2})", item["title"], flags=re.IGNORECASE)
        if m_match:
            val = int(m_match.group(1))
            if 1 <= val <= 12:
                return ((current_month - 1 + (val - 1)) % 12) + 1
        return ((current_month - 1 + int(item.get("order", 0))) % 12) + 1

    def _clean_bullet_label(title_raw: str, parent_raw: str) -> str:
        t = re.sub(r"^(?:tháng|month)\s*\d{1,2}\s*[:\-–·]\s*", "", title_raw, flags=re.IGNORECASE).strip()
        # Lọc bớt chuỗi mẫu quiz nếu lỡ dính trong dữ liệu cũ
        if "kết quả quiz" in t.lower():
            t = re.sub(r"cho\s*['\"]?kết quả quiz.*$", "", t, flags=re.IGNORECASE).strip(" :-–—")
        if len(t) > 78:
            t = t[:75].rstrip() + "…"
        return t or title_raw

    months_bucket: Dict[int, List[Dict[str, Any]]] = {m: [] for m in range(1, 13)}
    ordered_months = sorted(
        month_items,
        key=lambda x: (str(x.get("start_date") or x.get("deadline") or "9999-99-99"), int(x.get("order", 0))),
    )
    for item in ordered_months:
        m_num = _resolve_month_num(item)
        short_lbl = _clean_bullet_label(item["title"], item.get("parent", ""))
        months_bucket[m_num].append({**item, "short_title": short_lbl})

    # Vẽ bảng lịch 4 cột × 3 hàng (từ Tháng hiện tại đi xuôi sang phải)
    table_rows_html = []
    for row_idx in range(0, 12, 4):
        tds = []
        for y_val, m_val in twelve_slots[row_idx : row_idx + 4]:
            is_curr = (m_val == current_month and y_val == current_year)
            td_cls = "current" if is_curr else ""
            badge_html = '<span class="gh4-now-badge">Hiện tại</span>' if is_curr else f'<span style="font-size:0.68rem;color:#64748b">{len(months_bucket[m_val])} mục tiêu</span>'
            m_list = months_bucket[m_val]
            if m_list:
                lis = []
                for it in m_list:
                    parent_txt = str(it.get("parent") or "").strip()
                    if parent_txt and "kết quả quiz" not in parent_txt.lower() and parent_txt.lower() not in it["short_title"].lower():
                        short_p = parent_txt[:28].rstrip() + ("…" if len(parent_txt) > 28 else "")
                        line_html = f'<span class="gh4-bullet-text">— <span class="gh4-bullet-parent">{escape(short_p)}:</span> {escape(it["short_title"])}</span>'
                    else:
                        line_html = f'<span class="gh4-bullet-text">— {escape(it["short_title"])}</span>'
                    lis.append(f'<li>{line_html}<span class="gh4-month-item-pct">{it["pct"]:.0f}%</span></li>')
                body_html = f'<ul class="gh4-bullet-list">{"".join(lis)}</ul>'
            else:
                body_html = '<div class="gh4-empty">— Chưa có mục tiêu</div>'

            tds.append(
                f'<td class="{td_cls}">'
                f'  <div class="gh4-month-hdr">'
                f'    <span class="gh4-month-name">Tháng {m_val}/{y_val}</span>'
                f'    {badge_html}'
                f'  </div>'
                f'  {body_html}'
                f'</td>'
            )
        table_rows_html.append(f'<tr>{"".join(tds)}</tr>')

    st.markdown(
        f'<table class="gh4-cal-table"><tbody>{"".join(table_rows_html)}</tbody></table>',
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