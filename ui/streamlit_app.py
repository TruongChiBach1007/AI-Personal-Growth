import streamlit as st
import streamlit.components.v1 as components
import pathlib

st.set_page_config(page_title="AI Personal OS - Interactive Dashboard", layout="wide")

html_path = pathlib.Path(__file__).resolve().parent.parent / "app" / "static" / "index.html"
if html_path.exists():
    html_content = html_path.read_text(encoding="utf-8")
    # Point relative fetch calls to localhost:8001 if run via Streamlit
    html_content = html_content.replace('fetch("/', 'fetch("http://localhost:8001/')
    html_content = html_content.replace('fetch(\`/', 'fetch(\`http://localhost:8001/')
    components.html(html_content, height=1050, scrolling=True)
else:
    st.error("Không tìm thấy file giao diện app/static/index.html")
