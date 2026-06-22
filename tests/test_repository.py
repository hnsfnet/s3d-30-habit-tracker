import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from datetime import date

from repository import HabitRepository, CheckinRepository
import date_utils


class TestHabitRepository:
    def test_add_habit(self, temp_db):
        habit_id = HabitRepository.add("测试习惯", "每天", "2025-01-01")
        assert habit_id > 0

        habit = HabitRepository.get_by_id(habit_id)
        assert habit is not None
        assert habit["name"] == "测试习惯"
        assert habit["target_frequency"] == "每天"
        assert habit["start_date"] == "2025-01-01"

    def test_get_all_habits(self, temp_db):
        id1 = HabitRepository.add("习惯1", "每天", "2025-01-01")
        id2 = HabitRepository.add("习惯2", "每周3次", "2025-02-01")

        habits = HabitRepository.get_all()
        assert len(habits) == 2
        names = [h["name"] for h in habits]
        assert "习惯1" in names
        assert "习惯2" in names

    def test_delete_habit(self, temp_db):
        habit_id = HabitRepository.add("待删除", "每天", "2025-01-01")
        assert HabitRepository.get_by_id(habit_id) is not None

        HabitRepository.delete(habit_id)
        assert HabitRepository.get_by_id(habit_id) is None

        habits = HabitRepository.get_all()
        assert len(habits) == 0

    def test_get_by_id_not_found(self, temp_db):
        assert HabitRepository.get_by_id(9999) is None


class TestCheckinRepository:
    def test_add_checkin(self, temp_db):
        habit_id = HabitRepository.add("打卡测试", "每天", "2025-01-01")

        ok = CheckinRepository.add(habit_id, "2025-01-01")
        assert ok is True

        dates = CheckinRepository.get_date_set(habit_id)
        assert "2025-01-01" in dates
        assert len(dates) == 1

    def test_duplicate_checkin_rejected(self, temp_db):
        habit_id = HabitRepository.add("重复测试", "每天", "2025-01-01")

        ok1 = CheckinRepository.add(habit_id, "2025-01-01")
        assert ok1 is True

        ok2 = CheckinRepository.add(habit_id, "2025-01-01")
        assert ok2 is False

        dates = CheckinRepository.get_date_set(habit_id)
        assert len(dates) == 1

    def test_get_checkin_history(self, temp_db):
        habit_id = HabitRepository.add("历史测试", "每天", "2025-01-01")
        CheckinRepository.add(habit_id, "2025-01-03")
        CheckinRepository.add(habit_id, "2025-01-01")
        CheckinRepository.add(habit_id, "2025-01-02")

        checkins = CheckinRepository.get_by_habit(habit_id)
        assert len(checkins) == 3
        assert checkins[0]["checkin_date"] >= checkins[-1]["checkin_date"]

    def test_get_in_range(self, temp_db):
        habit_id = HabitRepository.add("范围测试", "每天", "2025-01-01")
        CheckinRepository.add(habit_id, "2025-01-01")
        CheckinRepository.add(habit_id, "2025-01-05")
        CheckinRepository.add(habit_id, "2025-01-10")
        CheckinRepository.add(habit_id, "2025-01-15")

        start = date.fromisoformat("2025-01-03")
        end = date.fromisoformat("2025-01-12")
        result = CheckinRepository.get_in_range(habit_id, start, end)

        assert len(result) == 2
        assert "2025-01-05" in result
        assert "2025-01-10" in result
        assert "2025-01-01" not in result
        assert "2025-01-15" not in result

    def test_cascade_delete(self, temp_db):
        habit_id = HabitRepository.add("级联测试", "每天", "2025-01-01")
        CheckinRepository.add(habit_id, "2025-01-01")
        CheckinRepository.add(habit_id, "2025-01-02")

        dates_before = CheckinRepository.get_date_set(habit_id)
        assert len(dates_before) == 2

        HabitRepository.delete(habit_id)

        conn = temp_db.get_connection()
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) as cnt FROM checkins WHERE habit_id = ?", (habit_id,))
        count = cur.fetchone()["cnt"]
        conn.close()

        assert count == 0

    def test_has_checked_today(self, temp_db):
        habit_id = HabitRepository.add("今天打卡", "每天", date_utils.today_iso())

        assert CheckinRepository.has_checked_today(habit_id) is False

        CheckinRepository.add(habit_id)
        assert CheckinRepository.has_checked_today(habit_id) is True

    def test_get_last_date(self, temp_db):
        habit_id = HabitRepository.add("最后打卡", "每天", "2025-01-01")
        assert CheckinRepository.get_last_date(habit_id) is None

        CheckinRepository.add(habit_id, "2025-01-01")
        CheckinRepository.add(habit_id, "2025-01-10")

        last = CheckinRepository.get_last_date(habit_id)
        assert last == date.fromisoformat("2025-01-10")

    def test_get_calendar_data(self, temp_db):
        habit_id = HabitRepository.add("日历测试", "每天", "2025-01-01")
        CheckinRepository.add(habit_id, "2025-01-15")

        cal = CheckinRepository.get_calendar_data(habit_id, 2025, 1)
        assert cal["year"] == 2025
        assert cal["month"] == 1
        assert len(cal["weeks"]) > 0

        found_15 = False
        for week in cal["weeks"]:
            for day in week:
                if day["date_str"] == "2025-01-15":
                    assert day["checked"] is True
                    assert day["in_month"] is True
                    found_15 = True
        assert found_15 is True

    def test_get_all_with_habits(self, temp_db):
        id1 = HabitRepository.add("习惯A", "每天", "2025-01-01")
        id2 = HabitRepository.add("习惯B", "每周3次", "2025-01-01")
        CheckinRepository.add(id1, "2025-06-10")
        CheckinRepository.add(id2, "2025-06-10")

        data = CheckinRepository.get_all_with_habits()
        assert len(data) == 2
        assert data[0]["打卡日期"] >= data[-1]["打卡日期"]
