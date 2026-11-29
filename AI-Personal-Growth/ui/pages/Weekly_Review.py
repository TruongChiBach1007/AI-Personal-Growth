from datetime import date, timedelta

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Weekly Review · AI Personal OS", page_icon="📈", layout="wide")

from ui import flatten_goal_tree, page_heading, require_login, setup_page

setup_page()
page_heading(
    "WEEKLY REVIEW",
    "Đánh giá 7 ngày qua",
    "Tỷ lệ hoàn thành, cột mốc trễ và nhận xét giúp bạn điều chỉnh tuần tới.",
)

if not require_login():
    st.stop()

api = st.session_state.api_client
today = date.today()
week_start, week_end = today - timedelta(days=6), today

try:
    trees = api.get_goal_trees()
except Exception as exc:
    st.error(f"Không tải được dữ liệu tuần: {exc}")
    st.stop()

flat = flatten_goal_tree(trees)

# Tổng hợp số liệu tuần từ cây mục tiêu (tạm thời tính ở client; xem ghi chú bên dưới).
tasks_in_week = []
for _, node in flat:
    for t in node.get("tasks", []):
        try:
            due = date.fromisoformat(str(t.get("due_date")))
        except ValueError:
            continue
        if week_start <= due <= week_end:
            tasks_in_week.append({**t, "due": due})

total = len(tasks_in_week)
done = sum(1 for t in tasks_in_week if t.get("status") == "completed")
completion_rate = (done / total * 100) if total else 0.0
delayed_milestones = sum(
    1
    for _, node in flat
    if node.get("level") in ("month", "week")
    and node.get("deadline")
    and date.fromisoformat(str(node["deadline"])) < week_end
    and float(node.get("progress_percent", 0)) < 100
)

m1, m2, m3 = st.columns(3, gap="medium")
m1.metric("Tỷ lệ hoàn thành", f"{completion_rate:.0f}%", f"{done}/{total} nhiệm vụ")
m2.metric("Cột mốc quá hạn", f"{delayed_milestones}")
m3.metric("Số ngày có việc", f"{len({t['due'] for t in tasks_in_week})}/7")

st.markdown("### Hoàn thành theo ngày")
if tasks_in_week:
    by_day = pd.DataFrame(
        [
            {
                "Ngày": (week_start + timedelta(days=i)).strftime("%d/%m"),
                "Hoàn thành": sum(1 for t in tasks_in_week
                                  if t["due"] == week_start + timedelta(days=i) and t.get("status") == "completed"),
                "Tổng": sum(1 for t in tasks_in_week if t["due"] == week_start + timedelta(days=i)),
            }
            for i in range(7)
        ]
    ).set_index("Ngày")
    st.bar_chart(by_day)
else:
    st.info("Tuần này chưa có nhiệm vụ nào được ghi nhận.")

st.markdown("### Phân tích nguyên nhân chưa hoàn thành")
st.info(
    "Chưa có dữ liệu lý do chưa hoàn thành và tỷ lệ có bằng chứng từ cây mục tiêu. "
    "Cần bổ sung hai trường này vào /goals/tree (Duy/Bách) để hiển thị đầy đủ."
)

st.markdown("### Nhận xét và gợi ý")
if st.button("Tạo nhận xét tuần", type="primary"):
    metrics = {
        "week_start": week_start.isoformat(),
        "week_end": week_end.isoformat(),
        "completion_rate": round(completion_rate, 1),
        "delayed_milestones_count": int(delayed_milestones),
        "evidence_coverage_rate": 0.0,
        "reasons_breakdown": {},
        "pillar_progress": {},
    }
    try:
        with st.spinner("Đang viết nhận xét…"):
            review = api.get_weekly_review_ai(metrics)
    except Exception as exc:
        st.error(f"Không tạo được nhận xét: {exc}. Bạn vẫn có thể xem số liệu ở trên.")
    else:
        st.write(review.get("summary", ""))
        if review.get("insights"):
            st.markdown("**Nhận định**")
            for item in review["insights"]:
                st.write(f"– {item}")
        if review.get("next_week_suggestions"):
            st.markdown("**Gợi ý tuần tới**")
            for item in review["next_week_suggestions"]:
                st.write(f"– {item}")