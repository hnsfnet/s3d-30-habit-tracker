from typing import Optional, List, Dict, Any, Tuple

from config import WARNING_THRESHOLD, get_milestone_info, get_encouragement
from repository import HabitRepository, CheckinRepository
import date_utils


class StreakCalculator:
    @staticmethod
    def current(habit_id: int) -> int:
        dates = CheckinRepository.get_date_set(habit_id)
        if not dates:
            return 0
        today = date_utils.today()
        current = today
        if date_utils.today_iso() not in dates:
            current = date_utils.sub_days(today, 1)
        streak = 0
        while current.isoformat() in dates:
            streak += 1
            current = date_utils.sub_days(current, 1)
        return streak

    @staticmethod
    def longest(habit_id: int) -> int:
        dates = CheckinRepository.get_date_set(habit_id)
        if not dates:
            return 0
        sorted_dates = sorted(dates)
        longest = 1
        current = 1
        for i in range(1, len(sorted_dates)):
            d_prev = date_utils.parse_date(sorted_dates[i - 1])
            d_curr = date_utils.parse_date(sorted_dates[i])
            if date_utils.days_between(d_prev, d_curr) == 1:
                current += 1
                longest = max(longest, current)
            else:
                current = 1
        return longest

    @staticmethod
    def milestone(habit_id: int) -> Tuple[Optional[str], Optional[str]]:
        longest_streak = StreakCalculator.longest(habit_id)
        return get_milestone_info(longest_streak)


class ProgressCalculator:
    @staticmethod
    def week_done(habit_id: int, ref_date: Optional[date_utils.date] = None) -> int:
        return CheckinRepository.get_week_count(habit_id, ref_date)

    @staticmethod
    def week_target(habit_id: int, ref_date: Optional[date_utils.date] = None) -> int:
        habit = HabitRepository.get_by_id(habit_id)
        if not habit:
            return 0
        freq = date_utils.parse_frequency(habit["target_frequency"])
        if freq["type"] == "weekly":
            return freq["count"]
        if ref_date is None:
            ref_date = date_utils.today()
        return date_utils.days_in_week_so_far(ref_date)

    @staticmethod
    def completion_rate(habit_id: int) -> float:
        habit = HabitRepository.get_by_id(habit_id)
        if not habit:
            return 0.0
        dates = CheckinRepository.get_date_set(habit_id)
        start = date_utils.parse_date(habit["start_date"])
        end_str = habit["end_date"]
        end = date_utils.parse_date(end_str) if end_str else date_utils.today()
        if end < start:
            return 0.0
        total_days = date_utils.days_between(start, end) + 1
        total_days = max(total_days, 1)
        freq = date_utils.parse_frequency(habit["target_frequency"])
        if freq["type"] == "daily":
            target = total_days * freq["count"]
        else:
            total_weeks = (total_days + 6) // 7
            target = total_weeks * freq["count"]
        target = max(target, 1)
        actual = len(dates)
        return min(actual / target, 1.0)

    @staticmethod
    def needs_warning(habit_id: int) -> Tuple[bool, str]:
        checked_today = CheckinRepository.has_checked_today(habit_id)
        last_checkin = CheckinRepository.get_last_date(habit_id)
        if checked_today or last_checkin is None:
            return False, ""
        habit = HabitRepository.get_by_id(habit_id)
        if habit:
            freq = date_utils.parse_frequency(habit["target_frequency"])
            if freq["type"] == "daily":
                expected_gap = 1
            else:
                expected_gap = max(7 / max(freq["count"], 1), 1)
            threshold = expected_gap * WARNING_THRESHOLD
            days_gap = date_utils.days_between(last_checkin, date_utils.today())
            if days_gap >= threshold:
                return True, f"⚠️ 快去打卡，别断了！（距上次打卡已过 {days_gap} 天）"
        return False, ""

    @staticmethod
    def overall_stats() -> Tuple[int, int, int, float]:
        habits = HabitRepository.get_all()
        total = len(habits)
        checked = sum(1 for h in habits if CheckinRepository.has_checked_today(h["id"]))
        rate = int(checked / total * 100) if total > 0 else 0
        return total, checked, total, rate / 100


class WeeklyReportGenerator:
    @staticmethod
    def generate() -> Tuple[str, date_utils.date, date_utils.date]:
        habits = HabitRepository.get_all()
        today = date_utils.today()
        week_monday, week_sunday = date_utils.week_range(today)
        last_monday, _ = date_utils.prev_week_range(today)

        weekly_stats = []
        total_rate_sum = 0.0
        rate_count = 0
        best_habit = None
        worst_habit = None
        best_rate = -1
        worst_rate = 2

        for habit in habits:
            hid = habit["id"]
            freq = date_utils.parse_frequency(habit["target_frequency"])
            if freq["type"] == "weekly":
                week_target = freq["count"]
            else:
                week_target = date_utils.days_in_week_so_far(today)

            week_done = CheckinRepository.get_week_count(hid, today)
            last_week_done = CheckinRepository.get_week_count(hid, last_monday)

            week_rate = week_done / max(week_target, 1)
            week_rate = min(week_rate, 1.0)
            total_rate_sum += week_rate
            rate_count += 1

            delta = week_done - last_week_done
            if delta > 0:
                delta_str = f"↑ +{delta}"
            elif delta < 0:
                delta_str = f"↓ {delta}"
            else:
                delta_str = "→ 0"

            if week_rate > best_rate:
                best_rate = week_rate
                best_habit = habit["name"]
            if week_rate < worst_rate:
                worst_rate = week_rate
                worst_habit = habit["name"]

            weekly_stats.append({
                "name": habit["name"],
                "target": habit["target_frequency"],
                "week_done": week_done,
                "week_target": week_target,
                "rate": week_rate,
                "last_week_done": last_week_done,
                "delta": delta,
                "delta_str": delta_str,
            })

        avg_rate = total_rate_sum / max(rate_count, 1)
        encouragement = get_encouragement(avg_rate)

        report_end = min(today, week_sunday)
        lines = []
        lines.append(f"# 📊 每周习惯报告（{week_monday.isoformat()} ~ {report_end.isoformat()}）")
        lines.append("")
        lines.append("## 📈 本周总览")
        lines.append("")
        lines.append(f"- **习惯总数**：{len(habits)} 个")
        lines.append(f"- **本周平均完成率**：{int(avg_rate * 100)}%")
        lines.append(f"- **本周之星 ⭐**：{best_habit}（完成率 {int(best_rate * 100)}%）")
        lines.append(f"- **需要加油 💪**：{worst_habit}（完成率 {int(worst_rate * 100)}%）")
        lines.append("")
        lines.append("## 📋 各习惯详情")
        lines.append("")
        lines.append("| 习惯 | 目标 | 本周完成 | 完成率 | 上周完成 | 周变化 |")
        lines.append("|------|------|----------|--------|----------|--------|")
        for s in weekly_stats:
            lines.append(f"| {s['name']} | {s['target']} | {s['week_done']}/{s['week_target']} | {int(s['rate']*100)}% | {s['last_week_done']} | {s['delta_str']} |")
        lines.append("")
        lines.append("## 🔮 本周对比上周")
        lines.append("")
        up = sum(1 for s in weekly_stats if s['delta'] > 0)
        down = sum(1 for s in weekly_stats if s['delta'] < 0)
        flat = sum(1 for s in weekly_stats if s['delta'] == 0)
        lines.append(f"- 进步习惯：{up} 个")
        lines.append(f"- 退步习惯：{down} 个")
        lines.append(f"- 持平习惯：{flat} 个")
        lines.append("")
        lines.append("## 💬 写给你的话")
        lines.append("")
        lines.append(f"> {encouragement}")
        lines.append("")
        report_md = "\n".join(lines)
        return report_md, week_monday, report_end
