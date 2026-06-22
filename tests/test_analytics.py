import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import date, timedelta
import pytest

import date_utils
import config
from repository import HabitRepository, CheckinRepository
from analytics import StreakCalculator, ProgressCalculator, WeeklyReportGenerator


@pytest.fixture
def fixed_today(monkeypatch):
    today = date(2025, 6, 16)
    monkeypatch.setattr(date_utils, "today", lambda: today)
    monkeypatch.setattr(date_utils, "today_iso", lambda: today.isoformat())
    from datetime import datetime
    fake_now = datetime(2025, 6, 16, 12, 0, 0)
    monkeypatch.setattr(date_utils, "now", lambda: fake_now)
    monkeypatch.setattr(date_utils, "now_iso", lambda: fake_now.isoformat())
    return today


class TestStreakCalculator:
    def test_no_checkins_returns_zero(self, temp_db, fixed_today):
        habit_id = HabitRepository.add("空", "每天", "2025-06-01")
        assert StreakCalculator.current(habit_id) == 0
        assert StreakCalculator.longest(habit_id) == 0

    def test_streak_5_from_yesterday(self, temp_db, fixed_today):
        habit_id = HabitRepository.add("streak测试", "每天", "2025-06-01")
        today = fixed_today
        for i in range(1, 6):
            d = date_utils.sub_days(today, i)
            CheckinRepository.add(habit_id, d.isoformat())

        streak = StreakCalculator.current(habit_id)
        assert streak == 5

    def test_streak_includes_today_when_checked(self, temp_db, fixed_today):
        habit_id = HabitRepository.add("streak今天", "每天", "2025-06-01")
        today = fixed_today
        for i in range(6):
            d = date_utils.sub_days(today, i)
            CheckinRepository.add(habit_id, d.isoformat())

        streak = StreakCalculator.current(habit_id)
        assert streak == 6

    def test_broken_streak_resets(self, temp_db, fixed_today):
        habit_id = HabitRepository.add("断卡", "每天", "2025-06-01")
        today = fixed_today

        CheckinRepository.add(habit_id, today.isoformat())
        CheckinRepository.add(habit_id, date_utils.sub_days(today, 3).isoformat())
        CheckinRepository.add(habit_id, date_utils.sub_days(today, 4).isoformat())

        streak = StreakCalculator.current(habit_id)
        assert streak == 1

        longest = StreakCalculator.longest(habit_id)
        assert longest == 2

    def test_longest_streak(self, temp_db, fixed_today):
        habit_id = HabitRepository.add("最长连续", "每天", "2025-01-01")
        for i in range(10):
            d = date_utils.add_days(date(2025, 3, 1), i)
            CheckinRepository.add(habit_id, d.isoformat())

        longest = StreakCalculator.longest(habit_id)
        assert longest == 10


class TestMilestone:
    def test_milestone_2_days_no_reward(self, temp_db):
        habit_id = HabitRepository.add("里程碑", "每天", "2025-01-01")
        for i in range(2):
            d = date_utils.add_days(date(2025, 1, 1), i)
            CheckinRepository.add(habit_id, d.isoformat())

        icon, name = StreakCalculator.milestone(habit_id)
        assert icon is None
        assert name is None

    def test_milestone_3_days_first_reward(self, temp_db):
        habit_id = HabitRepository.add("里程碑", "每天", "2025-01-01")
        for i in range(3):
            d = date_utils.add_days(date(2025, 1, 1), i)
            CheckinRepository.add(habit_id, d.isoformat())

        icon, name = StreakCalculator.milestone(habit_id)
        assert icon is not None
        assert "成功起步" in name

    def test_milestone_6_days_still_first_tier(self, temp_db):
        habit_id = HabitRepository.add("里程碑", "每天", "2025-01-01")
        for i in range(6):
            d = date_utils.add_days(date(2025, 1, 1), i)
            CheckinRepository.add(habit_id, d.isoformat())

        icon, name = StreakCalculator.milestone(habit_id)
        assert icon is not None
        assert "成功起步" in name
        assert "初露锋芒" not in name

    def test_milestone_7_days_second_tier(self, temp_db):
        habit_id = HabitRepository.add("里程碑", "每天", "2025-01-01")
        for i in range(7):
            d = date_utils.add_days(date(2025, 1, 1), i)
            CheckinRepository.add(habit_id, d.isoformat())

        icon, name = StreakCalculator.milestone(habit_id)
        assert icon is not None
        assert "初露锋芒" in name

    def test_milestone_30_days_habit_formed(self, temp_db):
        habit_id = HabitRepository.add("里程碑", "每天", "2025-01-01")
        for i in range(30):
            d = date_utils.add_days(date(2025, 1, 1), i)
            CheckinRepository.add(habit_id, d.isoformat())

        icon, name = StreakCalculator.milestone(habit_id)
        assert icon is not None
        assert "习惯养成" in name

    def test_milestone_100_days_transformed(self, temp_db):
        habit_id = HabitRepository.add("里程碑", "每天", "2025-01-01")
        for i in range(100):
            d = date_utils.add_days(date(2025, 1, 1), i)
            CheckinRepository.add(habit_id, d.isoformat())

        icon, name = StreakCalculator.milestone(habit_id)
        assert icon is not None
        assert "脱胎换骨" in name

    def test_milestone_50_days_between_30_and_100(self, temp_db):
        habit_id = HabitRepository.add("里程碑", "每天", "2025-01-01")
        for i in range(50):
            d = date_utils.add_days(date(2025, 1, 1), i)
            CheckinRepository.add(habit_id, d.isoformat())

        icon, name = StreakCalculator.milestone(habit_id)
        assert icon is not None
        assert "习惯养成" in name
        assert "脱胎换骨" not in name


class TestProgressCalculator:
    def test_weekly_done_count(self, temp_db, fixed_today):
        habit_id = HabitRepository.add("周完成", "每天", "2025-06-01")
        today = fixed_today
        monday, _ = date_utils.week_range(today)
        for i in range(3):
            d = date_utils.add_days(monday, i)
            CheckinRepository.add(habit_id, d.isoformat())

        assert ProgressCalculator.week_done(habit_id) == 3

    def test_completion_rate_100_percent(self, temp_db, fixed_today):
        start_date = date_utils.sub_days(fixed_today, 6)
        habit_id = HabitRepository.add("完成率测试", "每天", start_date.isoformat())
        for i in range(7):
            d = date_utils.add_days(start_date, i)
            CheckinRepository.add(habit_id, d.isoformat())

        rate = ProgressCalculator.completion_rate(habit_id)
        assert rate == 1.0

    def test_completion_rate_zero(self, temp_db, fixed_today):
        habit_id = HabitRepository.add("零完成", "每天", "2025-06-01")
        rate = ProgressCalculator.completion_rate(habit_id)
        assert rate == 0.0

    def test_completion_rate_about_71_percent(self, temp_db, fixed_today):
        start_date = date_utils.sub_days(fixed_today, 6)
        habit_id = HabitRepository.add("71pct", "每天", start_date.isoformat())
        for i in range(5):
            d = date_utils.add_days(start_date, i)
            CheckinRepository.add(habit_id, d.isoformat())

        rate = ProgressCalculator.completion_rate(habit_id)
        assert 0.70 < rate < 0.72


class TestWeeklyReportGenerator:
    def test_report_generates_without_error(self, temp_db, fixed_today):
        HabitRepository.add("周报测试", "每天", "2025-06-01")

        report_md, monday, end_date = WeeklyReportGenerator.generate()
        assert isinstance(report_md, str)
        assert len(report_md) > 0
        assert "#" in report_md
        assert "周报" in report_md

    def test_report_contains_habit_name(self, temp_db, fixed_today):
        HabitRepository.add("我的专属习惯", "每天", "2025-06-01")

        report_md, _, _ = WeeklyReportGenerator.generate()
        assert "我的专属习惯" in report_md

    def test_high_completion_gets_positive_encouragement(self, temp_db, fixed_today):
        start_date = date_utils.sub_days(fixed_today, 6)
        habit_id = HabitRepository.add("全勤选手", "每天", start_date.isoformat())
        for i in range(7):
            d = date_utils.add_days(start_date, i)
            CheckinRepository.add(habit_id, d.isoformat())

        report_md, _, _ = WeeklyReportGenerator.generate()
        has_positive = any(word in report_md for word in ["逆天", "太棒", "优秀", "超棒", "厉害"])
        assert has_positive, f"Report should have positive encouragement, got: {report_md[-200:]}"

    def test_low_completion_gets_mild_encouragement(self, temp_db, fixed_today):
        habit_id = HabitRepository.add("低完成", "每天", "2025-06-01")
        CheckinRepository.add(habit_id, date_utils.sub_days(fixed_today, 10).isoformat())

        report_md, _, _ = WeeklyReportGenerator.generate()
        has_mild = any(word in report_md for word in ["没关系", "慢慢来", "不要自责", "坚持", "加油"])
        assert has_mild, f"Report should have mild encouragement, got: {report_md[-200:]}"

    def test_delta_progress_show_up_and_down(self, temp_db, fixed_today):
        habit_id = HabitRepository.add("进步测试", "每天", "2025-05-20")
        today = fixed_today

        last_week_monday, _ = date_utils.prev_week_range(today)
        for i in range(2):
            d = date_utils.add_days(last_week_monday, i)
            CheckinRepository.add(habit_id, d.isoformat())

        this_week_monday, _ = date_utils.week_range(today)
        for i in range(4):
            d = date_utils.add_days(this_week_monday, i)
            CheckinRepository.add(habit_id, d.isoformat())

        report_md, _, _ = WeeklyReportGenerator.generate()
        assert "进步" in report_md or "↑" in report_md or "增加" in report_md

    def test_report_has_sections(self, temp_db, fixed_today):
        HabitRepository.add("习惯A", "每天", "2025-06-01")

        report_md, _, _ = WeeklyReportGenerator.generate()
        assert "本周总览" in report_md
        assert "写给你的话" in report_md
