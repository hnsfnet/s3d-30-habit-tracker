import sqlite3
from typing import Optional, List, Dict, Any

from config import DATABASE_PATH
import date_utils


class DatabaseManager:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(DATABASE_PATH)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        cur.execute("PRAGMA foreign_keys = ON")
        conn.commit()
        return conn

    def init_db(self) -> None:
        conn = self.get_connection()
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


db_manager = DatabaseManager()


class HabitRepository:
    @staticmethod
    def add(name: str, target_frequency: str, start_date: str, end_date: Optional[str] = None) -> int:
        conn = db_manager.get_connection()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO habits (name, target_frequency, start_date, end_date, created_at) VALUES (?, ?, ?, ?, ?)",
            (name, target_frequency, start_date, end_date, date_utils.now_iso()),
        )
        conn.commit()
        habit_id = cur.lastrowid
        conn.close()
        return habit_id

    @staticmethod
    def get_all() -> List[sqlite3.Row]:
        conn = db_manager.get_connection()
        cur = conn.cursor()
        cur.execute("SELECT * FROM habits ORDER BY created_at DESC")
        rows = cur.fetchall()
        conn.close()
        return rows

    @staticmethod
    def get_by_id(habit_id: int) -> Optional[sqlite3.Row]:
        conn = db_manager.get_connection()
        cur = conn.cursor()
        cur.execute("SELECT * FROM habits WHERE id = ?", (habit_id,))
        row = cur.fetchone()
        conn.close()
        return row

    @staticmethod
    def delete(habit_id: int) -> None:
        conn = db_manager.get_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM habits WHERE id = ?", (habit_id,))
        cur.execute("DELETE FROM checkins WHERE habit_id = ?", (habit_id,))
        conn.commit()
        conn.close()


class CheckinRepository:
    @staticmethod
    def add(habit_id: int, checkin_date: Optional[str] = None) -> bool:
        if checkin_date is None:
            checkin_date = date_utils.today_iso()
        conn = db_manager.get_connection()
        cur = conn.cursor()
        try:
            cur.execute(
                "INSERT INTO checkins (habit_id, checkin_date, created_at) VALUES (?, ?, ?)",
                (habit_id, checkin_date, date_utils.now_iso()),
            )
            conn.commit()
            conn.close()
            return True
        except sqlite3.IntegrityError:
            conn.close()
            return False

    @staticmethod
    def get_by_habit(habit_id: int) -> List[sqlite3.Row]:
        conn = db_manager.get_connection()
        cur = conn.cursor()
        cur.execute(
            "SELECT * FROM checkins WHERE habit_id = ? ORDER BY checkin_date DESC",
            (habit_id,),
        )
        rows = cur.fetchall()
        conn.close()
        return rows

    @staticmethod
    def get_date_set(habit_id: int) -> set:
        conn = db_manager.get_connection()
        cur = conn.cursor()
        cur.execute(
            "SELECT checkin_date FROM checkins WHERE habit_id = ?",
            (habit_id,),
        )
        rows = cur.fetchall()
        conn.close()
        return {row["checkin_date"] for row in rows}

    @staticmethod
    def has_checked_today(habit_id: int) -> bool:
        return date_utils.today_iso() in CheckinRepository.get_date_set(habit_id)

    @staticmethod
    def get_last_date(habit_id: int) -> Optional[date_utils.date]:
        dates = CheckinRepository.get_date_set(habit_id)
        if not dates:
            return None
        return max(date_utils.parse_date(d) for d in dates)

    @staticmethod
    def get_in_range(habit_id: int, start: date_utils.date, end: date_utils.date) -> List[str]:
        dates = CheckinRepository.get_date_set(habit_id)
        result = []
        cur = start
        while cur <= end:
            s = cur.isoformat()
            if s in dates:
                result.append(s)
            cur = date_utils.add_days(cur, 1)
        return result

    @staticmethod
    def get_all_with_habits(
        start_date: Optional[date_utils.date] = None,
        end_date: Optional[date_utils.date] = None,
    ) -> List[Dict[str, Any]]:
        conn = db_manager.get_connection()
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

        all_habits = HabitRepository.get_all()
        habit_map = {h["id"]: dict(h) for h in all_habits}

        result = []
        for row in rows:
            habit_id = row["habit_id"]
            habit_name = row["habit_name"]
            target_freq = row["target_frequency"]

            if habit_id is None or habit_name is None or target_freq is None:
                continue

            try:
                freq = date_utils.parse_frequency(target_freq)
                target_type = freq["type"]
                target_count = freq["count"]
                achieved = False
                if target_type == "daily":
                    achieved = True
                else:
                    if habit_id in habit_map:
                        checkin_date_obj = date_utils.parse_date(row["checkin_date"])
                        week_count = CheckinRepository.get_week_count(habit_id, checkin_date_obj)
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

    @staticmethod
    def get_week_count(habit_id: int, ref_date: Optional[date_utils.date] = None) -> int:
        dates = CheckinRepository.get_date_set(habit_id)
        week_set = date_utils.week_date_isos(ref_date)
        return len(dates & week_set)

    @staticmethod
    def get_calendar_data(habit_id: int, year: int, month: int) -> Dict[str, Any]:
        dates = CheckinRepository.get_date_set(habit_id)
        months = date_utils.month_calendar(year, month)
        weeks_data = []
        for week in months:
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


def init_db() -> None:
    db_manager.init_db()
