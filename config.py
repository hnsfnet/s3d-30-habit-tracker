import os
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

BASE_DIR = Path(__file__).resolve().parent


def _get_env(key: str, default: Any) -> Any:
    return os.environ.get(key, default)


DATABASE_PATH: str = str(
    _get_env("DATABASE_PATH", BASE_DIR / "habits.db")
)

TIMEZONE: str = str(_get_env("TIMEZONE", "Asia/Shanghai"))

FREQ_OPTIONS: List[str] = [
    "每天", "每周1次", "每周2次", "每周3次",
    "每周4次", "每周5次", "每周6次", "每周7次",
]

PAGE_TITLE: str = "习惯打卡器"
PAGE_ICON: str = "📅"
PAGE_LAYOUT: str = "wide"

HEATMAP_COLORS: List[List[Any]] = [
    [0.0, "rgb(240, 242, 246)"],
    [1.0, "rgb(34, 197, 94)"],
]

WEEKDAY_LABELS: List[str] = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]

WARNING_THRESHOLD: float = 0.8


def _load_json_config(filename: str) -> Dict[str, Any]:
    path = BASE_DIR / filename
    if not path.exists():
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def get_milestones() -> List[Dict[str, Any]]:
    config = _load_json_config("milestones.json")
    milestones = config.get("milestones", [])
    if not milestones:
        milestones = [
            {"threshold": 100, "icon": "🏆", "name": "100天坚持·脱胎换骨"},
            {"threshold": 30, "icon": "🥇", "name": "30天坚持·习惯养成"},
            {"threshold": 7, "icon": "🎯", "name": "7天坚持·初露锋芒"},
        ]
    milestones.sort(key=lambda x: x["threshold"], reverse=True)
    return milestones


def get_encouragements() -> List[Dict[str, Any]]:
    config = _load_json_config("encouragements.json")
    encouragements = config.get("encouragements", [])
    if not encouragements:
        encouragements = [
            {"min_rate": 0.9, "text": "🔥 本周表现逆天！继续加油！"},
            {"min_rate": 0.7, "text": "💪 本周表现优秀，继续保持！"},
            {"min_rate": 0.5, "text": "🌱 不错的一周，再加把劲！"},
            {"min_rate": 0.3, "text": "🙂 虽然有些松懈，但你依然在路上！"},
            {"min_rate": 0.0, "text": "💡 重新出发，永远不晚！"},
        ]
    encouragements.sort(key=lambda x: x["min_rate"], reverse=True)
    return encouragements


def get_encouragement(avg_rate: float) -> str:
    for item in get_encouragements():
        if avg_rate >= item["min_rate"]:
            return item["text"]
    return get_encouragements()[-1]["text"]


def get_milestone_info(longest_streak: int) -> tuple[Optional[str], Optional[str]]:
    for item in get_milestones():
        if longest_streak >= item["threshold"]:
            return item["icon"], item["name"]
    return None, None
