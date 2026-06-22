import os
import sys
import csv
import io

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import date
import pytest

from repository import HabitRepository, CheckinRepository


class TestCSVExport:
    def test_export_has_correct_columns(self, temp_db):
        id1 = HabitRepository.add("读书习惯", "每天", "2025-01-01")
        CheckinRepository.add(id1, "2025-06-10")

        data = CheckinRepository.get_all_with_habits()
        assert len(data) == 1

        for row in data:
            assert "习惯名" in row
            assert "打卡日期" in row
            assert "是否达标" in row
            assert "目标频率" in row

    def test_export_date_range_filter(self, temp_db):
        id1 = HabitRepository.add("读书习惯", "每天", "2025-01-01")
        CheckinRepository.add(id1, "2025-06-10")
        CheckinRepository.add(id1, "2025-06-11")
        CheckinRepository.add(id1, "2025-06-12")
        CheckinRepository.add(id1, "2025-06-15")

        start = date.fromisoformat("2025-06-11")
        end = date.fromisoformat("2025-06-12")
        data = CheckinRepository.get_all_with_habits(start, end)

        dates = [row["打卡日期"] for row in data]
        assert "2025-06-10" not in dates
        assert "2025-06-11" in dates
        assert "2025-06-12" in dates
        assert "2025-06-15" not in dates

    def test_empty_export_returns_empty_list(self, temp_db):
        data = CheckinRepository.get_all_with_habits()
        assert isinstance(data, list)
        assert len(data) == 0

    def test_csv_bytes_encoding_utf8_sig(self, temp_db):
        import pandas as pd

        id1 = HabitRepository.add("读书", "每天", "2025-01-01")
        CheckinRepository.add(id1, "2025-06-10")

        data = CheckinRepository.get_all_with_habits()
        df = pd.DataFrame(data)
        csv_bytes = df.to_csv(index=False).encode("utf-8-sig")

        assert isinstance(csv_bytes, bytes)
        assert csv_bytes.startswith(b'\xef\xbb\xbf')

    def test_special_characters_in_habit_name(self, temp_db):
        id1 = HabitRepository.add("运动, 每周3次", "每周3次", "2025-01-01")
        CheckinRepository.add(id1, "2025-06-11")

        data = CheckinRepository.get_all_with_habits()
        habit_names = [row["习惯名"] for row in data]
        assert "运动, 每周3次" in habit_names

        import pandas as pd
        df = pd.DataFrame(data)
        csv_str = df.to_csv(index=False)
        reader = csv.reader(io.StringIO(csv_str))
        rows = list(reader)

        assert len(rows) > 1
        header = rows[0]
        assert "习惯名" in header

    def test_achieved_column_for_daily(self, temp_db):
        id1 = HabitRepository.add("读书习惯", "每天", "2025-01-01")
        CheckinRepository.add(id1, "2025-06-10")

        data = CheckinRepository.get_all_with_habits()
        for row in data:
            assert row["是否达标"] == "是"

    def test_order_by_date_desc(self, temp_db):
        id1 = HabitRepository.add("习惯A", "每天", "2025-01-01")
        CheckinRepository.add(id1, "2025-06-10")
        CheckinRepository.add(id1, "2025-06-15")
        CheckinRepository.add(id1, "2025-06-05")

        data = CheckinRepository.get_all_with_habits()
        dates = [row["打卡日期"] for row in data]

        for i in range(len(dates) - 1):
            assert dates[i] >= dates[i + 1]
