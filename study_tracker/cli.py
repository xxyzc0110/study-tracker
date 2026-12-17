"""命令行入口：log / list / stats / streak / export。"""

from __future__ import annotations

import argparse
import csv
import sys
import unicodedata
from datetime import date
from typing import Any, Sequence

from . import __version__, stats
from .storage import StorageError, add_record, load_records


def build_parser() -> argparse.ArgumentParser:
    """构造命令行参数解析器。"""
    parser = argparse.ArgumentParser(
        prog="study-tracker",
        description="命令行学习打卡与统计工具",
    )
    parser.add_argument(
        "--data",
        metavar="PATH",
        help="数据文件路径，默认 ~/.study_tracker/records.json",
    )
    parser.add_argument("--version", action="version", version=f"study-tracker {__version__}")

    subparsers = parser.add_subparsers(dest="command", required=True)

    log_parser = subparsers.add_parser("log", help="记录一次学习")
    log_parser.add_argument("minutes", type=int, help="学习时长，单位分钟")
    log_parser.add_argument("-s", "--subject", default="未分类", help="科目，如 数学 / 408 / 英语")
    log_parser.add_argument("-d", "--date", help="日期 YYYY-MM-DD，默认今天")
    log_parser.add_argument("-n", "--note", default="", help="备注")

    list_parser = subparsers.add_parser("list", help="查看最近的记录")
    list_parser.add_argument("-n", "--limit", type=int, default=10, help="显示条数，默认 10")

    stats_parser = subparsers.add_parser("stats", help="查看统计概览")
    stats_parser.add_argument("--days", type=int, default=7, help="统计最近多少天，默认 7")

    subparsers.add_parser("streak", help="查看连续打卡天数")

    subparsers.add_parser("today", help="查看今天的学习情况")

    export_parser = subparsers.add_parser("export", help="导出为 CSV")
    export_parser.add_argument("path", help="CSV 输出路径")

    return parser


def display_width(text: str) -> int:
    """按终端显示宽度计算字符串长度，中文等全角字符算两格。"""
    return sum(
        2 if unicodedata.east_asian_width(char) in ("W", "F") else 1 for char in text
    )


def pad(text: str, width: int) -> str:
    """按显示宽度右补空格，保证中文混排时能对齐。"""
    return text + " " * max(0, width - display_width(text))


def _fail(message: str) -> int:
    print(f"出错了：{message}", file=sys.stderr)
    return 1


def cmd_log(args: argparse.Namespace) -> int:
    try:
        record = add_record(
            {
                "minutes": args.minutes,
                "subject": args.subject,
                "date": args.date,
                "note": args.note,
            },
            args.data,
        )
    except (ValueError, StorageError) as exc:
        return _fail(str(exc))

    summary = f"{record['date']}  {record['subject']}  {stats.format_minutes(record['minutes'])}"
    print(f"已记录：{summary}")
    if record["note"]:
        print(f"备注：{record['note']}")

    streak = stats.current_streak(load_records(args.data))
    print(f"当前连续打卡 {streak} 天")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    if args.limit <= 0:
        return _fail("--limit 必须大于 0")

    try:
        records = load_records(args.data)
    except StorageError as exc:
        return _fail(str(exc))

    if not records:
        print("还没有任何记录，先用 log 子命令记一笔吧。")
        return 0

    recent = records[-args.limit :]
    print(pad("日期", 14) + pad("科目", 10) + pad("时长", 14) + "备注")
    print("-" * 52)
    for record in reversed(recent):
        duration = stats.format_minutes(int(record.get("minutes", 0)))
        print(
            pad(str(record.get("date", "?")), 14)
            + pad(str(record.get("subject", "未分类")), 10)
            + pad(duration, 14)
            + str(record.get("note", ""))
        )
    return 0


def cmd_stats(args: argparse.Namespace) -> int:
    if args.days <= 0:
        return _fail("--days 必须大于 0")

    try:
        all_records = load_records(args.data)
    except StorageError as exc:
        return _fail(str(exc))

    if not all_records:
        print("还没有任何记录，先用 log 子命令记一笔吧。")
        return 0

    recent = stats.filter_recent(all_records, args.days)
    if not recent:
        print(f"最近 {args.days} 天没有记录。")
        return 0

    totals = stats.daily_totals(recent)
    total = stats.total_minutes(recent)
    active_days = len(totals)

    print(f"统计区间：最近 {args.days} 天")
    print(f"累计时长：{stats.format_minutes(total)}")
    print(f"打卡天数：{active_days} 天")
    print(f"日均时长：{stats.format_minutes(total // active_days)}（只算打卡日）")
    print(f"最长连续：{stats.longest_streak(all_records)} 天")

    print("\n科目分布：")
    for subject, minutes in stats.subject_totals(recent).items():
        share = minutes / total * 100
        bar = "█" * max(1, round(share / 5))
        print(
            "  "
            + pad(subject, 10)
            + pad(stats.format_minutes(minutes), 14)
            + pad(f"{share:.1f}%", 8)
            + bar
        )

    print("\n每日明细：")
    for day, minutes in totals.items():
        print("  " + pad(day.strftime("%m-%d"), 8) + stats.format_minutes(minutes))
    return 0


def cmd_streak(args: argparse.Namespace) -> int:
    try:
        records = load_records(args.data)
    except StorageError as exc:
        return _fail(str(exc))

    if not records:
        print("还没有任何记录，今天开始打卡吧。")
        return 0

    current = stats.current_streak(records)
    longest = stats.longest_streak(records)
    today = date.today()
    today_minutes = stats.daily_totals(records).get(today, 0)

    if today_minutes:
        print(f"今天已学习 {stats.format_minutes(today_minutes)}，连续 {current} 天。")
    else:
        print(f"今天还没打卡，别断了 {current} 天的记录。")

    print(f"历史最长连续：{longest} 天")
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    try:
        records = load_records(args.data)
    except StorageError as exc:
        return _fail(str(exc))

    if not records:
        print("没有可导出的记录。")
        return 0

    try:
        with open(args.path, "w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(
                handle,
                fieldnames=["date", "minutes", "subject", "note", "created_at"],
            )
            writer.writeheader()
            for record in records:
                writer.writerow(
                    {
                        "date": record.get("date", ""),
                        "minutes": record.get("minutes", 0),
                        "subject": record.get("subject", ""),
                        "note": record.get("note", ""),
                        "created_at": record.get("created_at", ""),
                    }
                )
    except OSError as exc:
        return _fail(f"无法写入 {args.path}：{exc}")

    print(f"已导出 {len(records)} 条记录到 {args.path}")
    return 0


def cmd_today(args: argparse.Namespace) -> int:
    try:
        records = load_records(args.data)
    except StorageError as exc:
        return _fail(str(exc))

    day_key = date.today().strftime("%Y-%m-%d")
    today_records = [item for item in records if item.get("date") == day_key]

    if not today_records:
        streak = stats.current_streak(records)
        print(f"今天还没有记录，当前连续 {streak} 天，别断了。")
        return 0

    total = stats.total_minutes(today_records)
    print(f"今天已学习 {stats.format_minutes(total)}，共 {len(today_records)} 条记录")
    for subject, minutes in stats.subject_totals(today_records).items():
        print("  " + pad(subject, 10) + stats.format_minutes(minutes))
    return 0


HANDLERS = {
    "log": cmd_log,
    "list": cmd_list,
    "stats": cmd_stats,
    "streak": cmd_streak,
    "today": cmd_today,
    "export": cmd_export,
}


def main(argv: Sequence[str] | None = None) -> int:
    """程序主入口，返回进程退出码。"""
    parser = build_parser()
    args = parser.parse_args(argv)
    handler = HANDLERS[args.command]
    return handler(args)


if __name__ == "__main__":
    raise SystemExit(main())
