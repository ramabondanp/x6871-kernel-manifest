# SPDX-License-Identifier: GPL-2.0-only
"""Keep issue IDs unique and link each tracker entry to its own section."""
from pathlib import Path
import re
import runpy
import unittest


ROOT = Path(__file__).resolve().parents[2]
PROFILE = ROOT / "docs/7.3"
CHECKER = runpy.run_path(str(ROOT / "tools/check-doc-links.py"))
ISSUE = r"[A-Z]+-[0-9]{3}"


class IssueIndex(unittest.TestCase):
    def test_tracker_matches_issue_headings(self):
        expected = {}
        for page in sorted(PROFILE.rglob("*.md")):
            text = CHECKER["strip_blocks"](page.read_text(encoding="utf-8"))
            for key in re.findall(rf"^### ({ISSUE})$", text, re.MULTILINE):
                self.assertNotIn(key, expected, f"Duplicate issue {key} in {page}")
                expected[key] = f"{page.relative_to(PROFILE).as_posix()}#{key.lower()}"

        tracker = (PROFILE / "TRACKER.md").read_text(encoding="utf-8")
        entries = re.findall(
            rf"^\| \[({ISSUE})\]\(([^)]+)\) \|",
            CHECKER["strip_blocks"](tracker), re.MULTILINE,
        )
        self.assertTrue(expected)
        self.assertCountEqual(entries, expected.items())
