#!/usr/bin/env python3
"""Regression tests for memory-bank/backlog.md and split backlog layouts."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().with_name("check-backlog.py")


class BacklogCheckTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.project = Path(self.tmp.name)
        self.mb = self.project / "memory-bank"
        self.mb.mkdir()

    def run_check(self) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--quiet", str(self.project)],
            capture_output=True, text=True,
        )

    def write(self, relative: str, text: str) -> Path:
        path = self.mb / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def test_single_file_clean(self) -> None:
        self.write("backlog.md", """# Backlog
## Tech Debt
- **TD-001** — open item.

## Closed
- **TD-002** — finished item.
""")
        self.assertEqual(self.run_check().returncode, 0)

    def test_split_layout_checks_all_files_and_closed_history(self) -> None:
        self.write("backlog.md", """# Backlog index
- [Tech Debt](backlog/tech-debt.md)
- [Queue](backlog/queue.md)
- [Closed](backlog/closed.md)
""")
        self.write("backlog/tech-debt.md", """## Tech Debt
- **TD-001** — still open.
- **TD-002** — ✅ Done (2026-12-15) — see `## Closed`.
""")
        self.write("backlog/queue.md", """## Registry — phased queue
- **REG-01** — ✅ Done (task-id, 2026-12-15) — see `../archive/archive-REG-01.md`.
""")
        self.write("backlog/closed.md", """## Closed
- **TD-002** — finished item.
""")
        self.write("archive/archive-REG-01.md", "done\n")
        self.assertEqual(self.run_check().returncode, 0)

    def test_split_detects_done_entry_without_closed_record(self) -> None:
        self.write("backlog.md", "# Backlog index\n")
        self.write("backlog/tech-debt.md", "## Tech Debt\n- **TD-001** — ✅ Done (2026-12-15).\n")
        self.write("backlog/closed.md", "## Closed\n")
        result = self.run_check()
        self.assertEqual(result.returncode, 1)

    def test_split_detects_duplicate_open_id_in_same_section(self) -> None:
        self.write("backlog.md", "# Backlog index\n")
        self.write("backlog/a.md", "## Tech Debt\n- **TD-001** — first.\n")
        self.write("backlog/b.md", "## Tech Debt\n- **TD-001** — duplicate.\n")
        self.write("backlog/closed.md", "## Closed\n")
        result = self.run_check()
        self.assertEqual(result.returncode, 1)

    def test_split_detects_broken_archive_pointer(self) -> None:
        self.write("backlog.md", "# Backlog index\n")
        self.write("backlog/queue.md", "## Queue\n- **Q-01** — ✅ Done — see `../archive/missing.md`.\n")
        self.write("backlog/closed.md", "## Closed\n")
        result = self.run_check()
        self.assertEqual(result.returncode, 1)

    def test_split_closed_file_counts_records_without_heading(self) -> None:
        self.write("backlog.md", "# Backlog index\n")
        self.write("backlog/queue.md", "## Queue\n- **Q-01** — ✅ Done — see `## Closed`.\n")
        self.write("backlog/closed.md", "- **Q-01** — archived record.\n")
        self.assertEqual(self.run_check().returncode, 0)


if __name__ == "__main__":
    unittest.main()
