import streamlit as st
import pandas as pd

from repository import HabitRepository, CheckinRepository
from analytics import WeeklyReportGenerator
import date_utils


def render_export_section():
    st.subheader("📦 数据导出")
    ex_col1, ex_col2, ex_col3, ex_col4 = st.columns([2, 2, 1, 1])
    with ex_col1:
        export_start = st.date_input(
            "起始日期",
            value=date_utils.sub_days(date_utils.today(), 30),
            key="export_start",
        )
    with ex_col2:
        export_end = st.date_input(
            "结束日期",
            value=date_utils.today(),
            key="export_end",
        )
    with ex_col3:
        preset = st.selectbox(
            "快速选择",
            ["自定义", "最近 7 天", "最近 30 天", "最近 90 天", "全部"],
            index=2,
            key="export_preset",
        )
        if preset == "最近 7 天":
            export_start = date_utils.sub_days(date_utils.today(), 7)
        elif preset == "最近 30 天":
            export_start = date_utils.sub_days(date_utils.today(), 30)
        elif preset == "最近 90 天":
            export_start = date_utils.sub_days(date_utils.today(), 90)
        elif preset == "全部":
            export_start = None
    with ex_col4:
        st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
        export_data = CheckinRepository.get_all_with_habits(export_start, export_end)
        df_export = pd.DataFrame(export_data)
        fname = f"habit_checkins_{date_utils.today_iso()}.csv"
        if len(df_export) == 0:
            st.download_button(
                "📥 导出 CSV",
                data="习惯名,目标频率,打卡日期,是否达标\n",
                file_name=fname,
                mime="text/csv",
                disabled=True,
            )
        else:
            csv_bytes = df_export.to_csv(index=False).encode("utf-8-sig")
            st.download_button(
                f"📥 导出 CSV ({len(df_export)}条)",
                data=csv_bytes,
                file_name=fname,
                mime="text/csv",
            )


def render_report_section():
    col_report1, col_report2 = st.columns([1, 5])
    with col_report1:
        generate_weekly = st.button("📝 生成本周报告", use_container_width=True)
    with col_report2:
        st.caption("统计本周（周一到周日）各习惯完成情况，对比上周变化并生成 Markdown 报告")

    if generate_weekly or st.session_state.get("cached_report"):
        if generate_weekly:
            report_md, week_monday, report_end = WeeklyReportGenerator.generate()
            st.session_state["cached_report"] = report_md
            st.session_state["cached_report_monday"] = week_monday
        else:
            report_md = st.session_state["cached_report"]
            week_monday = st.session_state.get("cached_report_monday")

        st.success("✅ 周报已生成！")
        with st.expander("查看周报", expanded=True):
            st.markdown(report_md)
        if week_monday:
            col_dl1, _ = st.columns([1, 5])
            with col_dl1:
                st.download_button(
                    "⬇️ 下载 Markdown",
                    data=report_md,
                    file_name=f"weekly_report_{week_monday.isoformat()}.md",
                    mime="text/markdown",
                )
