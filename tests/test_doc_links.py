# SPDX-License-Identifier: GPL-2.0-only
"""Regression tests for Markdown links from active documents."""
from pathlib import Path
import runpy
import tempfile
import unittest


checker = runpy.run_path(str(Path(__file__).resolve().parents[1] / "tools/check-doc-links.py"))
valid_link = checker["valid_link"]


class HeadingLinks(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(checker["headings"].cache_clear)
        self.page = Path(tmp.name) / "STATUS.md"
        self.page.write_text("# Status 7.3\n## Uji\n## Uji\n", encoding="utf-8")

    def test_same_page_and_duplicate_headings(self):
        self.assertTrue(valid_link(self.page, "#status-73"))
        self.assertTrue(valid_link(self.page, "#uji-1"))
        self.assertFalse(valid_link(self.page, "#uji-2"))

    def test_cross_file_fragment(self):
        plan = self.page.with_name("D9 plan.md")
        plan.write_text("## D9.5 — [Topologi](STATUS.md) dan `sugov_ext`\n", encoding="utf-8")
        self.assertTrue(valid_link(self.page, "D9%20plan.md#d95--topologi-dan-sugov%5Fext"))
        self.assertFalse(valid_link(self.page, "D9%20plan.md#bagian-lama"))
        self.assertFalse(valid_link(self.page, "gone.md#uji"))

    def test_skip_examples_and_external_links(self):
        self.page.write_text(
            "```sh\n# command\n[link](fake.md)\n```\n"
            "<!--\n# hidden\n-->\n`[inline](fake.md)`\n[real](#uji)\n", encoding="utf-8")
        self.assertFalse(valid_link(self.page, "#command"))
        self.assertFalse(valid_link(self.page, "#hidden"))
        self.assertEqual(list(checker["links"](self.page)), [(9, "#uji")])
        self.assertIsNone(valid_link(self.page, "https://example.org/#outside"))
