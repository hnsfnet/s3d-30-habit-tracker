import sqlite3
import os
from datetime import datetime, date, timedelta
from typing import Optional, List, Dict, Any

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "habits.db")


def get_local_today() -> date:
    return date.today()


def get_local_now() -> datetime:
    return datetime.now()


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("PRAGMA foreign_keys = ON")
    conn.commit()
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
        (name, target_frequency, start_date, end_date, get_local_now().isoformat()),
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
        checkin_date = get_local_today().isoformat()
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO checkins (habit_id, checkin_date, created_at) VALUES (?, ?, ?)",
            (habit_id, checkin_date, get_local_now().isoformat()),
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
    today = get_local_today().isoformat()
    dates = get_checkin_dates(habit_id)
    return today in dates


def get_streak(habit_id: int) -> int:
    dates = get_checkin_dates(habit_id)
    if not dates:
        return 0
    today = get_local_today()
    current = today
    if today.isoformat() not in dates:
        current = today - timedelta(days=1)
    streak = 0
    while current.isoformat() in dates:
        streak += 1
        current -= timedelta(days=1)
    return streak


def get_week_checkins(habit_id: int) -> int:
    dates = get_checkin_dates(habit_id)
    today = get_local_today()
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
    end = date.fromisoformat(end_str) if end_str else get_local_today()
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


def get_longest_streak(habit_id: int) -> int:
    dates = get_checkin_dates(habit_id)
    if not dates:
        return 0
    sorted_dates = sorted(dates)
    longest = 1
    current = 1
    for i in range(1, len(sorted_dates)):
        d_prev = date.fromisoformat(sorted_dates[i - 1])
        d_curr = date.fromisoformat(sorted_dates[i])
        if (d_curr - d_prev).days == 1:
            current += 1
            longest = max(longest, current)
        else:
            current = 1
    return longest


def get_last_checkin_date(habit_id: int) -> Optional[date]:
    dates = get_checkin_dates(habit_id)
    if not dates:
        return None
    return max(date.fromisoformat(d) for d in dates)


def get_week_range(ref_date: Optional[date] = None) -> tuple:
    if ref_date is None:
        ref_date = get_local_today()
    monday = ref_date - timedelta(days=ref_date.weekday())
    sunday = monday + timedelta(days=6)
    return monday, sunday


def get_week_checkins_for_date(habit_id: int, ref_date: Optional[date] = None) -> int:
    dates = get_checkin_dates(habit_id)
    monday, sunday = get_week_range(ref_date)
    week_set = set()
    cur = monday
    while cur <= sunday:
        week_set.add(cur.isoformat())
        cur += timedelta(days=1)
    return len(dates & week_set)


def get_last_week_checkins(habit_id: int) -> int:
    today = get_local_today()
    last_week = today - timedelta(days=7)
    return get_week_checkins_for_date(habit_id, last_week)


def get_checkins_in_range(habit_id: int, start: date, end: date) -> List[str]:
    dates = get_checkin_dates(habit_id)
    result = []
    cur = start
    while cur <= end:
        s = cur.isoformat()
        if s in dates:
            result.append(s)
        cur += timedelta(days=1)
    return result


def get_all_checkins_with_habits(start_date: Optional[date] = None, end_date: Optional[date] = None) -> List[Dict[str, Any]]:
    conn = get_connection()
    cur = conn.cursor()
    query = """
        SELECT h.id as habit_id, h.name as habit_name, h.target_frequency, c.checkin_date, c.created_at
        FROM checkins c
        LEFT JOIN habits h ON c.habit_id = h.id
    """
    conditions = []
    params = []
    if start_date:
        conditions.append("c.checkin_date >= ?")
        params.append(start_date.isoformat())
    if end_date:
        conditions.append("c.checkin_date <= ?")
        params.append(end_date.isoformat())
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += " ORDER BY c.checkin_date DESC, h.name"
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()

    all_habits = get_all_habits()
    habit_map = {h["id"]: dict(h) for h in all_habits}

    result = []
    for row in rows:
        habit_id = row["habit_id"]
        habit_name = row["habit_name"]
        target_freq = row["target_frequency"]

        if habit_id is None or habit_name is None or target_freq is None:
            continue

        try:
            freq = parse_frequency(target_freq)
            target_type = freq["type"]
            target_count = freq["count"]
            achieved = False
            if target_type == "daily":
                achieved = True
            else:
                if habit_id in habit_map:
                    checkin_date_obj = date.fromisoformat(row["checkin_date"])
                    week_count = get_week_checkins_for_date(
                        habit_id,
                        checkin_date_obj
                    )
                    achieved = week_count >= target_count

            result.append({
                "习惯名": habit_name,
                "目标频率": target_freq,
                "打卡日期": row["checkin_date"],
                "是否达标": "是" if achieved else "否",
            })
        except Exception:
            continue

    return result

