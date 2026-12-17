"""统计模块的单元测试。"""

from __future__ import annotations

import unittest
from datetime import date

from study_tracker import stats


def record(day: str, minutes: int, subject: str = "数学") -> dict:
    return {"date": day, "minutes": minutes, "subject": subject, "note": ""}


class TotalTests(unittest.TestCase):
    def test_empty(self) -> None:
        self.assertEqual(stats.total_minutes([]), 0)

    def test_sum(self) -> None:
        records = [record("2026-12-01", 60), record("2026-12-02", 90)]
        self.assertEqual(stats.total_minutes(records), 150)


class DailyTotalsTests(unittest.TestCase):
    def test_merge_same_day(self) -> None:
        records = [
            record("2026-12-01", 60),
            record("2026-12-01", 30),
            record("2026-12-02", 45),
        ]
        totals = stats.daily_totals(records)
        self.assertEqual(totals[date(2026, 12, 1)], 90)
        self.assertEqual(totals[date(2026, 12, 2)], 45)

    def test_sorted_by_day(self) -> None:
        records = [record("2026-12-03", 10), record("2026-12-01", 20)]
        self.assertEqual(list(stats.daily_totals(records)), [date(2026, 12, 1), date(2026, 12, 3)])

    def test_skip_broken_record(self) -> None:
        records = [record("2026-12-01", 20), {"date": "bad-date", "minutes": 30}]
        self.assertEqual(len(stats.daily_totals(records)), 1)


class SubjectTotalsTests(unittest.TestCase):
    def test_sorted_desc(self) -> None:
        records = [
            record("2026-12-01", 30, "英语"),
            record("2026-12-02", 120, "数学"),
            record("2026-12-03", 60, "英语"),
        ]
        totals = stats.subject_totals(records)
        self.assertEqual(list(totals), ["数学", "英语"])
        self.assertEqual(totals["英语"], 90)

    def test_default_subject(self) -> None:
        totals = stats.subject_totals([{"date": "2026-12-01", "minutes": 10}])
        self.assertEqual(totals, {"未分类": 10})


class FilterTests(unittest.TestCase):
    def test_keep_window(self) -> None:
        records = [record("2026-12-10", 60), record("2026-12-01", 60)]
        recent = stats.filter_recent(records, days=3, today=date(2026, 12, 12))
        self.assertEqual([item["date"] for item in recent], ["2026-12-10"])

    def test_includes_today(self) -> None:
        records = [record("2026-12-12", 60)]
        recent = stats.filter_recent(records, days=1, today=date(2026, 12, 12))
        self.assertEqual(len(recent), 1)

    def test_invalid_days(self) -> None:
        with self.assertRaises(ValueError):
            stats.filter_recent([], days=0)


class StreakTests(unittest.TestCase):
    def test_current_streak_counts_back(self) -> None:
        records = [
            record("2026-12-10", 30),
            record("2026-12-11", 30),
            record("2026-12-12", 30),
        ]
        self.assertEqual(stats.current_streak(records, today=date(2026, 12, 12)), 3)

    def test_today_not_logged_yet(self) -> None:
        records = [record("2026-12-10", 30), record("2026-12-11", 30)]
        self.assertEqual(stats.current_streak(records, today=date(2026, 12, 12)), 2)

    def test_broken_streak(self) -> None:
        records = [record("2026-12-01", 30), record("2026-12-11", 30)]
        self.assertEqual(stats.current_streak(records, today=date(2026, 12, 12)), 1)

    def test_empty(self) -> None:
        self.assertEqual(stats.current_streak([], today=date(2026, 12, 12)), 0)

    def test_longest_streak(self) -> None:
        records = [
            record("2026-12-01", 30),
            record("2026-12-02", 30),
            record("2026-12-03", 30),
            record("2026-12-07", 30),
            record("2026-12-08", 30),
        ]
        self.assertEqual(stats.longest_streak(records), 3)


class FormatTests(unittest.TestCase):
    def test_hours_and_minutes(self) -> None:
        self.assertEqual(stats.format_minutes(90), "1小时30分")

    def test_whole_hours(self) -> None:
        self.assertEqual(stats.format_minutes(120), "2小时")

    def test_only_minutes(self) -> None:
        self.assertEqual(stats.format_minutes(45), "45分钟")


if __name__ == "__main__":
    unittest.main()
