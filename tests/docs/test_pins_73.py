# SPDX-License-Identifier: GPL-2.0-only
"""Compare pins written in the 7.3 docs with the manifest and full.lock."""
from pathlib import Path
import re
import unittest
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[2]
PROFILE = ROOT / "experiment/7.3"
DOCS = ROOT / "docs/7.3"
FORK = "https://github.com/ramabondanp/android_kernel_common-7.3/commit/"
AOSP = "https://android.googlesource.com/kernel/common/+/"


def section(text, heading):
    """Return one section up to the next heading of the same or a higher level."""
    level = heading.split(" ", 1)[0]
    body = text.split(f"\n{heading}\n", 1)[1]
    return re.split(rf"^#{{1,{len(level)}}} ", body, maxsplit=1, flags=re.MULTILINE)[0]


class DocumentedPins(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        manifest = ET.parse(PROFILE / "local_manifest-7.3.xml").getroot()
        common = manifest.find("project[@path='common']")
        cls.common = common.get("revision")
        cls.aosp = common.find("annotation[@name='x-aosp-revision']").get("value")
        cls.lock = dict(re.findall(r"^(\w+)=(\S+)$", (PROFILE / "full.lock").read_text(), re.MULTILINE))
        cls.status = (DOCS / "STATUS.md").read_text(encoding="utf-8")
        cls.upstream = (DOCS / "UPSTREAM.md").read_text(encoding="utf-8")

    def test_status_table(self):
        table = section(self.status, "## Pin aktif dan bukti per varian")
        pins = dict(re.findall(r"^\| (common|device|vendor) \| `([0-9a-f]{40})` \|$", table, re.MULTILINE))
        self.assertEqual(pins, {"common": self.common, "device": self.lock["commit"],
                                "vendor": self.lock["vendor_commit"]})
        self.assertIn(AOSP + self.aosp, table)

    def test_fork_summary(self):
        body = section(self.status, "## Fork common")
        self.assertIn(f"[common `{self.common[:12]}`]({FORK}{self.common})", body)

    def test_upstream_range_and_count(self):
        intro = self.upstream.split("\n## ", 1)[0]
        self.assertIn(AOSP + self.aosp, intro)
        self.assertIn(f"[`{self.common[:12]}`]({FORK}{self.common})", intro)
        count = int(re.search(r"\*\*(\d+) commit upstream\*\*", intro)[1])
        active = len(re.findall(r"\| Active \|$", self.upstream, re.MULTILINE))
        groups = [int(n) for n in re.findall(r"^\| \[[^|]+\| (\d+) \|", intro, re.MULTILINE)]
        self.assertEqual((count, sum(groups)), (active, active))
        self.assertIn(f"[{count} commit berasal dari upstream Linux](UPSTREAM.md)", self.status)

    def test_short_sha_matches_link(self):
        for page in sorted(DOCS.rglob("*.md")):
            for short, full in re.findall(r"\[(?:\w+ )?`([0-9a-f]{7,40})`\]\(https://[^)\s]+/([0-9a-f]{40})\)",
                                          page.read_text(encoding="utf-8")):
                with self.subTest(page=page.name, short=short):
                    self.assertTrue(full.startswith(short))


if __name__ == "__main__":
    unittest.main()
