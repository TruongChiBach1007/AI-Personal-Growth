import streamlit as st

st.set_page_config(page_title="Life Audit · AI Personal OS", page_icon="🔭", layout="wide")

from ui import (
    PILLAR_QUIZ_BANK,
    PRIORITY_GROUP_LABELS,
    page_heading,
    require_login,
    resolve_quiz_key,
    setup_page,
)

setup_page()
page_heading(
    "LIFE AUDIT & PRIORITY WEIGHTS",
    "Đánh giá & Xếp thứ tự ưu tiên 4 trụ cột",
    "Chọn nhanh hiện trạng và mức độ ưu tiên bằng trắc nghiệm. AI sẽ tự động ưu tiên phân bổ nhiều thời gian và năng lực hơn cho trụ cột Trọng tâm của bạn.",
)

if not require_login():
    st.stop()

api = st.session_state.api_client

try:
    pillars = api.get_pillars()
    latest_audit_data = api.get_latest_life_audit()
except Exception as exc:
    st.error(f"Không tải được dữ liệu Life Audit: {exc}")
    st.stop()

existing_by_pid = {
    b["pillar_id"]: b for b in (latest_audit_data.get("pillar_budgets") or [])
}
daily_limit_min = int(latest_audit_data.get("daily_limit_minutes") or 180)

# Hiển thị phân bổ thời gian hiện tại nếu đã có Life Audit
if latest_audit_data.get("has_completed_audit") and existing_by_pid:
    with st.container(border=True):
        st.markdown("#### ⚡ Tỷ trọng thời gian & năng lực AI đang phân bổ theo ưu tiên của bạn")
        cols = st.columns(min(4, len(existing_by_pid)))
        for col, b in zip(cols, list(existing_by_pid.values())[:4]):
            col.metric(
                label=b["pillar_name"],
                value=f"{b['recommended_daily_minutes']} phút/ngày",
                delta=f"{b['share_percent']}% quỹ giờ · Điểm {b['score']}/10",
            )

rows = []
grid_cols = st.columns(2, gap="large")

for idx, p in enumerate(pillars):
    pid = p["id"]
    qkey = resolve_quiz_key(p)
    bank = PILLAR_QUIZ_BANK[qkey]
    prev = existing_by_pid.get(pid, {})

    with grid_cols[idx % 2]:
        with st.container(border=True):
            st.markdown(f"### {bank['icon']} {p['name']}")
            st.caption(p.get("description", ""))

            prio_keys = list(PRIORITY_GROUP_LABELS.keys())
            default_prio = prev.get("priority_group", "focus" if idx == 0 else "develop")
            picked_prio = st.segmented_control(
                "Mức độ ưu tiên giai đoạn này",
                options=prio_keys,
                default=default_prio if default_prio in prio_keys else "develop",
                format_func=lambda k: PRIORITY_GROUP_LABELS[k],
                key=f"audit_prio_{pid}",
            ) or "develop"

            state_labels = [s[0] for s in bank["states"]]
            state_scores = {s[0]: s[1] for s in bank["states"]}
            prev_state = prev.get("current_state", "")
            default_state_idx = state_labels.index(prev_state) if prev_state in state_labels else min(1, len(state_labels) - 1)
            picked_state = st.radio(
                "Hiện trạng thực tế của bạn",
                options=state_labels,
                index=default_state_idx,
                key=f"audit_state_{pid}",
            )

            gap_options = bank["gaps"]
            prev_gap = prev.get("gap", "")
            default_gap_idx = gap_options.index(prev_gap) if prev_gap in gap_options else 0
            picked_gap = st.selectbox(
                "Mục tiêu cải thiện trọng tâm",
                options=gap_options,
                index=default_gap_idx,
                key=f"audit_gap_{pid}",
            )

            extra_note = st.text_input(
                "Ghi chú riêng thêm (tùy chọn)",
                value="" if prev_gap in gap_options or not prev_gap else prev_gap,
                placeholder="Nhập thêm nếu bạn có mục tiêu cụ thể khác...",
                key=f"audit_extra_{pid}",
            )

            rows.append(
                {
                    "pillar_id": pid,
                    "score": state_scores.get(picked_state, int(prev.get("score") or 6)),
                    "current_state": picked_state,
                    "gap": extra_note.strip() or picked_gap,
                    "priority_group": picked_prio,
                }
            )

if st.button("💾 Lưu thứ tự ưu tiên & Cập nhật trọng số cho AI", type="primary", width="stretch"):
    try:
        result = api.save_life_audit({"items": rows})
        refreshed_profile = api.get_profile()
        if st.session_state.get("user"):
            st.session_state.user.update(refreshed_profile)
    except Exception as exc:
        st.error(f"Không lưu được Life Audit: {exc}")
    else:
        st.success("✓ Đã cập nhật thứ tự ưu tiên 4 trụ cột! AI Chuyên gia sẽ tự động phân bổ thời gian theo trọng số mới.")
        st.rerun()
