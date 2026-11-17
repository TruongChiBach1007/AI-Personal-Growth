import streamlit as st

st.set_page_config(
    page_title="Theo dõi 30 ngày · AI Personal OS",
    page_icon="📅",
    layout="wide",
    initial_sidebar_state="expanded",
)

from ui import page_heading, setup_page

setup_page()
page_heading("CONSISTENCY TRACKER", "Theo dõi 30 ngày", "Mỗi ô là một ngày. Sắc độ thể hiện mức độ hoàn thành kế hoạch của ngày đó.")

try:
    tracker_data = st.session_state.api_client.get_monthly_tracker_data()
except Exception as exc:
    st.error(f"Không thể tải dữ liệu theo dõi: {exc}")
    st.stop()

days = tracker_data.get("days", [])
monthly_avg = max(0.0, min(100.0, float(tracker_data.get("monthly_average", 0))))
rates = [max(0.0, min(100.0, float(item.get("completion_rate", 0)))) for item in days]
perfect_days = sum(1 for rate in rates if rate >= 100)
active_days = sum(1 for rate in rates if rate > 0)

m1, m2, m3 = st.columns(3, gap="medium")
m1.metric("Hoàn thành trung bình", f"{monthly_avg:.1f}%")
m2.metric("Ngày hoàn thành 100%", f"{perfect_days} ngày")
m3.metric("Ngày có tiến độ", f"{active_days}/{len(days)} ngày")

st.markdown('<div class="section-heading"><span class="section-dot"></span><h2 style="margin:0">Bản đồ tiến độ</h2></div>', unsafe_allow_html=True)
st.caption("Màu sắc giúp bạn nhận ra nhịp độ thực hiện trong tháng mà không cần đọc từng dòng số liệu.")

legend = st.columns(5)
legend_items = [
    ("#eef0f5", "0% · Chưa bắt đầu"),
    ("#fbe9e8", "1–40% · Khởi động"),
    ("#fff2d7", "41–70% · Đang tiến bộ"),
    ("#e7efff", "71–99% · Gần hoàn tất"),
    ("#dff5eb", "100% · Hoàn thành"),
]
for col, (color, label) in zip(legend, legend_items):
    with col:
        st.markdown(f'<div class="legend-item"><span class="legend-swatch" style="background:{color}"></span>{label}</div>', unsafe_allow_html=True)


def day_colors(rate: float):
    if rate <= 0:
        return "#eef0f5", "#626a80"
    if rate <= 40:
        return "#fbe9e8", "#a34e54"
    if rate <= 70:
        return "#fff2d7", "#94651d"
    if rate < 100:
        return "#e7efff", "#3d64aa"
    return "#dff5eb", "#167456"

st.markdown("<br>", unsafe_allow_html=True)
if not days:
    with st.container(border=True):
        st.info("Chưa có dữ liệu theo dõi cho tháng này.")
else:
    # A seven-column rhythm makes the month easier to scan on desktop.
    for start in range(0, len(days), 7):
        cols = st.columns(7, gap="small")
        for col, day_info in zip(cols, days[start:start + 7]):
            day_num = day_info.get("day", start + 1)
            rate = max(0.0, min(100.0, float(day_info.get("completion_rate", 0))))
            background, foreground = day_colors(rate)
            with col:
                st.markdown(
                    f'<div class="calendar-day" style="background:{background};color:{foreground}">'
                    f'<div class="calendar-day-number">NGÀY {day_num}</div>'
                    f'<div class="calendar-day-rate">{rate:.0f}%</div></div>',
                    unsafe_allow_html=True,
                )

st.markdown("<br>", unsafe_allow_html=True)
with st.container(border=True):
    st.markdown("### Tổng quan tháng")
    left, right = st.columns([1, 2.6], vertical_alignment="center")
    with left:
        st.markdown(f'<div class="goal-level"><div class="goal-level-kicker">MONTHLY AVERAGE</div><div class="goal-level-value">{monthly_avg:.1f}%</div><div style="color:#6550cb;font-size:.76rem;font-weight:700">Mức hoàn thành trung bình</div></div>', unsafe_allow_html=True)
    with right:
        st.markdown("**Tiến độ tích lũy**")
        st.progress(monthly_avg / 100)
        st.caption(f"Trung bình bạn đã hoàn thành {monthly_avg:.1f}% kế hoạch mỗi ngày trong phạm vi dữ liệu hiện có.")
