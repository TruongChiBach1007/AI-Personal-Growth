import calendar
from datetime import date, timedelta
from html import escape
from typing import Any, Dict, List

import streamlit as st

st.set_page_config(
    page_title="Theo dõi 30 ngày · AI Personal OS",
    page_icon="🌙",
    layout="wide",
    initial_sidebar_state="expanded",
)

from ui import load_calendar_tasks, page_heading, save_calendar_tasks, setup_page

setup_page()

# ---------------- CSS riêng cho Contribution Heatmap & Lịch tháng/tuần ----------------
st.markdown(
    """
    <style>
    /* --- 1. GitHub-style Contribution Heatmap --- */
    .gh-card {
        background: rgba(16, 23, 47, 0.92);
        border: 1px solid rgba(148, 163, 224, 0.24);
        border-radius: 18px;
        padding: 1.15rem 1.35rem 1rem;
        box-shadow: 0 10px 28px rgba(3, 7, 24, 0.45);
        margin-bottom: 1.35rem;
        overflow-x: auto;
    }
    .gh-wrap {
        min-width: 780px;
    }
    .gh-months {
        display: grid;
        grid-template-columns: 34px repeat(53, 1fr);
        gap: 3px;
        margin-bottom: 6px;
        font-size: 0.72rem;
        font-weight: 600;
        color: #9aa7cc;
    }
    .gh-month-lbl {
        grid-row: 1;
        white-space: nowrap;
    }
    .gh-body {
        display: grid;
        grid-template-columns: 34px 1fr;
        gap: 6px;
        align-items: start;
    }
    .gh-weekdays {
        display: grid;
        grid-template-rows: repeat(7, 13px);
        gap: 3px;
        font-size: 0.68rem;
        font-weight: 600;
        color: #8d9bc2;
        line-height: 13px;
    }
    .gh-grid {
        display: grid;
        grid-template-columns: repeat(53, 1fr);
        grid-auto-flow: column;
        grid-template-rows: repeat(7, 13px);
        gap: 3px;
    }
    .gh-cell {
        position: relative;
        width: 100%;
        height: 13px;
        border-radius: 3px;
        border: 1px solid rgba(255, 255, 255, 0.05);
        cursor: pointer;
        transition: transform 0.12s ease, outline 0.12s ease;
    }
    .gh-cell:hover {
        transform: scale(1.22);
        z-index: 30;
        outline: 1.5px solid rgba(241, 245, 255, 0.75);
    }
    .gh-cell:hover::after {
        content: attr(data-tip);
        position: absolute;
        bottom: calc(100% + 8px);
        left: 50%;
        transform: translateX(-50%);
        background: #1f2937;
        color: #f8fafc;
        border: 1px solid rgba(148, 163, 224, 0.35);
        padding: 0.36rem 0.65rem;
        border-radius: 7px;
        font-size: 0.72rem;
        font-weight: 600;
        white-space: nowrap;
        box-shadow: 0 8px 20px rgba(0, 0, 0, 0.55);
        pointer-events: none;
        z-index: 50;
    }
    .gh-cell.lv-0 { background: #19223d; }
    .gh-cell.lv-1 { background: #0e4429; border-color: rgba(57, 211, 83, 0.18); }
    .gh-cell.lv-2 { background: #006d32; border-color: rgba(57, 211, 83, 0.28); }
    .gh-cell.lv-3 { background: #26a641; border-color: rgba(57, 211, 83, 0.42); }
    .gh-cell.lv-4 { background: #39d353; border-color: rgba(134, 239, 172, 0.65); }
    .gh-cell.empty {
        background: transparent;
        border-color: transparent;
        pointer-events: none;
    }
    .gh-footer {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-top: 0.85rem;
        padding-left: 34px;
        font-size: 0.75rem;
        color: #8d9bc2;
    }
    .gh-legend {
        display: inline-flex;
        align-items: center;
        gap: 4px;
    }
    .gh-swatch {
        width: 11px;
        height: 11px;
        border-radius: 2.5px;
        display: inline-block;
        border: 1px solid rgba(255, 255, 255, 0.08);
    }

    /* --- 2. Calendar Grid (Notion / Monthly-Weekly Task Board) --- */
    .cal-title-row {
        display: flex;
        align-items: center;
        gap: 0.55rem;
        font-family: 'Plus Jakarta Sans', 'Be Vietnam Pro', sans-serif;
        font-size: 1.4rem;
        font-weight: 800;
        color: #f1f5ff;
        padding-top: 0.2rem;
    }
    .cal-board {
        width: 100%;
        border-collapse: separate;
        border-spacing: 0;
        background: rgba(16, 23, 47, 0.92);
        border: 1px solid rgba(148, 163, 224, 0.24);
        border-radius: 16px;
        overflow: hidden;
        box-shadow: 0 10px 28px rgba(3, 7, 24, 0.48);
        table-layout: fixed;
    }
    .cal-board th {
        background: rgba(24, 34, 70, 0.92);
        color: #c8d2f0;
        font-size: 0.8rem;
        font-weight: 700;
        text-align: center;
        padding: 0.62rem 0.4rem;
        border-bottom: 1px solid rgba(148, 163, 224, 0.22);
        border-right: 1px solid rgba(148, 163, 224, 0.14);
    }
    .cal-board th:last-child { border-right: none; }
    .cal-board td {
        vertical-align: top;
        height: 126px;
        padding: 0.5rem 0.55rem;
        border-bottom: 1px solid rgba(148, 163, 224, 0.16);
        border-right: 1px solid rgba(148, 163, 224, 0.14);
        background: rgba(13, 19, 41, 0.65);
    }
    .cal-board tr:last-child td { border-bottom: none; }
    .cal-board td:last-child { border-right: none; }
    .cal-board td.cal-other-month {
        background: rgba(8, 12, 28, 0.55);
    }
    .cal-day-top {
        display: flex;
        align-items: center;
        gap: 6px;
        margin-bottom: 0.4rem;
    }
    .cal-day-num {
        font-size: 0.82rem;
        font-weight: 700;
        color: #e2e8ff;
        line-height: 1;
    }
    .cal-other-month .cal-day-num {
        color: #5b678a;
        font-weight: 600;
    }
    .cal-day-num.today {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 24px;
        height: 24px;
        border-radius: 50%;
        background: linear-gradient(135deg, #f97316, #ec4899);
        color: #ffffff;
        font-weight: 800;
        box-shadow: 0 0 12px rgba(244, 114, 182, 0.55);
    }
    .cal-task-card {
        background: rgba(24, 34, 70, 0.92);
        border: 1px solid rgba(167, 139, 250, 0.26);
        border-radius: 10px;
        padding: 0.42rem 0.5rem;
        margin-bottom: 0.36rem;
        box-shadow: 0 3px 10px rgba(3, 7, 24, 0.3);
        transition: border-color 0.15s ease, transform 0.12s ease;
    }
    .cal-task-card:hover {
        border-color: rgba(56, 189, 248, 0.6);
        transform: translateY(-1px);
    }
    .cal-task-title {
        font-size: 0.77rem;
        font-weight: 750;
        color: #f1f5ff;
        line-height: 1.3;
        margin-bottom: 0.28rem;
        word-break: break-word;
    }
    .cal-tag-row {
        display: flex;
        flex-wrap: wrap;
        gap: 4px;
        margin-bottom: 0.24rem;
    }
    .cal-tag {
        display: inline-block;
        padding: 0.1rem 0.42rem;
        border-radius: 5px;
        font-size: 0.64rem;
        font-weight: 750;
        line-height: 1.35;
    }
    .cal-tag-blue   { background: rgba(56, 189, 248, 0.2);  color: #7dd3fc; }
    .cal-tag-amber  { background: rgba(251, 146, 60, 0.22); color: #fdba74; }
    .cal-tag-purple { background: rgba(167, 139, 250, 0.22); color: #d8b4fe; }
    .cal-tag-mint   { background: rgba(52, 211, 153, 0.2);  color: #6ee7b7; }
    .cal-tag-pink   { background: rgba(244, 114, 182, 0.22); color: #f9a8d4; }
    .cal-check {
        display: inline-flex;
        align-items: center;
        gap: 4px;
        font-size: 0.68rem;
        font-weight: 700;
        color: #8d9bc2;
    }
    .cal-check.done {
        color: #34d399;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

page_heading(
    "CONSISTENCY TRACKER",
    "Theo dõi 30 ngày & Lịch nhiệm vụ",
    "Quan sát chuỗi hoàn thành theo từng ngày và quản lý lịch nhiệm vụ trực quan theo tuần/tháng.",
)

# ---------------- Tải dữ liệu từ API ----------------
api = st.session_state.api_client
try:
    tracker_data = api.get_monthly_tracker_data() or {}
except Exception as exc:
    st.error(f"Không thể tải dữ liệu theo dõi: {exc}")
    st.stop()

try:
    today_tasks = api.get_today_tasks() or []
except Exception:
    today_tasks = []

days = tracker_data.get("days", [])
monthly_avg = max(0.0, min(100.0, float(tracker_data.get("monthly_average", 0))))
rates = [max(0.0, min(100.0, float(item.get("completion_rate", 0)))) for item in days]
perfect_days = sum(1 for r in rates if r >= 100)
active_days = sum(1 for r in rates if r > 0)

# ---------------- Khởi tạo state cho lịch nhiệm vụ ----------------
today = date.today()
if "cal_year" not in st.session_state:
    st.session_state.cal_year = today.year
if "cal_month" not in st.session_state:
    st.session_state.cal_month = today.month

if "calendar_tasks" not in st.session_state:
    saved_tasks = load_calendar_tasks()
    if saved_tasks:
        st.session_state.calendar_tasks = saved_tasks
if "calendar_tasks" not in st.session_state:
    initial_tasks: List[Dict[str, Any]] = []
    # Đưa các nhiệm vụ hôm nay từ API vào lịch
    for idx, t in enumerate(today_tasks):
        is_done = t.get("status") == "completed"
        tags = []
        if t.get("is_hard_habit"):
            tags.append("Deadline")
        pillar = str(t.get("pillar") or "Học tập")
        tags.append(pillar)
        initial_tasks.append(
            {
                "id": f"api_{t.get('id', idx)}",
                "date": today.isoformat(),
                "title": str(t.get("title") or "Nhiệm vụ"),
                "tags": tags[:2],
                "done_count": 1 if is_done else 0,
                "total_count": 1,
            }
        )
    # Nếu chưa có nhiệm vụ nào (chưa đăng nhập / API rỗng), tạo vài thẻ mẫu đúng như giao diện
    if not initial_tasks:
        prev_day = (today - timedelta(days=1)).isoformat()
        next_week = (today + timedelta(days=8)).isoformat()
        initial_tasks = [
            {
                "id": "demo_1",
                "date": prev_day,
                "title": "Bài tập TH3 môn CSDL",
                "tags": ["Deadline", "Học tập"],
                "done_count": 1,
                "total_count": 1,
            },
            {
                "id": "demo_2",
                "date": next_week,
                "title": "Thi LSĐ",
                "tags": ["Deadline", "Thi cử"],
                "done_count": 0,
                "total_count": 1,
            },
            {
                "id": "demo_3",
                "date": next_week,
                "title": "Test",
                "tags": ["Thi cử"],
                "done_count": 0,
                "total_count": 0,
            },
        ]
    st.session_state.calendar_tasks = initial_tasks
    save_calendar_tasks(st.session_state.calendar_tasks)

TAG_OPTIONS = ["Deadline", "Học tập", "Thi cử", "Công việc", "Sức khỏe", "Cá nhân"]
TAG_STYLE_MAP = {
    "Deadline": "cal-tag-blue",
    "Học tập": "cal-tag-amber",
    "Thi cử": "cal-tag-amber",
    "Công việc": "cal-tag-purple",
    "Sức khỏe": "cal-tag-mint",
    "Cá nhân": "cal-tag-pink",
}

# ==============================================================================
# PHẦN 1: BẢNG TRẠNG THÁI 30 NGÀY (KIỂU GITHUB CONTRIBUTIONS)
# ==============================================================================
m1, m2, m3 = st.columns(3, gap="medium")
m1.metric("Hoàn thành trung bình (30 ngày)", f"{monthly_avg:.1f}%")
m2.metric("Ngày hoàn thành 100%", f"{perfect_days} ngày")
m3.metric("Ngày có tiến độ", f"{active_days}/{len(days) or 30} ngày")

st.markdown(
    '<div class="section-heading"><span class="section-dot"></span><h2 style="margin:0">Bảng trạng thái 30 ngày</h2></div>',
    unsafe_allow_html=True,
)


def _rate_to_level(rate: float) -> int:
    if rate <= 0:
        return 0
    if rate <= 40:
        return 1
    if rate <= 70:
        return 2
    if rate < 100:
        return 3
    return 4


def _build_contribution_map() -> Dict[date, float]:
    """Ánh xạ dữ liệu 30 ngày gần nhất và các nhiệm vụ hoàn thành trên lịch vào ngày thực."""
    rate_map: Dict[date, float] = {}
    ordered_days = sorted(days, key=lambda x: int(x.get("day", 0)))
    total_d = len(ordered_days)
    for idx, item in enumerate(ordered_days):
        d_obj = today - timedelta(days=(total_d - 1 - idx))
        rate_map[d_obj] = max(0.0, min(100.0, float(item.get("completion_rate", 0))))

    # Cộng hưởng thêm trạng thái từ các nhiệm vụ người dùng thêm trên lịch
    cal_by_date: Dict[str, List[Dict[str, Any]]] = {}
    for t in st.session_state.calendar_tasks:
        cal_by_date.setdefault(t["date"], []).append(t)
    for d_str, tlist in cal_by_date.items():
        try:
            d_obj = date.fromisoformat(d_str)
        except ValueError:
            continue
        tot = sum(max(1, int(x.get("total_count", 1))) for x in tlist)
        dn = sum(int(x.get("done_count", 0)) for x in tlist)
        if tot > 0 and dn > 0:
            pct = min(100.0, round(dn / tot * 100.0, 1))
            rate_map[d_obj] = max(rate_map.get(d_obj, 0.0), pct)
    return rate_map


rate_by_date = _build_contribution_map()

# Lưới 53 tuần x 7 hàng (Chủ nhật -> Thứ 7 giống GitHub) kết thúc vào hôm nay
# weekday(): Mon=0..Sun=6 => Sun-based index = (weekday() + 1) % 7
today_sun_idx = (today.weekday() + 1) % 7
end_of_grid = today + timedelta(days=(6 - today_sun_idx))
start_of_grid = end_of_grid - timedelta(days=53 * 7 - 1)

MONTH_ABBR = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MONTH_FULL = [
    "", "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]


def _ordinal(n: int) -> str:
    if 11 <= (n % 100) <= 13:
        return f"{n}th"
    return f"{n}{['th', 'st', 'nd', 'rd', 'th'][min(n % 10, 4)]}"


month_labels_html: List[str] = []
seen_months = set()
cells_html: List[str] = []

for week_idx in range(53):
    week_start = start_of_grid + timedelta(days=week_idx * 7)
    # Đặt nhãn tháng ở cột đầu tiên chứa ngày <= 7 của tháng đó
    for offset in range(7):
        d = week_start + timedelta(days=offset)
        ym = (d.year, d.month)
        if d.day <= 7 and ym not in seen_months and d <= today:
            seen_months.add(ym)
            month_labels_html.append(
                f'<span class="gh-month-lbl" style="grid-column:{week_idx + 2}">{MONTH_ABBR[d.month]}</span>'
            )
            break

    for day_row in range(7):
        d = week_start + timedelta(days=day_row)
        if d > today:
            cells_html.append('<div class="gh-cell empty"></div>')
        else:
            rate = rate_by_date.get(d, 0.0)
            lv = _rate_to_level(rate)
            if rate <= 0:
                tip = f"No contributions on {MONTH_FULL[d.month]} {_ordinal(d.day)}."
            else:
                tip = f"{rate:.0f}% completed on {MONTH_FULL[d.month]} {_ordinal(d.day)}."
            cells_html.append(
                f'<div class="gh-cell lv-{lv}" data-tip="{escape(tip)}"></div>'
            )

st.markdown(
    f"""
    <div class="gh-card">
        <div class="gh-wrap">
            <div class="gh-months">{"".join(month_labels_html)}</div>
            <div class="gh-body">
                <div class="gh-weekdays">
                    <span></span>
                    <span>Mon</span>
                    <span></span>
                    <span>Wed</span>
                    <span></span>
                    <span>Fri</span>
                    <span></span>
                </div>
                <div class="gh-grid">{"".join(cells_html)}</div>
            </div>
            <div class="gh-footer">
                <span>Tìm hiểu cách tính mức độ hoàn thành (30 ngày gần nhất)</span>
                <span class="gh-legend">
                    <span>Less</span>
                    <span class="gh-swatch" style="background:#19223d"></span>
                    <span class="gh-swatch" style="background:#0e4429"></span>
                    <span class="gh-swatch" style="background:#006d32"></span>
                    <span class="gh-swatch" style="background:#26a641"></span>
                    <span class="gh-swatch" style="background:#39d353"></span>
                    <span>More</span>
                </span>
            </div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)


# ==============================================================================
# PHẦN 2: LỊCH TUẦN / THÁNG CÓ THỂ THÊM NHIỆM VỤ
# ==============================================================================
@st.dialog("➕ Thêm nhiệm vụ vào lịch")
def add_task_dialog() -> None:
    default_date = date(
        st.session_state.cal_year,
        st.session_state.cal_month,
        min(today.day, calendar.monthrange(st.session_state.cal_year, st.session_state.cal_month)[1]),
    )
    with st.form("add_cal_task_form", clear_on_submit=True):
        task_title = st.text_input("Tiêu đề nhiệm vụ (Title)", placeholder="Ví dụ: Bài tập TH3 môn CSDL, Thi LSĐ...")
        task_desc = st.text_area(
            "Nội dung nhiệm vụ",
            height=85,
            placeholder="Chi tiết công việc cần thực hiện...",
        )
        c_d, c_n = st.columns([1.4, 1])
        with c_d:
            task_date = st.date_input("Ngày thực hiện", value=default_date)
        with c_n:
            total_steps = st.number_input("Số đầu việc nhỏ", min_value=0, max_value=20, value=1, step=1)
        selected_tags = st.multiselect(
            "Nhãn phân loại",
            options=TAG_OPTIONS,
            default=["Deadline", "Học tập"],
        )
        pin_today = st.checkbox(
            "Cập nhật vào trang Nhiệm vụ hôm nay",
            value=True,
            help="Tự động đồng bộ nhiệm vụ này sang danh sách Daily To-Do List ở trang Nhiệm vụ hôm nay.",
        )
        submitted = st.form_submit_button("Lưu vào lịch", type="primary", use_container_width=True)

    if submitted:
        if not task_title.strip():
            st.warning("Vui lòng nhập tên nhiệm vụ.")
            return
        st.session_state.calendar_tasks.append(
            {
                "id": f"usr_{len(st.session_state.calendar_tasks) + 1}_{task_date.isoformat()}",
                "date": task_date.isoformat(),
                "title": task_title.strip(),
                "description": task_desc.strip(),
                "tags": selected_tags or ["Học tập"],
                "done_count": 0,
                "total_count": int(total_steps),
                "pin_today": bool(pin_today or task_date == today),
            }
        )
        save_calendar_tasks(st.session_state.calendar_tasks)
        st.session_state.cal_year = task_date.year
        st.session_state.cal_month = task_date.month
        st.rerun()


# Thanh tiêu đề lịch: "📅 Tháng 12, 2026" bên trái | "+ Thêm nhiệm vụ", "Hôm nay", "<", ">" bên phải
nav_left, nav_add, nav_today, nav_prev, nav_next = st.columns([3.8, 1.35, 0.9, 0.45, 0.45], vertical_alignment="center")
with nav_left:
    st.markdown(
        f'<div class="cal-title-row">🌙 Tháng {st.session_state.cal_month}, {st.session_state.cal_year}</div>',
        unsafe_allow_html=True,
    )
with nav_add:
    if st.button("＋ Thêm nhiệm vụ", type="primary", use_container_width=True, key="btn_open_add_task"):
        add_task_dialog()
with nav_today:
    if st.button("Hôm nay", use_container_width=True, key="btn_cal_today"):
        st.session_state.cal_year = today.year
        st.session_state.cal_month = today.month
        st.rerun()
with nav_prev:
    if st.button("‹", use_container_width=True, key="btn_cal_prev"):
        if st.session_state.cal_month == 1:
            st.session_state.cal_month = 12
            st.session_state.cal_year -= 1
        else:
            st.session_state.cal_month -= 1
        st.rerun()
with nav_next:
    if st.button("›", use_container_width=True, key="btn_cal_next"):
        if st.session_state.cal_month == 12:
            st.session_state.cal_month = 1
            st.session_state.cal_year += 1
        else:
            st.session_state.cal_month += 1
        st.rerun()

# Gom nhiệm vụ theo ngày
tasks_by_date: Dict[str, List[Dict[str, Any]]] = {}
for t in st.session_state.calendar_tasks:
    tasks_by_date.setdefault(t["date"], []).append(t)

# Xây dựng bảng lịch 7 cột (Thứ 2 -> CN) giống hệt ảnh mẫu
cal_weeks = calendar.Calendar(firstweekday=0).monthdatescalendar(
    st.session_state.cal_year,
    st.session_state.cal_month,
)

rows_html: List[str] = []
for week in cal_weeks:
    tds: List[str] = []
    for d_obj in week:
        is_curr_month = d_obj.month == st.session_state.cal_month
        is_today = d_obj == today
        td_cls = "" if is_curr_month else "cal-other-month"
        num_cls = "cal-day-num today" if is_today else "cal-day-num"

        day_cards: List[str] = []
        for task in tasks_by_date.get(d_obj.isoformat(), []):
            t_title = escape(str(task.get("title", "")))
            tags_html = "".join(
                f'<span class="cal-tag {TAG_STYLE_MAP.get(str(tag), "cal-tag-purple")}">{escape(str(tag))}</span>'
                for tag in (task.get("tags") or [])
            )
            tot = int(task.get("total_count", 0))
            dn = int(task.get("done_count", 0))
            check_html = ""
            if tot > 0:
                chk_cls = "cal-check done" if dn >= tot else "cal-check"
                chk_icon = "☑" if dn >= tot else "☐"
                check_html = f'<div class="{chk_cls}">{chk_icon} {dn}/{tot}</div>'

            day_cards.append(
                f'<div class="cal-task-card">'
                f'<div class="cal-task-title">{t_title}</div>'
                f'<div class="cal-tag-row">{tags_html}</div>'
                f'{check_html}'
                f'</div>'
            )

        tds.append(
            f'<td class="{td_cls}">'
            f'<div class="cal-day-top"><span class="{num_cls}">{d_obj.day}</span></div>'
            f'{"".join(day_cards)}'
            f'</td>'
        )
    rows_html.append(f'<tr>{"".join(tds)}</tr>')

st.markdown(
    f"""
    <table class="cal-board">
        <thead>
            <tr>
                <th>Thứ 2</th>
                <th>Thứ 3</th>
                <th>Thứ 4</th>
                <th>Thứ 5</th>
                <th>Thứ 6</th>
                <th>Thứ 7</th>
                <th>CN</th>
            </tr>
        </thead>
        <tbody>
            {"".join(rows_html)}
        </tbody>
    </table>
    """,
    unsafe_allow_html=True,
)

# Khu vực tương tác nhanh: đánh dấu hoàn thành / xóa nhiệm vụ trong tháng đang xem
st.markdown("<div style='height:0.65rem'></div>", unsafe_allow_html=True)
month_prefix = f"{st.session_state.cal_year:04d}-{st.session_state.cal_month:02d}-"
month_tasks = [t for t in st.session_state.calendar_tasks if str(t.get("date", "")).startswith(month_prefix)]

with st.expander(f"🚀 Quản lý nhiệm vụ trong Tháng {st.session_state.cal_month}/{st.session_state.cal_year} ({len(month_tasks)} nhiệm vụ)", expanded=False):
    if not month_tasks:
        st.caption("Chưa có nhiệm vụ nào trong tháng này. Bấm **＋ Thêm nhiệm vụ** ở góc trên bên phải để thêm mới.")
    else:
        for t in sorted(month_tasks, key=lambda x: x["date"]):
            tid = t["id"]
            tot = max(1, int(t.get("total_count", 1)))
            dn = int(t.get("done_count", 0))
            is_done = dn >= tot
            c1, c2, c3 = st.columns([3.8, 1.1, 0.6], vertical_alignment="center")
            with c1:
                tags_txt = " · ".join(t.get("tags") or [])
                st.markdown(f"**{escape(t['title'])}** &nbsp; `{t['date']}` · *{escape(tags_txt)}*")
            with c2:
                btn_lbl = "🌟 Đã xong" if is_done else "Đánh dấu xong"
                if st.button(btn_lbl, key=f"toggle_{tid}", use_container_width=True):
                    t["total_count"] = tot
                    t["done_count"] = 0 if is_done else tot
                    save_calendar_tasks(st.session_state.calendar_tasks)
                    st.rerun()
            with c3:
                if st.button("✕", key=f"del_{tid}", use_container_width=True, help="Xóa nhiệm vụ"):
                    st.session_state.calendar_tasks = [
                        item for item in st.session_state.calendar_tasks if item["id"] != tid
                    ]
                    save_calendar_tasks(st.session_state.calendar_tasks)
                    st.rerun()