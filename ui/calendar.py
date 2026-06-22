import streamlit as st
import pandas as pd

from repository import HabitRepository, CheckinRepository
from analytics import StreakCalculator
from charts import CalendarHeatmap
import date_utils


def render():
    habits = HabitRepository.get_all()
    if not habits:
        st.info("请先在左侧添加一个习惯")
        return

    selected_habit_id = st.session_state.get("selected_habit_id")
    if selected_habit_id is None:
        selected_habit_id = habits[0]["id"]
        st.session_state["selected_habit_id"] = selected_habit_id

    selected_habit = HabitRepository.get_by_id(selected_habit_id)
    if not selected_habit:
        st.info("请先在左侧选择一个习惯")
        return

    col_a, col_b, col_c = st.columns([3, 1, 1])
    with col_a:
        st.subheader(f"📌 {selected_habit['name']}")
        st.caption(f"目标频率：{selected_habit['target_frequency']} ｜ 开始：{selected_habit['start_date']}")
    with col_b:
        if CheckinRepository.has_checked_today(selected_habit_id):
            st.success("今日已打卡 ✅")
        else:
            if st.button("🔘 今日打卡", use_container_width=True, type="primary"):
                CheckinRepository.add(selected_habit_id)
                st.rerun()
    with col_c:
        st.metric("🔥 连续天数", f"{StreakCalculator.current(selected_habit_id)} 天")

    st.divider()

    today = date_utils.today()
    year_options, month_options, y_idx, m_idx = CalendarHeatmap.year_month_options()
    col_y, col_m = st.columns(2)
    with col_y:
        year = st.selectbox("选择年份", year_options, index=y_idx)
    with col_m:
        month = st.selectbox("选择月份", month_options, index=m_idx)

    fig = CalendarHeatmap.build(selected_habit_id, year, month)
    st.plotly_chart(fig, use_container_width=True)

    st.divider()
    checkins = CheckinRepository.get_by_habit(selected_habit_id)
    if checkins:
        st.subheader(f"📝 最近打卡记录（共 {len(checkins)} 次）")
        records = []
        for c in checkins[:30]:
            records.append({
                "日期": c["checkin_date"],
                "打卡时间": date_utils.parse_datetime(c["created_at"]).strftime("%H:%M:%S"),
            })
        df = pd.DataFrame(records)
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("还没有打卡记录，点击上方按钮开始吧！")
