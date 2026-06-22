import streamlit as st

from config import PAGE_TITLE, PAGE_ICON, PAGE_LAYOUT
from repository import init_db
from ui import sidebar, calendar, overview, report

st.set_page_config(page_title=PAGE_TITLE, page_icon=PAGE_ICON, layout=PAGE_LAYOUT)

init_db()

st.title(f"{PAGE_ICON} {PAGE_TITLE}")
st.caption("每天进步一点点，养成好习惯！")

with st.sidebar:
    sidebar.render()

tab1, tab2 = st.tabs(["📊 打卡日历", "📈 习惯总览"])

with tab1:
    calendar.render()

with tab2:
    overview.render()

    st.divider()

    report.render_export_section()

    st.divider()

    report.render_report_section()
