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
            start_date = st.date_input("开始日期", value=db.get_local_today())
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

            today = db.get_local_today()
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

        st.subheader("📦 数据导出")
        ex_col1, ex_col2, ex_col3, ex_col4 = st.columns([2, 2, 1, 1])
        with ex_col1:
            export_start = st.date_input("起始日期", value=db.get_local_today() - timedelta(days=30), key="export_start")
        with ex_col2:
            export_end = st.date_input("结束日期", value=db.get_local_today(), key="export_end")
        with ex_col3:
            preset = st.selectbox("快速选择", ["自定义", "最近 7 天", "最近 30 天", "最近 90 天", "全部"], index=2, key="export_preset")
            if preset == "最近 7 天":
                export_start = db.get_local_today() - timedelta(days=7)
            elif preset == "最近 30 天":
                export_start = db.get_local_today() - timedelta(days=30)
            elif preset == "最近 90 天":
                export_start = db.get_local_today() - timedelta(days=90)
            elif preset == "全部":
                export_start = None
        with ex_col4:
            st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
            export_data = db.get_all_checkins_with_habits(export_start, export_end)
            df_export = pd.DataFrame(export_data)
            if len(df_export) == 0:
                st.download_button(
                    "📥 导出 CSV",
                    data="习惯名,目标频率,打卡日期,是否达标\n",
                    file_name=f"habit_checkins_{db.get_local_today().isoformat()}.csv",
                    mime="text/csv",
                    disabled=True,
                )
            else:
                csv_bytes = df_export.to_csv(index=False).encode("utf-8-sig")
                st.download_button(
                    f"📥 导出 CSV ({len(df_export)}条)",
                    data=csv_bytes,
                    file_name=f"habit_checkins_{db.get_local_today().isoformat()}.csv",
                    mime="text/csv",
                )

        st.divider()

        col_report1, col_report2 = st.columns([1, 5])
        with col_report1:
            generate_weekly = st.button("📝 生成本周报告", use_container_width=True)
        with col_report2:
            st.caption("统计本周（周一到周日）各习惯完成情况，对比上周变化并生成 Markdown 报告")
        if generate_weekly:
            today = db.get_local_today()
            week_monday, week_sunday = db.get_week_range(today)
            last_monday = week_monday - timedelta(days=7)
            last_sunday = week_sunday - timedelta(days=7)

            weekly_stats = []
            total_rate_sum = 0.0
            rate_count = 0
            best_habit = None
            worst_habit = None
            best_rate = -1
            worst_rate = 2

            for habit in habits:
                hid = habit["id"]
                freq = db.parse_frequency(habit["target_frequency"])
                if freq["type"] == "weekly":
                    week_target = freq["count"]
                else:
                    days_in_week = (min(today, week_sunday) - week_monday).days + 1
                    week_target = days_in_week

                week_done = db.get_week_checkins_for_date(hid, today)
                last_week_done = db.get_week_checkins_for_date(hid, last_monday)

                week_rate = week_done / max(week_target, 1)
                week_rate = min(week_rate, 1.0)
                total_rate_sum += week_rate
                rate_count += 1

                delta = week_done - last_week_done
                if delta > 0:
                    delta_str = f"↑ +{delta}"
                elif delta < 0:
                    delta_str = f"↓ {delta}"
                else:
                    delta_str = "→ 0"

                if week_rate > best_rate:
                    best_rate = week_rate
                    best_habit = habit["name"]
                if week_rate < worst_rate:
                    worst_rate = week_rate
                    worst_habit = habit["name"]

                weekly_stats.append({
                    "name": habit["name"],
                    "target": habit["target_frequency"],
                    "week_done": week_done,
                    "week_target": week_target,
                    "rate": week_rate,
                    "last_week_done": last_week_done,
                    "delta": delta,
                    "delta_str": delta_str,
                })

            avg_rate = total_rate_sum / max(rate_count, 1)

            if avg_rate >= 0.9:
                encouragement = "🔥 本周表现逆天！你已经脱胎换骨，继续保持这份状态，人生就是不断超越昨天的自己！"
            elif avg_rate >= 0.7:
                encouragement = "💪 太棒了！本周整体表现优秀，大部分习惯都在稳步坚持，你的自律正在雕刻未来的你。"
            elif avg_rate >= 0.5:
                encouragement = "🌱 不错的一周！已经超过一半的目标了，再加把劲，下周就是破茧成蝶的时刻。"
            elif avg_rate >= 0.3:
                encouragement = "🙂 这周虽然有些松懈，但你依然在路上。别和别人比，和昨天的自己比就好。下周我们重新出发！"
            else:
                encouragement = "💡 这周的坚持不太理想，但没关系——养成习惯本来就是螺旋上升的过程。不要自责，只需要下周一睁开眼的那个清晨，重新点下第一个打卡按钮就够了。"

            lines = []
            lines.append(f"# 📊 每周习惯报告（{week_monday.isoformat()} ~ {min(today, week_sunday).isoformat()}）")
            lines.append("")
            lines.append("## 📈 本周总览")
            lines.append("")
            lines.append(f"- **习惯总数**：{len(habits)} 个")
            lines.append(f"- **本周平均完成率**：{int(avg_rate * 100)}%")
            lines.append(f"- **本周之星 ⭐**：{best_habit}（完成率 {int(best_rate * 100)}%）")
            lines.append(f"- **需要加油 💪**：{worst_habit}（完成率 {int(worst_rate * 100)}%）")
            lines.append("")
            lines.append("## 📋 各习惯详情")
            lines.append("")
            lines.append("| 习惯 | 目标 | 本周完成 | 完成率 | 上周完成 | 周变化 |")
            lines.append("|------|------|----------|--------|----------|--------|")
            for s in weekly_stats:
                lines.append(f"| {s['name']} | {s['target']} | {s['week_done']}/{s['week_target']} | {int(s['rate']*100)}% | {s['last_week_done']} | {s['delta_str']} |")
            lines.append("")
            lines.append("## 🔮 本周对比上周")
            lines.append("")
            up = sum(1 for s in weekly_stats if s['delta'] > 0)
            down = sum(1 for s in weekly_stats if s['delta'] < 0)
            flat = sum(1 for s in weekly_stats if s['delta'] == 0)
            lines.append(f"- 进步习惯：{up} 个")
            lines.append(f"- 退步习惯：{down} 个")
            lines.append(f"- 持平习惯：{flat} 个")
            lines.append("")
            lines.append("## 💬 写给你的话")
            lines.append("")
            lines.append(f"> {encouragement}")
            lines.append("")
            report_md = "\n".join(lines)

            st.success("✅ 周报已生成！")
            with st.expander("查看周报", expanded=True):
                st.markdown(report_md)
            col_dl1, _ = st.columns([1, 5])
            with col_dl1:
                st.download_button(
                    "⬇️ 下载 Markdown",
                    data=report_md,
                    file_name=f"weekly_report_{week_monday.isoformat()}.md",
                    mime="text/markdown",
                )

        st.divider()

        milestones = [
            (100, "🏆", "100天坚持·脱胎换骨"),
            (30, "🥇", "30天坚持·习惯养成"),
            (7, "🎯", "7天坚持·初露锋芒"),
        ]

        def get_milestone(longest):
            for threshold, icon, name in milestones:
                if longest >= threshold:
                    return icon, name
            return None, None

        today = db.get_local_today()
        for habit in habits:
            with st.container():
                col_name, col_streak, col_week, col_rate = st.columns([3, 1.8, 1.5, 3])
                with col_name:
                    longest = db.get_longest_streak(habit["id"])
                    ms_icon, ms_name = get_milestone(longest)
                    title_parts = [f"### {habit['name']}"]
                    if ms_icon:
                        title_parts.append(f"{ms_icon}")
                    st.markdown(" ".join(title_parts))
                    caption_parts = [f"目标：{habit['target_frequency']}"]
                    if ms_name:
                        caption_parts.append(f"🏅 成就：{ms_name}")
                    st.caption(" ｜ ".join(caption_parts))

                with col_streak:
                    current = db.get_streak(habit["id"])
                    longest = db.get_longest_streak(habit["id"])
                    st.markdown(f"**🔥 当前连续**：{current} 天")
                    st.markdown(f"**🏆 最长连续**：{longest} 天")

                with col_week:
                    freq = db.parse_frequency(habit["target_frequency"])
                    week_done = db.get_week_checkins(habit["id"])
                    week_target = freq["count"] if freq["type"] == "weekly" else 7
                    st.metric("📅 本周完成", f"{week_done} / {week_target}")

                with col_rate:
                    rate = db.get_completion_rate(habit["id"])
                    st.markdown(f"**完成率**：{int(rate * 100)}%")
                    st.progress(rate)

                checked_today = db.has_checked_in_today(habit["id"])
                last_checkin = db.get_last_checkin_date(habit["id"])
                need_warning = False
                warning_msg = ""
                if not checked_today and last_checkin is not None:
                    freq = db.parse_frequency(habit["target_frequency"])
                    if freq["type"] == "daily":
                        expected_gap = 1
                    else:
                        expected_gap = max(7 / max(freq["count"], 1), 1)
                    threshold = expected_gap * 0.8
                    days_gap = (today - last_checkin).days
                    if days_gap >= threshold:
                        need_warning = True
                        warning_msg = f"⚠️ 快去打卡，别断了！（距上次打卡已过 {days_gap} 天）"

                if need_warning:
                    st.warning(warning_msg)
                elif checked_today:
                    st.success(f"✅ 今天已打卡")
                else:
                    if st.button(f"🔘 打卡「{habit['name']}」", key=f"overview_checkin_{habit['id']}"):
                        db.add_checkin(habit["id"])
                        st.rerun()

                st.divider()

