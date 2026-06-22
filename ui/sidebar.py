import streamlit as st

from config import FREQ_OPTIONS
from repository import HabitRepository, CheckinRepository
import date_utils


def render():
    st.header("习惯管理")

    with st.expander("➕ 添加新习惯", expanded=False):
        with st.form("add_habit_form"):
            name = st.text_input("习惯名称", placeholder="比如：每天读书")
            target_frequency = st.selectbox("目标频率", FREQ_OPTIONS, index=0)
            start_date = st.date_input("开始日期", value=date_utils.today())
            end_date = st.date_input("结束日期（可选）", value=None)
            submitted = st.form_submit_button("添加习惯")
            if submitted:
                if not name.strip():
                    st.error("请输入习惯名称")
                else:
                    end_str = end_date.isoformat() if end_date else None
                    HabitRepository.add(name.strip(), target_frequency, start_date.isoformat(), end_str)
                    st.success(f"已添加习惯：{name}")
                    st.rerun()

    st.subheader("📋 所有习惯")
    habits = HabitRepository.get_all()
    if not habits:
        st.info("还没有习惯，快去添加一个吧！")
        return

    selected_habit_id = st.session_state.get("selected_habit_id")
    if selected_habit_id is None and habits:
        selected_habit_id = habits[0]["id"]

    for habit in habits:
        col1, col2, col3 = st.columns([5, 1, 1])
        with col1:
            is_selected = habit["id"] == selected_habit_id
            btn_label = f"📌 {habit['name']}" if is_selected else habit["name"]
            if st.button(btn_label, key=f"select_{habit['id']}", use_container_width=True):
                st.session_state["selected_habit_id"] = habit["id"]
                st.rerun()
        with col2:
            checked_today = CheckinRepository.has_checked_today(habit["id"])
            if checked_today:
                st.markdown("✅")
            else:
                if st.button("✓", key=f"quick_{habit['id']}", help="今日打卡"):
                    CheckinRepository.add(habit["id"])
                    st.rerun()
        with col3:
            if st.button("🗑️", key=f"delete_{habit['id']}", help="删除习惯"):
                HabitRepository.delete(habit["id"])
                if selected_habit_id == habit["id"]:
                    st.session_state["selected_habit_id"] = None
                st.rerun()

    st.divider()
    st.caption(f"共 {len(habits)} 个习惯")
