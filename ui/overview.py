import streamlit as st

from repository import HabitRepository, CheckinRepository
from analytics import StreakCalculator, ProgressCalculator, WeeklyReportGenerator


def render():
    st.subheader("📈 所有习惯总览")
    habits = HabitRepository.get_all()
    if not habits:
        st.info("请先在左侧添加习惯")
        return

    total, checked, _, rate = ProgressCalculator.overall_stats()
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("习惯总数", f"{total} 个")
    with col2:
        st.metric("今日已完成", f"{checked} / {total}")
    with col3:
        st.metric("今日完成率", f"{int(rate * 100)}%")

    st.divider()

    st.subheader("🎯 习惯打卡卡片")
    for habit in habits:
        _render_habit_card(habit)


def _render_habit_card(habit):
    hid = habit["id"]
    with st.container():
        col_name, col_streak, col_week, col_rate = st.columns([3, 1.8, 1.5, 3])
        with col_name:
            longest = StreakCalculator.longest(hid)
            ms_icon, ms_name = StreakCalculator.milestone(hid)
            title_parts = [f"### {habit['name']}"]
            if ms_icon:
                title_parts.append(f"{ms_icon}")
            st.markdown(" ".join(title_parts))
            caption_parts = [f"目标：{habit['target_frequency']}"]
            if ms_name:
                caption_parts.append(f"🏅 成就：{ms_name}")
            st.caption(" ｜ ".join(caption_parts))

        with col_streak:
            current = StreakCalculator.current(hid)
            longest = StreakCalculator.longest(hid)
            st.markdown(f"**🔥 当前连续**：{current} 天")
            st.markdown(f"**🏆 最长连续**：{longest} 天")

        with col_week:
            week_done = ProgressCalculator.week_done(hid)
            week_target = ProgressCalculator.week_target(hid)
            st.metric("📅 本周完成", f"{week_done} / {week_target}")

        with col_rate:
            rate = ProgressCalculator.completion_rate(hid)
            pct = int(rate * 100)
            st.markdown(f"**完成率**：{pct}%")
            st.progress(rate)

        checked_today = CheckinRepository.has_checked_today(hid)
        need_warn, warn_msg = ProgressCalculator.needs_warning(hid)
        if need_warn:
            st.warning(warn_msg)
        elif checked_today:
            st.success(f"✅ 今天已打卡")
        else:
            if st.button(f"🔘 打卡「{habit['name']}」", key=f"overview_checkin_{hid}"):
                CheckinRepository.add(hid)
                st.rerun()

        st.divider()
