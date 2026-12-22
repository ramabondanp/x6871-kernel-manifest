# SPDX-License-Identifier: GPL-2.0-only
"""Regression tests for Markdown links in active and archived documents."""
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[2] / "tools/check-doc-links.py"
checker = runpy.run_path(str(SCRIPT))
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

    def test_wrapped_labels_keep_start_line(self):
        self.page.write_text(
            "Intro\n[hasil dan batas\nuji](STATUS.md#uji) [dua](#uji-1)\n"
            "[terpisah\n  \nparagraf](bukan-tautan.md)\n"
            "[judul\nyang\nhilang](#hilang)\n", encoding="utf-8")
        self.assertEqual(list(checker["links"](self.page)), [
            (2, "STATUS.md#uji"), (3, "#uji-1"), (7, "#hilang"),
        ])


class ArchiveLinks(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.script = root / "tools" / SCRIPT.name
        self.script.parent.mkdir()
        shutil.copyfile(SCRIPT, self.script)
        self.docs = root / "docs"
        self.archive = self.docs / "archive/7.3/OLD.md"
        self.archive.parent.mkdir(parents=True)
        (self.docs / "README.md").write_text("[Build](BUILD.md)\n", encoding="utf-8")
        (self.docs / "BUILD.md").write_text("## Build\n", encoding="utf-8")

    def check(self, content):
        self.archive.write_text(content, encoding="utf-8")
        return subprocess.run([sys.executable, "-B", str(self.script)],
                              capture_output=True, text=True)

    def test_archive_links_fail_on_missing_file_and_heading(self):
        result = self.check("[Plan](PLAN.md)\n[Old](../../BUILD.md#old)\n")
        self.assertEqual(result.returncode, 1)
        self.assertIn("docs/archive/7.3/OLD.md:1: PLAN.md", result.stdout)
        self.assertIn("docs/archive/7.3/OLD.md:2: ../../BUILD.md#old", result.stdout)

    def test_wrapped_archive_link_fails_on_missing_target(self):
        result = self.check("Catatan\n[Patch AOSP dan validasi\nlokal](hilang.md)\n")
        self.assertEqual(result.returncode, 1)
        self.assertIn("docs/archive/7.3/OLD.md:2: hilang.md", result.stdout)

    def test_index_only_requires_active_documents(self):
        content = "[Build](../../BUILD.md#build)\n"
        result = self.check(content)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        (self.docs / "NEW.md").write_text("# New\n", encoding="utf-8")
        result = self.check(content)
        self.assertEqual(result.returncode, 1)
        self.assertIn("docs/NEW.md", result.stdout)
