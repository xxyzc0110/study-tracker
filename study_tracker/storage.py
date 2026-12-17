"""本地 JSON 存储：负责读写学习记录并做字段校验。"""

from __future__ import annotations

import json
import os
from datetime import date, datetime
from pathlib import Path
from typing import Any, Iterable

DATE_FORMAT = "%Y-%m-%d"
DEFAULT_SUBJECT = "未分类"
MAX_MINUTES_PER_RECORD = 24 * 60

DEFAULT_DATA_FILE = Path.home() / ".study_tracker" / "records.json"


class StorageError(RuntimeError):
    """读写数据文件失败时抛出。"""


def resolve_path(path: str | os.PathLike[str] | None = None) -> Path:
    """解析数据文件路径，未指定时使用默认位置。"""
    if path is None:
        return DEFAULT_DATA_FILE
    return Path(path).expanduser()


def normalize_record(raw: dict[str, Any]) -> dict[str, Any]:
    """校验一条记录并补全缺省字段。

    合法输入返回规范化后的新字典，任何字段越界都抛出 ValueError。
    """
    if "minutes" not in raw:
        raise ValueError("记录缺少 minutes 字段")

    try:
        minutes = int(raw["minutes"])
    except (TypeError, ValueError) as exc:
        raise ValueError(f"minutes 必须是整数，实际收到 {raw['minutes']!r}") from exc
    if minutes <= 0:
        raise ValueError("学习时长必须大于 0 分钟")
    if minutes > MAX_MINUTES_PER_RECORD:
        raise ValueError("单条记录不能超过 24 小时，请拆成多条")

    raw_date = raw.get("date") or date.today().strftime(DATE_FORMAT)
    try:
        day = datetime.strptime(str(raw_date), DATE_FORMAT).date()
    except ValueError as exc:
        raise ValueError(f"date 必须是 YYYY-MM-DD 格式，实际收到 {raw_date!r}") from exc

    subject = str(raw.get("subject") or "").strip() or DEFAULT_SUBJECT
    note = str(raw.get("note") or "").strip()
    created_at = str(raw.get("created_at") or datetime.now().isoformat(timespec="seconds"))

    return {
        "date": day.strftime(DATE_FORMAT),
        "minutes": minutes,
        "subject": subject,
        "note": note,
        "created_at": created_at,
    }


def load_records(path: str | os.PathLike[str] | None = None) -> list[dict[str, Any]]:
    """读取全部记录；文件不存在时返回空列表。"""
    target = resolve_path(path)
    if not target.exists():
        return []

    try:
        text = target.read_text(encoding="utf-8")
    except OSError as exc:
        raise StorageError(f"无法读取数据文件 {target}：{exc}") from exc

    if not text.strip():
        return []

    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise StorageError(f"数据文件不是合法 JSON（{target}）：{exc}") from exc

    if isinstance(payload, dict):
        payload = payload.get("records", [])
    if not isinstance(payload, list):
        raise StorageError(f"数据文件结构不正确（{target}）：顶层应为记录数组")

    return [item for item in payload if isinstance(item, dict)]


def save_records(
    records: Iterable[dict[str, Any]],
    path: str | os.PathLike[str] | None = None,
) -> Path:
    """把记录整体写回磁盘，先写临时文件再替换，避免中途失败损坏数据。"""
    target = resolve_path(path)
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise StorageError(f"无法创建目录 {target.parent}：{exc}") from exc

    payload = {"version": 1, "records": list(records)}
    temp_file = target.with_name(target.name + ".tmp")

    try:
        temp_file.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        temp_file.replace(target)
    except OSError as exc:
        raise StorageError(f"无法写入数据文件 {target}：{exc}") from exc

    return target


def add_record(
    raw: dict[str, Any],
    path: str | os.PathLike[str] | None = None,
) -> dict[str, Any]:
    """追加一条记录并按日期排序后落盘。"""
    records = load_records(path)
    record = normalize_record(raw)
    records.append(record)
    records.sort(key=lambda item: (item.get("date", ""), item.get("created_at", "")))
    save_records(records, path)
    return record
