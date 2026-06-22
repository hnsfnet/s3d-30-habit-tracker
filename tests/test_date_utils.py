import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import date, timedelta
import pytest


class TestDateUtils:
    def test_today_is_date(self):
        import date_utils
        today = date_utils.today()
        assert isinstance(today, date)
        assert today == date.today()

    def test_today_iso_format(self):
        import date_utils
        iso = date_utils.today_iso()
        assert isinstance(iso, str)
        assert len(iso) == 10
        assert date.fromisoformat(iso) == date.today()

    def test_format_date(self):
        import date_utils
        d = date(2025, 6, 15)
        assert date_utils.format_date(d) == "2025-06-15"
        assert date_utils.format_date(d, "%Y/%m/%d") == "2025/06/15"

    def test_parse_date(self):
        import date_utils
        d = date_utils.parse_date("2025-06-15")
        assert d.year == 2025
        assert d.month == 6
        assert d.day == 15

    def test_days_between(self):
        import date_utils
        a = date(2025, 1, 1)
        b = date(2025, 1, 10)
        assert date_utils.days_between(a, b) == 9
        assert date_utils.days_between(b, a) == -9

    def test_add_days(self):
        import date_utils
        d = date(2025, 1, 1)
        assert date_utils.add_days(d, 5) == date(2025, 1, 6)

    def test_sub_days(self):
        import date_utils
        d = date(2025, 1, 10)
        assert date_utils.sub_days(d, 5) == date(2025, 1, 5)

    def test_cross_month_days(self):
        import date_utils
        a = date(2025, 1, 30)
        b = date(2025, 2, 2)
        assert date_utils.days_between(a, b) == 3

    def test_cross_year_days(self):
        import date_utils
        a = date(2024, 12, 30)
        b = date(2025, 1, 2)
        assert date_utils.days_between(a, b) == 3

    def test_week_range_monday_to_sunday(self):
        import date_utils
        monday, sunday = date_utils.week_range(date(2025, 6, 16))
        assert monday.weekday() == 0
        assert sunday.weekday() == 6
        assert date_utils.days_between(monday, sunday) == 6

    def test_week_dates_has_seven_days(self):
        import date_utils
        dates = date_utils.week_dates(date(2025, 6, 16))
        assert len(dates) == 7
        assert dates[0].weekday() == 0
        assert dates[-1].weekday() == 6

    def test_parse_frequency_daily(self):
        import date_utils
        freq = date_utils.parse_frequency("每天")
        assert freq["type"] == "daily"
        assert freq["count"] == 1

    def test_parse_frequency_weekly(self):
        import date_utils
        freq = date_utils.parse_frequency("每周3次")
        assert freq["type"] == "weekly"
        assert freq["count"] == 3

    def test_format_time(self):
        import date_utils
        from datetime import datetime
        dt = datetime(2025, 6, 15, 14, 30, 45)
        assert date_utils.format_time(dt) == "14:30:45"
