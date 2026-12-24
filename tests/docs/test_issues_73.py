# SPDX-License-Identifier: GPL-2.0-only
"""Keep issue IDs unique, linked to their own section and in the same stage."""
from pathlib import Path
import re
import runpy
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
PROFILE = ROOT / "docs/7.3"
CHECKER = runpy.run_path(str(ROOT / "tools/check-doc-links.py"))
ISSUE = r"[A-Z]+-[0-9]{3}"


class IssueIndex(unittest.TestCase):
    def check_index(self, profile):
        expected = {}
        for page in sorted(profile.rglob("*.md")):
            # An earlier heading with the same slug would steal the tracker link.
            for level, title, slug in CHECKER["atx_headings"](page):
                key = slug.upper()
                if not re.fullmatch(ISSUE, key):
                    continue
                self.assertNotIn(key, expected, f"Duplicate issue {key} in {page}")
                self.assertEqual((level, title), (3, key), f"Use ### {key} in {page}")
                expected[key] = f"{page.relative_to(profile).as_posix()}#{slug}"

        tracker = (profile / "TRACKER.md").read_text(encoding="utf-8")
        entries = re.findall(
            rf"^ {{0,3}}\|?[ \t]*\[({ISSUE})\]\(([^)\s]+)\)[ \t]*\|",
            CHECKER["strip_blocks"](tracker), re.MULTILINE,
        )
        self.assertTrue(expected)
        self.assertCountEqual(entries, expected.items())

    def test_tracker_matches_issue_headings(self):
        self.check_index(PROFILE)

    def check_stages(self, profile):
        """Compare the tracker column with the stage line below each issue."""
        guide = (profile / "README.md").read_text(encoding="utf-8")
        table = guide.split("| Tahap |", 1)[1].split("\n\n", 1)[0]
        known = set(re.findall(r"^\| (\w+) \|", table, re.MULTILINE))
        self.assertTrue(known)
        expected = {}
        for page in sorted(profile.rglob("*.md")):
            text = CHECKER["strip_blocks"](page.read_text(encoding="utf-8"))
            for issue, line in re.findall(rf"^### ({ISSUE})[ \t]*\n+(.*)$", text, re.MULTILINE):
                stage = re.fullmatch(r"\*\*.+\*\* · ((\w+)(?: \([^)]+\))?)", line)
                self.assertTrue(stage, f"Missing stage below {issue} in {page}")
                self.assertIn(stage[2], known, f"Unknown stage for {issue} in {page}")
                expected[issue] = stage[1]
        tracker = (profile / "TRACKER.md").read_text(encoding="utf-8")
        actual = dict(re.findall(
            rf"^\| \[({ISSUE})\]\([^)\s]+\) \| ([^|]+?) \|", tracker, re.MULTILINE))
        self.assertTrue(expected)
        self.assertEqual(actual, expected)

    def test_tracker_matches_issue_stages(self):
        self.check_stages(PROFILE)

    def test_stale_or_unknown_stage_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            profile = Path(tmp)
            (profile / "README.md").write_text(
                "| Tahap | Arti |\n|---|---|\n| Terbuka | a |\n| Selesai | b |\n\n",
                encoding="utf-8")
            page, tracker = profile / "gpu.md", profile / "TRACKER.md"
            row = "| [GPU-001](gpu.md#gpu-001) | {} | Uji |\n"
            page.write_text("### GPU-001\n\n**Uji** · Selesai\n", encoding="utf-8")
            tracker.write_text(row.format("Selesai"), encoding="utf-8")
            self.check_stages(profile)
            tracker.write_text(row.format("Terbuka"), encoding="utf-8")
            with self.assertRaises(AssertionError):
                self.check_stages(profile)
            for line, error in (("**Uji** · Beres", "Unknown stage"), ("Uji", "Missing stage")):
                with self.subTest(line=line):
                    page.write_text(f"### GPU-001\n\n{line}\n", encoding="utf-8")
                    with self.assertRaisesRegex(AssertionError, error):
                        self.check_stages(profile)

    def test_duplicate_heading_cannot_take_over_anchor(self):
        with tempfile.TemporaryDirectory() as tmp:
            profile = Path(tmp)
            (profile / "TRACKER.md").write_text(
                "|ID|Gejala|\n|---|---|\n|[GPU-001](gpu.md#gpu-001)|Uji|\n",
                encoding="utf-8")
            page = profile / "gpu.md"
            page.write_text("### GPU-001\n", encoding="utf-8")
            self.check_index(profile)
            for heading in ("###  GPU-001  ", "### GPU-001 ###"):
                with self.subTest(heading=heading):
                    page.write_text(f"{heading}\n\n### GPU-001\n", encoding="utf-8")
                    with self.assertRaisesRegex(AssertionError, "Duplicate issue GPU-001"):
                        self.check_index(profile)
            page.write_text("## gpu-001\n\n### GPU-001\n", encoding="utf-8")
            with self.assertRaisesRegex(AssertionError, "Use ### GPU-001"):
                self.check_index(profile)
