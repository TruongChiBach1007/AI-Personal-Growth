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
    .cal-check.missed {
        color: #fda4af;
        font-weight: 800;
    }
    .cal-task-card.missed {
        background: linear-gradient(135deg, rgba(127, 29, 29, 0.46) 0%, rgba(76, 17, 36, 0.62) 100%) !important;
        border: 1.5px solid rgba(251, 113, 133, 0.82) !important;
        border-left: 4px solid #fb7185 !important;
        box-shadow: 0 0 14px rgba(251, 113, 133, 0.28) !important;
    }
    .cal-task-card.missed .cal-task-title {
        color: #ffe4e6 !important;
    }
    .cal-badge-miss {
        display: inline-block;
        padding: 0.1rem 0.44rem;
        border-radius: 5px;
        background: rgba(244, 63, 94, 0.28);
        border: 1px solid rgba(251, 113, 133, 0.7);
        color: #fecdd3;
        font-size: 0.62rem;
        font-weight: 850;
        letter-spacing: 0.04em;
    }
    .cal-dur-pill {
        display: inline-block;
        padding: 0.1rem 0.4rem;
        border-radius: 5px;
        background: rgba(56, 189, 248, 0.16);
        color: #bae6fd;
        font-size: 0.63rem;
        font-weight: 700;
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
user = st.session_state.get("user") or {}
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
    saved_tasks = load_calendar_tasks(user)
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
    save_calendar_tasks(st.session_state.calendar_tasks, user)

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

# ---------------- Adaptive AI: Tự động giảm khối lượng khi miss quá nhiều trong tháng ----------------
def _apply_local_calendar_reduction(pct: int) -> int:
    """Giảm thời lượng/số đầu việc các nhiệm vụ thường sắp tới trên lịch local khi kích hoạt giảm tải."""
    if pct <= 0:
        return 0
    factor = (100 - pct) / 100.0
    changed = 0
    today_str = today.isoformat()
    for item in st.session_state.get("calendar_tasks", []):
        if str(item.get("date", "")) < today_str:
            continue
        tot = int(item.get("total_count", 1))
        dn = int(item.get("done_count", 0))
        if tot > 0 and dn >= tot:
            continue
        if "[Giảm tải" not in str(item.get("title", "")):
            item["title"] = f"{item.get('title', 'Nhiệm vụ')} [Giảm tải -{pct}%]"
        if item.get("estimated_minutes"):
            item["estimated_minutes"] = max(10, int(round(int(item["estimated_minutes"]) * factor / 5.0) * 5))
        if tot > 1:
            item["total_count"] = max(1, int(round(tot * factor)))
        changed += 1
    if changed > 0:
        save_calendar_tasks(st.session_state.calendar_tasks, user)
    return changed


try:
    monthly_health = (api.get_monthly_workload_health(lookback_days=30) if hasattr(api, "get_monthly_workload_health") else api._request("GET", "/planner/monthly-health?lookback_days=30")) or {}
except Exception:
    monthly_health = {}

# Cộng thêm các nhiệm vụ quá khứ bị lỡ trên lịch local trong 30 ngày qua
_win_start_iso = (today - timedelta(days=30)).isoformat()
_today_iso_mt = today.isoformat()
_local_past = [
    x for x in st.session_state.get("calendar_tasks", [])
    if _win_start_iso <= str(x.get("date", "")) < _today_iso_mt and not str(x.get("id", "")).startswith("api_")
]
_local_missed = sum(1 for x in _local_past if int(x.get("done_count", 0)) < max(1, int(x.get("total_count", 1))))

_api_missed = int(monthly_health.get("missed_count", 0))
_api_eval = int(monthly_health.get("total_evaluated", 0))
_total_missed_30d = _api_missed + _local_missed
_total_eval_30d = _api_eval + len(_local_past)
_miss_rate_30d = round((_total_missed_30d / _total_eval_30d) * 100, 1) if _total_eval_30d > 0 else 0.0
_is_overloaded_month = bool(monthly_health.get("triggered")) or (_total_missed_30d >= 3) or (_total_eval_30d > 0 and _miss_rate_30d >= 35.0)
_suggest_pct = int(monthly_health.get("reduction_percent") or (35 if (_miss_rate_30d >= 55 or _total_missed_30d >= 6) else 20))

with st.container(key="auto_throttle_monthly_panel", border=True):
    c_ai_l, c_ai_r = st.columns([3.4, 1.3], vertical_alignment="center")
    with c_ai_l:
        if _is_overloaded_month:
            st.markdown(
                f"#### ⚡ AI phát hiện quá tải trong 30 ngày qua — Khuyến nghị giảm {_suggest_pct}% khối lượng"
            )
            st.caption(
                f"Bạn đã lỡ **{_total_missed_30d}/{_total_eval_30d} nhiệm vụ** ({_miss_rate_30d:.0f}%). "
                "Hệ thống có thể tự động giảm thời lượng & mục tiêu các nhiệm vụ mềm sắp tới và **giữ nguyên 100% Hard Habit** để tránh bỏ cuộc."
            )
        else:
            st.markdown("#### 🛡️ Cơ chế AI Tự động Giảm tải Theo Tháng (Anti-Burnout)")
            st.caption(
                f"30 ngày qua bạn mới lỡ **{_total_missed_30d}/{_total_eval_30d} nhiệm vụ** ({_miss_rate_30d:.0f}%). "
                "Khi tỷ lệ miss đạt **≥ 35%** hoặc **≥ 3 nhiệm vụ**, AI sẽ tự động kích hoạt giảm 20–35% khối lượng nhiệm vụ mềm sắp tới."
            )
    with c_ai_r:
        btn_text = f"⚡ Tự động giảm tải -{_suggest_pct}%" if _is_overloaded_month else "⚡ Chạy giảm tải ngay"
        if st.button(btn_text, type="primary" if _is_overloaded_month else "secondary", key="btn_run_monthly_throttle", width="stretch"):
            with st.spinner("AI đang cân bằng lại khối lượng nhiệm vụ sắp tới…"):
                try:
                    adj_res = api.trigger_monthly_auto_adjust(lookback_days=30, force=True) if hasattr(api, "trigger_monthly_auto_adjust") else api._request("POST", "/planner/auto-adjust-monthly?lookback_days=30&force=true")
                except Exception as exc:
                    st.error(f"Không thể gọi AI giảm tải: {exc}")
                else:
                    pct_used = int(adj_res.get("reduction_percent") or _suggest_pct or 25)
                    local_cnt = _apply_local_calendar_reduction(pct_used)
                    st.session_state["monthly_throttle_result"] = {
                        "api": adj_res,
                        "local_adjusted": local_cnt,
                        "pct": pct_used,
                    }
                    st.rerun()

    if thr_res := st.session_state.get("monthly_throttle_result"):
        api_r = thr_res.get("api") or {}
        st.success(
            f"✅ {api_r.get('summary_message', 'Đã tự động giảm tải thành công!')} "
            + (f"(Đồng bộ giảm thêm {thr_res['local_adjusted']} nhiệm vụ trên lịch tháng)" if thr_res.get("local_adjusted") else "")
        )
        preview = api_r.get("adjusted_preview") or []
        if preview:
            with st.expander(f"Xem chi tiết {len(preview)} nhiệm vụ vừa được AI giảm tải", expanded=True):
                for item in preview:
                    st.markdown(
                        f"- **{escape(str(item.get('title', '')))}** (`{item.get('due_date', '')}`): "
                        f"`{item.get('before_minutes')}p → {item.get('after_minutes')}p` · "
                        f"Mục tiêu `{item.get('before_target')} → {item.get('after_target')} {item.get('unit', '')}`"
                    )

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
        c_d, c_m, c_n = st.columns([1.3, 1.0, 1.0])
        with c_d:
            task_date = st.date_input("Ngày thực hiện", value=default_date)
        with c_m:
            est_mins = st.number_input("Thời lượng (phút)", min_value=5, max_value=300, value=30, step=5)
        with c_n:
            total_steps = st.number_input("Số đầu việc nhỏ", min_value=1, max_value=20, value=1, step=1)
        selected_tags = st.multiselect(
            "Nhãn phân loại",
            options=TAG_OPTIONS,
            default=["Học tập"],
        )
        st.caption("Nhiệm vụ có ngày thực hiện trùng với hôm nay sẽ tự động hiển thị ở trang Nhiệm vụ hôm nay và hết hạn khi sang ngày mới.")
        submitted = st.form_submit_button("Lưu vào lịch", type="primary", width="stretch")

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
                "estimated_minutes": int(est_mins),
                "pin_today": False,
            }
        )
        save_calendar_tasks(st.session_state.calendar_tasks, user)
        st.session_state.cal_year = task_date.year
        st.session_state.cal_month = task_date.month
        st.rerun()


@st.dialog("🚀 Chèn dự án gấp (Deadline 30 ngày)")
def inject_project_dialog() -> None:
    st.caption(
        "AI sẽ tự chia dự án thành 4 pha kỹ thuật rải đều theo ngày, giữ nguyên 100% Hard Habit và tự động giảm 40% khối lượng các Task mềm để chống cháy lịch."
    )
    with st.form("inject_project_ui_form"):
        proj_title = st.text_input(
            "Tên dự án đột xuất",
            value="Hoàn thiện Đồ án AI Personal OS trong 30 ngày",
            placeholder="VD: Đồ án cuối kỳ, Dự án Web 30 ngày...",
        )
        c1, c2, c3 = st.columns(3)
        with c1:
            proj_pillar = st.selectbox(
                "Trụ cột",
                options=[(2, "📚 Trí tuệ & Tri thức"), (1, "💼 Tài chính & Sự nghiệp"), (3, "🏋️ Sức khỏe"), (4, "🤝 Gia đình")],
                format_func=lambda x: x[1],
            )
        with c2:
            proj_hours = st.number_input("Tổng giờ ước tính", min_value=5, max_value=300, value=45, step=5)
        with c3:
            proj_days = st.number_input("Deadline (ngày)", min_value=3, max_value=180, value=30, step=1)
        auto_throttle = st.checkbox(
            "⚡ Tự động giảm 40% các Task mềm (giữ nguyên 100% Hard Habit)",
            value=True,
        )
        submitted = st.form_submit_button("🚀 Chèn dự án & Cân bằng lịch ngay", type="primary", width="stretch")

    if submitted:
        if not proj_title.strip():
            st.warning("Vui lòng nhập tên dự án.")
            return
        with st.spinner("AI đang phân rã 4 pha kỹ thuật & giảm tải 40% task mềm…"):
            try:
                res = api._request(
                    "POST",
                    "/planner/inject-project",
                    json={
                        "pillar_id": int(proj_pillar[0]),
                        "project_title": proj_title.strip(),
                        "total_estimated_hours": float(proj_hours),
                        "deadline_days": int(proj_days),
                        "auto_throttle_elastic_tasks": bool(auto_throttle),
                    },
                )
            except Exception as exc:
                st.error(f"Không thể chèn dự án: {exc}")
                return

        # Đồng bộ trực quan ngay lên Lịch Tháng & lưu lại chi tiết trước -> sau
        local_reduced_details = []
        if auto_throttle:
            today_str_inj = today.isoformat()
            for item in st.session_state.get("calendar_tasks", []):
                if str(item.get("date", "")) < today_str_inj:
                    continue
                tot_i = int(item.get("total_count", 1))
                dn_i = int(item.get("done_count", 0))
                if tot_i > 0 and dn_i >= tot_i:
                    continue
                orig_t = str(item.get("title", "Nhiệm vụ"))
                old_m = int(item.get("estimated_minutes") or 30)
                new_m = max(10, int(round(old_m * 0.6 / 5.0) * 5))
                item["estimated_minutes"] = new_m
                if "[Giảm tải" not in orig_t:
                    item["title"] = f"{orig_t} [Giảm tải -40%]"
                local_reduced_details.append({
                    "title": orig_t,
                    "due_date": str(item.get("date", "")),
                    "before_minutes": old_m,
                    "after_minutes": new_m,
                    "before_target": tot_i,
                    "after_target": max(1, int(round(tot_i * 0.6))) if tot_i > 1 else tot_i,
                    "unit": "việc",
                })
                if tot_i > 1:
                    item["total_count"] = max(1, int(round(tot_i * 0.6)))
        local_reduced = len(local_reduced_details)
        daily_proj_mins = max(30, int(round((float(proj_hours) * 60.0) / max(1, int(proj_days)) / 5.0) * 5))
        phases = [
            "Pha 1: Khởi động & thiết kế kiến trúc",
            "Pha 2: Phát triển tính năng lõi",
            "Pha 3: Tích hợp & kiểm thử",
        ]
        for d_off in range(3):
            d_iso = (today + timedelta(days=d_off)).isoformat()
            st.session_state.calendar_tasks.append(
                {
                    "id": f"proj_{d_off}_{today.isoformat()}_{len(st.session_state.calendar_tasks)}",
                    "date": d_iso,
                    "title": f"🚀 {proj_title.strip()[:38]} ({phases[d_off][:18]}…)",
                    "description": f"{phases[d_off]} — Dự án gấp {int(proj_days)} ngày ({int(proj_hours)}h).",
                    "tags": ["Deadline", "Công việc"],
                    "done_count": 0,
                    "total_count": 1,
                    "estimated_minutes": daily_proj_mins,
                    "pin_today": False,
                }
            )
        save_calendar_tasks(st.session_state.calendar_tasks, user)
        st.session_state["inject_project_result"] = {
            "api": res or {},
            "title": proj_title.strip(),
            "local_reduced": local_reduced,
            "local_reduced_details": local_reduced_details,
            "daily_mins": daily_proj_mins,
        }
        st.rerun()


if inj_res := st.session_state.get("inject_project_result"):
    api_inj = inj_res.get("api") or {}
    msg_inj = api_inj.get("message") or api_inj.get("rebalancing_summary") or (
        f"Đã chèn dự án '{inj_res.get('title', '')}' (~{inj_res.get('daily_mins', 90)} phút/ngày), "
        "bảo vệ 100% Hard Habit và tự động giảm 40% các Task mềm trong 30 ngày!"
    )
    with st.container(border=True):
        st.success(f"🚀 **Chèn dự án thành công!** {msg_inj}")

        api_throttled = list(api_inj.get("throttled_details") or [])
        local_throttled = list(inj_res.get("local_reduced_details") or [])
        all_throttled = api_throttled + local_throttled
        all_protected = list(api_inj.get("protected_details") or [])

        det_l, det_r = st.columns(2, gap="medium")
        with det_l:
            st.markdown(f"##### 📉 Đã tự động giảm tải -40% ({len(all_throttled)} nhiệm vụ mềm)")
            if all_throttled:
                for it in all_throttled[:8]:
                    st.markdown(
                        f"- **{escape(str(it.get('title', '')))}** (`{it.get('due_date', '')}`): "
                        f"⏳ `{it.get('before_minutes')}p → {it.get('after_minutes')}p` "
                        f"· Chỉ tiêu `{it.get('before_target')} → {it.get('after_target')} {it.get('unit', '')}`"
                    )
            else:
                st.caption("Không có nhiệm vụ mềm nào trong 30 ngày tới cần giảm.")
        with det_r:
            st.markdown(f"##### 🛡️ Giữ nguyên 100% không bị cắt ({api_inj.get('hard_habits_protected', len(all_protected))} Hard Habit)")
            if all_protected:
                for hp in all_protected[:8]:
                    st.markdown(
                        f"- 📌 **{escape(str(hp.get('title', '')))}** (`{hp.get('due_date', '')}`): "
                        f"⏳ `{hp.get('estimated_minutes')}p` *(Giữ nguyên 100%)*"
                    )
            else:
                st.caption("Chưa có Hard Habit nào trong 30 ngày tới.")

        l1, l2, l3 = st.columns([1.4, 1.4, 0.8])
        with l1:
            st.page_link("pages/Dashboard.py", label="Xem ngay ở Nhiệm vụ hôm nay →", icon="🚀", width="stretch")
        with l2:
            st.page_link("pages/Goal_Hierarchy.py", label="Xem 4 pha ở Mục tiêu 4 cấp →", icon="🌌", width="stretch")
        with l3:
            if st.button("Đóng thông báo", key="btn_close_inj_banner", width="stretch"):
                st.session_state.pop("inject_project_result", None)
                st.rerun()

# Thanh tiêu đề lịch: "📅 Tháng 12, 2026" bên trái | "🚀 Chèn dự án gấp", "+ Thêm nhiệm vụ", "Hôm nay", "<", ">" bên phải
nav_left, nav_proj, nav_add, nav_today, nav_prev, nav_next = st.columns([2.9, 1.35, 1.25, 0.8, 0.42, 0.42], vertical_alignment="center")
with nav_left:
    st.markdown(
        f'<div class="cal-title-row">🌙 Tháng {st.session_state.cal_month}, {st.session_state.cal_year}</div>',
        unsafe_allow_html=True,
    )
with nav_proj:
    if st.button("🚀 Chèn dự án gấp", type="secondary", width="stretch", key="btn_open_inject_proj", help="Chèn dự án đột xuất 30 ngày & tự giảm 40% task mềm"):
        inject_project_dialog()
with nav_add:
    if st.button("＋ Thêm nhiệm vụ", type="primary", width="stretch", key="btn_open_add_task"):
        add_task_dialog()
with nav_today:
    if st.button("Hôm nay", width="stretch", key="btn_cal_today"):
        st.session_state.cal_year = today.year
        st.session_state.cal_month = today.month
        st.rerun()
with nav_prev:
    if st.button("‹", width="stretch", key="btn_cal_prev"):
        if st.session_state.cal_month == 1:
            st.session_state.cal_month = 12
            st.session_state.cal_year -= 1
        else:
            st.session_state.cal_month -= 1
        st.rerun()
with nav_next:
    if st.button("›", width="stretch", key="btn_cal_next"):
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
            tot = int(task.get("total_count", 1))
            dn = int(task.get("done_count", 0))
            is_done_t = (tot > 0 and dn >= tot) or bool(task.get("completed"))
            is_missed_t = (d_obj < today) and (not is_done_t)
            mins_t = int(task.get("estimated_minutes") or 0)

            miss_badge = '<span class="cal-badge-miss">⚠ MISS</span>' if is_missed_t else ""
            dur_badge = f'<span class="cal-dur-pill">⏳ {mins_t}p</span>' if mins_t > 0 else ""
            tags_html = miss_badge + dur_badge + "".join(
                f'<span class="cal-tag {TAG_STYLE_MAP.get(str(tag), "cal-tag-purple")}">{escape(str(tag))}</span>'
                for tag in (task.get("tags") or [])
            )
            check_html = ""
            if is_missed_t:
                check_html = f'<div class="cal-check missed">✕ Bị lỡ ({dn}/{max(1, tot)})</div>'
            elif tot > 0:
                chk_cls = "cal-check done" if is_done_t else "cal-check"
                chk_icon = "☑" if is_done_t else "☐"
                check_html = f'<div class="{chk_cls}">{chk_icon} {dn}/{tot}</div>'

            card_cls = "cal-task-card missed" if is_missed_t else "cal-task-card"
            day_cards.append(
                f'<div class="{card_cls}">'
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
                is_miss_row = (str(t.get("date", "")) < today.isoformat()) and (not is_done)
                miss_prefix = "🔴 **[MISS]** " if is_miss_row else ""
                dur_txt = f" · ⏳ `{int(t['estimated_minutes'])}p`" if int(t.get("estimated_minutes") or 0) > 0 else ""
                st.markdown(f"{miss_prefix}**{escape(t['title'])}** &nbsp; `{t['date']}`{dur_txt} · *{escape(tags_txt)}*")
            with c2:
                btn_lbl = "🌟 Đã xong" if is_done else "Đánh dấu xong"
                if st.button(btn_lbl, key=f"toggle_{tid}", width="stretch"):
                    t["total_count"] = tot
                    t["done_count"] = 0 if is_done else tot
                    save_calendar_tasks(st.session_state.calendar_tasks, user)
                    st.rerun()
            with c3:
                if st.button("✕", key=f"del_{tid}", width="stretch", help="Xóa nhiệm vụ"):
                    st.session_state.calendar_tasks = [
                        item for item in st.session_state.calendar_tasks if item["id"] != tid
                    ]
                    save_calendar_tasks(st.session_state.calendar_tasks, user)
                    st.rerun()
