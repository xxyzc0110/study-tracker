"""命令行层的端到端测试。"""

from __future__ import annotations

import csv
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import date
from io import StringIO
from pathlib import Path

from study_tracker import cli


class CliTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.data_file = str(Path(self.temp_dir.name) / "records.json")

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def run_cli(self, *args: str) -> tuple[int, str, str]:
        """执行一条命令，返回退出码与标准输出、标准错误。"""
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.main(["--data", self.data_file, *args])
        return code, out.getvalue(), err.getvalue()

    def test_log_then_list(self) -> None:
        code, out, _ = self.run_cli("log", "90", "-s", "408", "-d", "2026-12-10")
        self.assertEqual(code, 0)
        self.assertIn("1小时30分", out)

        code, out, _ = self.run_cli("list")
        self.assertEqual(code, 0)
        self.assertIn("408", out)

    def test_log_rejects_bad_minutes(self) -> None:
        code, _, err = self.run_cli("log", "-5")
        self.assertEqual(code, 1)
        self.assertIn("大于 0", err)

    def test_stats_empty(self) -> None:
        code, out, _ = self.run_cli("stats")
        self.assertEqual(code, 0)
        self.assertIn("还没有任何记录", out)

    def test_today_without_records(self) -> None:
        code, out, _ = self.run_cli("today")
        self.assertEqual(code, 0)
        self.assertIn("今天还没有记录", out)

    def test_today_after_logging(self) -> None:
        today_key = date.today().strftime("%Y-%m-%d")
        self.run_cli("log", "30", "-s", "408", "-d", today_key)

        code, out, _ = self.run_cli("today")
        self.assertEqual(code, 0)
        self.assertIn("30分钟", out)
        self.assertIn("408", out)

    def test_export_csv(self) -> None:
        self.run_cli("log", "60", "-s", "数学")
        csv_path = Path(self.temp_dir.name) / "out.csv"

        code, out, _ = self.run_cli("export", str(csv_path))
        self.assertEqual(code, 0)
        self.assertIn("已导出", out)

        with open(csv_path, encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["subject"], "数学")


if __name__ == "__main__":
    unittest.main()
