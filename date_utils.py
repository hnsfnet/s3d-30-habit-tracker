from datetime import date, datetime, timedelta
from typing import Optional, Tuple, List
import calendar

from config import TIMEZONE


def today() -> date:
    return date.today()


def now() -> datetime:
    return datetime.now()


def today_iso() -> str:
    return today().isoformat()


def now_iso() -> str:
    return now().isoformat()


def format_date(d: date, fmt: str = "%Y-%m-%d") -> str:
    return d.strftime(fmt)


def format_time(dt: datetime, fmt: str = "%H:%M:%S") -> str:
    return dt.strftime(fmt)


def parse_date(s: str) -> date:
    return date.fromisoformat(s)


def parse_datetime(s: str) -> datetime:
    return datetime.fromisoformat(s)


def days_between(a: date, b: date) -> int:
    return (b - a).days


def add_days(d: date, days: int) -> date:
    return d + timedelta(days=days)


def sub_days(d: date, days: int) -> date:
    return d - timedelta(days=days)


def week_range(ref_date: Optional[date] = None) -> Tuple[date, date]:
    if ref_date is None:
        ref_date = today()
    monday = sub_days(ref_date, ref_date.weekday())
    sunday = add_days(monday, 6)
    return monday, sunday


def week_dates(ref_date: Optional[date] = None) -> List[date]:
    monday, sunday = week_range(ref_date)
    result = []
    cur = monday
    while cur <= sunday:
        result.append(cur)
        cur = add_days(cur, 1)
    return result


def week_date_isos(ref_date: Optional[date] = None) -> set:
    return {d.isoformat() for d in week_dates(ref_date)}


def days_in_week_so_far(ref_date: Optional[date] = None) -> int:
    if ref_date is None:
        ref_date = today()
    monday, sunday = week_range(ref_date)
    end = min(ref_date, sunday)
    return days_between(monday, end) + 1


def month_calendar(year: int, month: int) -> List[List[date]]:
    cal = calendar.Calendar(firstweekday=0)
    return cal.monthdatescalendar(year, month)


def prev_week_range(ref_date: Optional[date] = None) -> Tuple[date, date]:
    if ref_date is None:
        ref_date = today()
    last_week_ref = sub_days(ref_date, 7)
    return week_range(last_week_ref)


def parse_frequency(freq_str: str) -> dict:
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
