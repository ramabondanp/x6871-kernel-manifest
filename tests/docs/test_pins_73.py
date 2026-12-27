# SPDX-License-Identifier: GPL-2.0-only
"""Compare pins and patch counts written in the 7.3 docs with the manifest."""
from pathlib import Path
import re
import runpy
import unittest


ROOT = Path(__file__).resolve().parents[2]
PROFILE = ROOT / "profiles/7.3"
DOCS = ROOT / "docs/7.3"
AOSP = "https://android.googlesource.com/kernel/common/+/"


class DocumentedPins(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.aosp = runpy.run_path(str(PROFILE / "tools/build/pins.py"))["common_pins"]()[1]
        cls.status = (DOCS / "STATUS.md").read_text(encoding="utf-8")
        cls.upstream = (DOCS / "UPSTREAM.md").read_text(encoding="utf-8")

    def test_status_base(self):
        self.assertIn(AOSP + self.aosp, self.status)

    def test_upstream_base_and_count(self):
        intro = self.upstream.split("\n## ", 1)[0]
        self.assertIn(AOSP + self.aosp, intro)
        count = int(re.search(r"\*\*(\d+) commit upstream\*\*", intro)[1])
        active = len(re.findall(r"\| Active \|$", self.upstream, re.MULTILINE))
        groups = [int(n) for n in re.findall(r"^\| \[[^|]+\| (\d+) \|", intro, re.MULTILINE)]
        self.assertEqual((count, sum(groups)), (active, active))

    def test_short_sha_matches_link(self):
        for page in sorted(DOCS.rglob("*.md")):
            for short, full in re.findall(r"\[(?:\w+ )?`([0-9a-f]{7,40})`\]\(https://[^)\s]+/([0-9a-f]{40})\)",
                                          page.read_text(encoding="utf-8")):
                with self.subTest(page=page.name, short=short):
                    self.assertTrue(full.startswith(short))


if __name__ == "__main__":
    unittest.main()
