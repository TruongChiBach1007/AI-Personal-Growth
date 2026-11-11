import streamlit as st

st.set_page_config(page_title="Lịch sử kế hoạch · AI Personal OS", page_icon="🕘", layout="wide")

from ui import flatten_goal_tree, page_heading, require_login, setup_page

setup_page()
page_heading(
    "PLAN REVISIONS",
    "Lịch sử phiên bản mục tiêu",
    "Mỗi lần khóa hoặc điều chỉnh mục tiêu được ghi lại với lý do và thời điểm xác nhận.",
)

if not require_login():
    st.stop()

api = st.session_state.api_client
try:
    trees = api.get_goal_trees()
except Exception as exc:
    st.error(f"Không tải được danh sách mục tiêu: {exc}")
    st.stop()

flat = flatten_goal_tree(trees)
if not flat:
    st.info("Chưa có mục tiêu nào để xem lịch sử.")
    st.stop()

labels = {node["id"]: f"{'— ' * depth}{node.get('title', '')}" for depth, node in flat}
goal_id = st.selectbox("Chọn mục tiêu", list(labels), format_func=labels.get)
node = next(n for _, n in flat if n["id"] == goal_id)

c1, c2, c3 = st.columns(3)
c1.metric("Phiên bản hiện tại", f"v{node.get('version', 1)}")
c2.metric("Trạng thái", "Đã khóa" if node.get("is_locked") else "Chưa khóa")
c3.metric("Hạn chót", str(node.get("deadline", "—")))

try:
    revisions = api.get_goal_revisions(goal_id)
except Exception as exc:
    st.error(f"Không tải được lịch sử: {exc}")
    st.stop()

if not revisions:
    st.info("Mục tiêu này chưa có phiên bản nào được ghi nhận. Hãy khóa kế hoạch để lưu phiên bản gốc.")
else:
    st.markdown("### Các phiên bản (mới nhất trước)")
    for rev in sorted(revisions, key=lambda r: r.get("version", 0), reverse=True):
        confirmed = str(rev.get("confirmed_at", "")).replace("T", " ")[:16]
        with st.container(border=True):
            st.markdown(f"**Phiên bản v{rev.get('version', '?')}**")
            st.caption(f"Xác nhận lúc {confirmed or '—'}")
            st.write(f"Lý do: {rev.get('reason', '(không ghi)')}")