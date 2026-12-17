"""学习记录的统计计算：时长、科目分布、连续打卡。"""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from typing import Any, Iterable

DATE_FORMAT = "%Y-%m-%d"


def parse_day(value: Any) -> date:
    """把 YYYY-MM-DD 字符串解析成日期。"""
    return datetime.strptime(str(value), DATE_FORMAT).date()


def total_minutes(records: Iterable[dict[str, Any]]) -> int:
    """所有记录的时长总和（分钟）。"""
    return sum(int(record.get("minutes", 0)) for record in records)


def daily_totals(records: Iterable[dict[str, Any]]) -> dict[date, int]:
    """按日期聚合时长，返回按日期升序排列的字典。"""
    totals: dict[date, int] = defaultdict(int)
    for record in records:
        try:
            day = parse_day(record["date"])
        except (KeyError, ValueError):
            continue
        totals[day] += int(record.get("minutes", 0))
    return dict(sorted(totals.items()))


def subject_totals(records: Iterable[dict[str, Any]]) -> dict[str, int]:
    """按科目聚合时长，按投入从多到少排序。"""
    totals: Counter[str] = Counter()
    for record in records:
        subject = str(record.get("subject") or "未分类")
        totals[subject] += int(record.get("minutes", 0))
    return dict(totals.most_common())


def filter_recent(
    records: Iterable[dict[str, Any]],
    days: int,
    today: date | None = None,
) -> list[dict[str, Any]]:
    """保留最近 days 天（含今天）的记录。"""
    if days <= 0:
        raise ValueError("days 必须大于 0")

    today = today or date.today()
    start = today - timedelta(days=days - 1)

    recent: list[dict[str, Any]] = []
    for record in records:
        try:
            day = parse_day(record["date"])
        except (KeyError, ValueError):
            continue
        if start <= day <= today:
            recent.append(record)
    return recent


def current_streak(
    records: Iterable[dict[str, Any]],
    today: date | None = None,
) -> int:
    """当前连续打卡天数。

    今天还没打卡不算断，从昨天开始往回数。
    """
    today = today or date.today()
    days = set(daily_totals(records))
    cursor = today if today in days else today - timedelta(days=1)

    streak = 0
    while cursor in days:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def longest_streak(records: Iterable[dict[str, Any]]) -> int:
    """历史上最长连续打卡天数。"""
    days = sorted(daily_totals(records))
    if not days:
        return 0

    best = run = 1
    for previous, current in zip(days, days[1:]):
        run = run + 1 if (current - previous).days == 1 else 1
        best = max(best, run)
    return best


def format_minutes(minutes: int) -> str:
    """把分钟数格式化成「X小时Y分」。"""
    hours, mins = divmod(int(minutes), 60)
    if hours and mins:
        return f"{hours}小时{mins}分"
    if hours:
        return f"{hours}小时"
    return f"{mins}分钟"
