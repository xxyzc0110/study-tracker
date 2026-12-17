"""存储模块的单元测试。"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from study_tracker import storage


class NormalizeTests(unittest.TestCase):
    def test_fill_defaults(self) -> None:
        record = storage.normalize_record({"minutes": 60, "date": "2026-12-01"})
        self.assertEqual(record["minutes"], 60)
        self.assertEqual(record["subject"], "未分类")
        self.assertEqual(record["note"], "")
        self.assertTrue(record["created_at"])

    def test_reject_zero(self) -> None:
        with self.assertRaises(ValueError):
            storage.normalize_record({"minutes": 0})

    def test_reject_too_long(self) -> None:
        with self.assertRaises(ValueError):
            storage.normalize_record({"minutes": 24 * 60 + 1})

    def test_reject_bad_date(self) -> None:
        with self.assertRaises(ValueError):
            storage.normalize_record({"minutes": 10, "date": "2026/12/01"})

    def test_strip_subject(self) -> None:
        record = storage.normalize_record({"minutes": 10, "subject": "  数学  "})
        self.assertEqual(record["subject"], "数学")


class FileTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.data_file = Path(self.temp_dir.name) / "records.json"

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_missing_file_returns_empty(self) -> None:
        self.assertEqual(storage.load_records(self.data_file), [])

    def test_add_and_reload(self) -> None:
        storage.add_record({"minutes": 45, "date": "2026-12-02", "subject": "英语"}, self.data_file)
        storage.add_record({"minutes": 30, "date": "2026-12-01", "subject": "数学"}, self.data_file)

        records = storage.load_records(self.data_file)
        self.assertEqual(len(records), 2)
        self.assertEqual(records[0]["date"], "2026-12-01")
        self.assertEqual(records[1]["subject"], "英语")

    def test_broken_json_raises(self) -> None:
        self.data_file.write_text("{not json", encoding="utf-8")
        with self.assertRaises(storage.StorageError):
            storage.load_records(self.data_file)

    def test_empty_file_returns_empty(self) -> None:
        self.data_file.write_text("   ", encoding="utf-8")
        self.assertEqual(storage.load_records(self.data_file), [])

    def test_saved_file_is_readable_json(self) -> None:
        storage.save_records([{"date": "2026-12-01", "minutes": 30}], self.data_file)
        payload = json.loads(self.data_file.read_text(encoding="utf-8"))
        self.assertEqual(payload["version"], 1)
        self.assertEqual(len(payload["records"]), 1)


if __name__ == "__main__":
    unittest.main()
