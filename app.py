import streamlit as st
from datetime import date, datetime, timedelta
import calendar
import plotly.graph_objects as go
import pandas as pd
import db

st.set_page_config(page_title="习惯打卡器", page_icon="📅", layout="wide")

db.init_db()

st.title("📅 习惯打卡器")
st.caption("每天进步一点点，养成好习惯！")

with st.sidebar:
    st.header("习惯管理")

    with st.expander("➕ 添加新习惯", expanded=False):
        with st.form("add_habit_form"):
            name = st.text_input("习惯名称", placeholder="比如：每天读书")
            freq_options = ["每天", "每周1次", "每周2次", "每周3次", "每周4次", "每周5次", "每周6次", "每周7次"]
            target_frequency = st.selectbox("目标频率", freq_options, index=0)
            start_date = st.date_input("开始日期", value=date.today())
            end_date = st.date_input("结束日期（可选）", value=None)
            submitted = st.form_submit_button("添加习惯")
            if submitted:
                if not name.strip():
                    st.error("请输入习惯名称")
                else:
                    end_str = end_date.isoformat() if end_date else None
                    db.add_habit(name.strip(), target_frequency, start_date.isoformat(), end_str)
                    st.success(f"已添加习惯：{name}")
                    st.rerun()

    st.subheader("📋 所有习惯")
    habits = db.get_all_habits()
    if not habits:
        st.info("还没有习惯，快去添加一个吧！")
    else:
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
                checked_today = db.has_checked_in_today(habit["id"])
                if checked_today:
                    st.markdown("✅")
                else:
                    if st.button("✓", key=f"quick_{habit['id']}", help="今日打卡"):
                        db.add_checkin(habit["id"])
                        st.rerun()
            with col3:
                if st.button("🗑️", key=f"delete_{habit['id']}", help="删除习惯"):
                    db.delete_habit(habit["id"])
                    if selected_habit_id == habit["id"]:
                        st.session_state["selected_habit_id"] = None
                    st.rerun()

        st.divider()
        st.caption(f"共 {len(habits)} 个习惯")

tab1, tab2 = st.tabs(["📊 打卡日历", "📈 习惯总览"])

with tab1:
    habits = db.get_all_habits()
    if not habits:
        st.info("请先在左侧添加一个习惯")
    else:
        selected_habit_id = st.session_state.get("selected_habit_id")
        if selected_habit_id is None:
            selected_habit_id = habits[0]["id"]
            st.session_state["selected_habit_id"] = selected_habit_id

        selected_habit = db.get_habit(selected_habit_id)
        if selected_habit:
            col_a, col_b, col_c = st.columns([3, 1, 1])
            with col_a:
                st.subheader(f"📌 {selected_habit['name']}")
                st.caption(f"目标频率：{selected_habit['target_frequency']} ｜ 开始：{selected_habit['start_date']}")
            with col_b:
                if db.has_checked_in_today(selected_habit_id):
                    st.success("今日已打卡 ✅")
                else:
                    if st.button("🔘 今日打卡", use_container_width=True, type="primary"):
                        db.add_checkin(selected_habit_id)
                        st.rerun()
            with col_c:
                st.metric("🔥 连续天数", f"{db.get_streak(selected_habit_id)} 天")

            st.divider()

            today = date.today()
            year = st.selectbox("选择年份", range(today.year - 2, today.year + 1), index=2)
            month = st.selectbox("选择月份", range(1, 13), index=today.month - 1)

            cal_data = db.get_calendar_data(selected_habit_id, year, month)

            z_data = []
            text_data = []
            hover_data = []
            week_labels = []

            for i, week in enumerate(cal_data["weeks"]):
                z_row = []
                text_row = []
                hover_row = []
                for day_info in week:
                    if day_info["in_month"]:
                        z_row.append(1 if day_info["checked"] else 0)
                    else:
                        z_row.append(None)
                    text_row.append(str(day_info["date"].day) if day_info["in_month"] else "")
                    status = "✅ 已打卡" if day_info["checked"] else "⭕ 未打卡"
                    hover_row.append(f"{day_info['date'].strftime('%Y-%m-%d')}<br>{status}")
                z_data.append(z_row)
                text_data.append(text_row)
                hover_data.append(hover_row)
                week_labels.append(f"第 {i + 1} 周")

            weekday_labels = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]

            colorscale = [
                [0.0, "rgb(240, 242, 246)"],
                [1.0, "rgb(34, 197, 94)"],
            ]

            fig = go.Figure(
                data=go.Heatmap(
                    z=z_data,
                    x=weekday_labels,
                    y=week_labels,
                    text=text_data,
                    hovertext=hover_data,
                    hovertemplate="%{hovertext}<extra></extra>",
                    texttemplate="%{text}",
                    colorscale=colorscale,
                    showscale=False,
                    xgap=3,
                    ygap=3,
                )
            )

            fig.update_layout(
                title=f"{year} 年 {month} 月打卡热力图",
                title_x=0.5,
                height=450,
                xaxis=dict(side="top"),
                yaxis=dict(autorange="reversed"),
                font=dict(size=14),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
            )

            st.plotly_chart(fig, use_container_width=True)

            st.divider()
            checkins = db.get_checkins(selected_habit_id)
            if checkins:
                st.subheader(f"📝 最近打卡记录（共 {len(checkins)} 次）")
                records = []
                for c in checkins[:30]:
                    records.append({
                        "日期": c["checkin_date"],
                        "打卡时间": datetime.fromisoformat(c["created_at"]).strftime("%H:%M:%S"),
                    })
                df = pd.DataFrame(records)
                st.dataframe(df, use_container_width=True, hide_index=True)
            else:
                st.info("还没有打卡记录，点击上方按钮开始吧！")

with tab2:
    st.subheader("📈 所有习惯总览")
    habits = db.get_all_habits()
    if not habits:
        st.info("请先在左侧添加习惯")
    else:
        total_habits = len(habits)
        checked_today_count = sum(1 for h in habits if db.has_checked_in_today(h["id"]))
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("习惯总数", f"{total_habits} 个")
        with col2:
            st.metric("今日已完成", f"{checked_today_count} / {total_habits}")
        with col3:
            if total_habits > 0:
                st.metric("今日完成率", f"{int(checked_today_count / total_habits * 100)}%")

        st.divider()

        for habit in habits:
            with st.container():
                col_name, col_streak, col_week, col_rate = st.columns([3, 1.5, 1.5, 3])
                with col_name:
                    st.markdown(f"### {habit['name']}")
                    st.caption(f"目标：{habit['target_frequency']}")
                with col_streak:
                    streak = db.get_streak(habit["id"])
                    st.metric("🔥 连续打卡", f"{streak} 天")
                with col_week:
                    freq = db.parse_frequency(habit["target_frequency"])
                    week_done = db.get_week_checkins(habit["id"])
                    week_target = freq["count"] if freq["type"] == "weekly" else 7
                    st.metric("📅 本周完成", f"{week_done} / {week_target}")
                with col_rate:
                    rate = db.get_completion_rate(habit["id"])
                    st.markdown(f"**完成率**：{int(rate * 100)}%")
                    st.progress(rate)

                if db.has_checked_in_today(habit["id"]):
                    st.success(f"✅ 今天已打卡")
                else:
                    if st.button(f"🔘 打卡「{habit['name']}」", key=f"overview_checkin_{habit['id']}"):
                        db.add_checkin(habit["id"])
                        st.rerun()

                st.divider()
