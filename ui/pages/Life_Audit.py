import streamlit as st
from ui import page_heading, require_login, setup_page

st.set_page_config(page_title="Life Audit · AI Personal OS", page_icon="🧭", layout="wide")
setup_page()
page_heading(
    "LIFE AUDIT",
    "Đánh giá 4 trụ cột",
    "Chấm điểm hiện trạng, nêu khoảng trống và chọn trọng tâm cho giai đoạn này.",
)

if not require_login():
    st.stop()

api = st.session_state.api_client
GROUPS = {"focus": "Trọng tâm", "maintain": "Duy trì", "develop": "Phát triển"}

try:
    pillars = api.get_pillars()
except Exception as exc:
    st.error(f"Không tải được danh mục trụ cột: {exc}")
    st.stop()

with st.form("life_audit_form"):
    rows = []
    for p in pillars:
        st.subheader(p["name"])
        st.caption(p.get("description", ""))
        c1, c2 = st.columns([1, 2])
        with c1:
            score = st.slider("Điểm hiện tại (1–10)", 1, 10, 5, key=f"score_{p['id']}")
            group = st.radio(
                "Ưu tiên", list(GROUPS), format_func=GROUPS.get,
                horizontal=True, key=f"group_{p['id']}",
            )
        with c2:
            state = st.text_area("Hiện trạng", key=f"state_{p['id']}",
                                 placeholder="Bạn đang làm gì ở lĩnh vực này?")
            gap = st.text_area("Khoảng trống", key=f"gap_{p['id']}",
                               placeholder="Điều gì còn thiếu?")
        rows.append({
            "pillar_id": p["id"],
            "score": score,
            "current_state": state.strip(),
            "gap": gap.strip(),
            "priority_group": group,
        })
    submitted = st.form_submit_button("Lưu Life Audit", type="primary")

if submitted:
    if any(not r["current_state"] for r in rows):
        st.error("Vui lòng nhập hiện trạng cho cả 4 trụ cột.")
    else:
        try:
            result = api.save_life_audit({"items": rows})
        except Exception as exc:
            st.error(f"Không lưu được Life Audit: {exc}")
        else:
            st.success("Đã lưu Life Audit.")
            for w in result.get("warnings", []):
                st.warning(w)
            summary = result.get("summary", {})
            col1, col2 = st.columns(2)
            with col1:
                st.markdown("**Điểm mạnh**")
                for s in summary.get("strengths", []):
                    st.write(f"• {s}")
            with col2:
                st.markdown("**Khoảng trống cần chú ý**")
                for g in summary.get("gaps_at_risk", []):
                    st.write(f"• {g}")