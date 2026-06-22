from typing import Dict, Any

import plotly.graph_objects as go
from plotly.graph_objects import Figure

from config import HEATMAP_COLORS, WEEKDAY_LABELS
from repository import CheckinRepository
import date_utils


class CalendarHeatmap:
    @staticmethod
    def build(habit_id: int, year: int, month: int) -> Figure:
        cal_data = CheckinRepository.get_calendar_data(habit_id, year, month)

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

        fig = go.Figure(
            data=go.Heatmap(
                z=z_data,
                x=WEEKDAY_LABELS,
                y=week_labels,
                text=text_data,
                hovertext=hover_data,
                hovertemplate="%{hovertext}<extra></extra>",
                texttemplate="%{text}",
                colorscale=HEATMAP_COLORS,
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
        return fig

    @staticmethod
    def year_month_options():
        today = date_utils.today()
        year_options = list(range(today.year - 2, today.year + 1))
        month_options = list(range(1, 13))
        default_year_idx = 2
        default_month_idx = today.month - 1
        return year_options, month_options, default_year_idx, default_month_idx


class OverviewBar:
    @staticmethod
    def build_progress_section(rate: float, label: str = "完成率") -> tuple:
        percentage = int(rate * 100)
        return f"**{label}**：{percentage}%"
