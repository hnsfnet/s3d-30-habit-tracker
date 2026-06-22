import sqlite3
import os
from datetime import datetime, date, timedelta
from typing import Optional, List, Dict, Any

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "habits.db")


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS habits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            target_frequency TEXT NOT NULL,
            start_date TEXT NOT NULL,
            end_date TEXT,
            created_at TEXT NOT NULL
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS checkins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            habit_id INTEGER NOT NULL,
            checkin_date TEXT NOT NULL,
            created_at TEXT NOT NULL,
            UNIQUE(habit_id, checkin_date),
            FOREIGN KEY (habit_id) REFERENCES habits(id) ON DELETE CASCADE
        )
        """
    )
    conn.commit()
    conn.close()


def parse_frequency(freq_str: str) -> Dict[str, Any]:
    freq_str = freq_str.strip()
    if freq_str == "每天":
        return {"type": "daily", "count": 1, "period": "day"}
    if freq_str.startswith("每周"):
        try:
            count = int(freq_str.replace("每周", "").replace("次", "").strip())
        except ValueError:
            count = 3
        return {"type": "weekly", "count": count, "period": "week"}
    return {"type": "daily", "count": 1, "period": "day"}


def add_habit(name: str, target_frequency: str, start_date: str, end_date: Optional[str] = None) -> int:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO habits (name, target_frequency, start_date, end_date, created_at) VALUES (?, ?, ?, ?, ?)",
        (name, target_frequency, start_date, end_date, datetime.now().isoformat()),
    )
    conn.commit()
    habit_id = cur.lastrowid
    conn.close()
    return habit_id


def get_all_habits() -> List[sqlite3.Row]:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM habits ORDER BY created_at DESC")
    rows = cur.fetchall()
    conn.close()
    return rows


def get_habit(habit_id: int) -> Optional[sqlite3.Row]:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM habits WHERE id = ?", (habit_id,))
    row = cur.fetchone()
    conn.close()
    return row


def delete_habit(habit_id: int) -> None:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM habits WHERE id = ?", (habit_id,))
    cur.execute("DELETE FROM checkins WHERE habit_id = ?", (habit_id,))
    conn.commit()
    conn.close()


def add_checkin(habit_id: int, checkin_date: Optional[str] = None) -> bool:
    if checkin_date is None:
        checkin_date = date.today().isoformat()
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO checkins (habit_id, checkin_date, created_at) VALUES (?, ?, ?)",
            (habit_id, checkin_date, datetime.now().isoformat()),
        )
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        conn.close()
        return False


def get_checkins(habit_id: int) -> List[sqlite3.Row]:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT * FROM checkins WHERE habit_id = ? ORDER BY checkin_date DESC",
        (habit_id,),
    )
    rows = cur.fetchall()
    conn.close()
    return rows


def get_checkin_dates(habit_id: int) -> set:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT checkin_date FROM checkins WHERE habit_id = ?",
        (habit_id,),
    )
    rows = cur.fetchall()
    conn.close()
    return {row["checkin_date"] for row in rows}


def has_checked_in_today(habit_id: int) -> bool:
    today = date.today().isoformat()
    dates = get_checkin_dates(habit_id)
    return today in dates


def get_streak(habit_id: int) -> int:
    dates = get_checkin_dates(habit_id)
    if not dates:
        return 0
    today = date.today()
    streak = 0
    current = today
    while current.isoformat() in dates:
        streak += 1
        current -= timedelta(days=1)
    return streak


def get_week_checkins(habit_id: int) -> int:
    dates = get_checkin_dates(habit_id)
    today = date.today()
    monday = today - timedelta(days=today.weekday())
    week_dates = set()
    for i in range(7):
        d = monday + timedelta(days=i)
        week_dates.add(d.isoformat())
    return len(dates & week_dates)


def get_completion_rate(habit_id: int) -> float:
    habit = get_habit(habit_id)
    if not habit:
        return 0.0
    dates = get_checkin_dates(habit_id)
    start = date.fromisoformat(habit["start_date"])
    end_str = habit["end_date"]
    end = date.fromisoformat(end_str) if end_str else date.today()
    if end < start:
        return 0.0
    total_days = (end - start).days + 1
    total_days = max(total_days, 1)
    freq = parse_frequency(habit["target_frequency"])
    if freq["type"] == "daily":
        target = total_days * freq["count"]
    else:
        total_weeks = (total_days + 6) // 7
        target = total_weeks * freq["count"]
    target = max(target, 1)
    actual = len(dates)
    return min(actual / target, 1.0)


def get_calendar_data(habit_id: int, year: int, month: int) -> Dict[str, Any]:
    import calendar
    dates = get_checkin_dates(habit_id)
    cal = calendar.Calendar(firstweekday=0)
    weeks_data = []
    for week in cal.monthdatescalendar(year, month):
        week_row = []
        for d in week:
            week_row.append({
                "date": d,
                "date_str": d.isoformat(),
                "checked": d.isoformat() in dates,
                "in_month": d.month == month,
            })
        weeks_data.append(week_row)
    return {
        "year": year,
        "month": month,
        "weeks": weeks_data,
    }
