#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Regression checks for the stable header audit and static GKI list."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

KLEAF = Path(__file__).resolve().parents[2] / "tools/kleaf"


class KleafMaintenanceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.gki = self.root / "common"
        (self.gki / "include/linux").mkdir(parents=True)
        (self.gki / "include/linux/module.h").touch()
        (self.gki / "Makefile").write_text("VERSION = 6\nPATCHLEVEL = 18\n")
        self.source = self.gki / "bazel/modules_private.bzl"
        self.source.parent.mkdir()
        self.source.write_text(
            '_COMMON_GKI_MODULES_LIST = ["b.ko", "a.ko"]  # "ignore.ko"\n'
            '_ARM64_GKI_MODULES_LIST = ["a.ko", "arm.ko"]\n'
        )
        self.output = self.root / "output.bzl"
        self.output.write_text('"//common:missing.h",\n')

    def command(self, script, *args):
        return subprocess.run([sys.executable, "-B", KLEAF / script, "--gki", self.gki, *args],
                              cwd=self.root, text=True, capture_output=True)

    def audit(self, *args):
        return self.command("audit-6.18-ack-headers.py", "--headers", self.output, *args)

    def generate(self):
        return self.command("gen-6.18-gki-modules.py", "--out", self.output)

    def test_invalid_tree_preserves_output(self):
        original = self.output.read_bytes()
        for makefile in ("VERSION = 7\nPATCHLEVEL = 3\n", None):
            if makefile:
                (self.gki / "Makefile").write_text(makefile)
            else:
                self.gki = self.root / "missing"
            for result in (self.audit("--apply"), self.generate()):
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("--gki", result.stderr)
                self.assertEqual(self.output.read_bytes(), original)

    def test_audit_requires_matches_and_explicit_apply(self):
        original = self.output.read_text()
        self.assertNotEqual(self.audit("--apply").returncode, 0)
        self.assertEqual(self.output.read_text(), original)
        keep = '# "//common:archived.h",\n"//common:include/linux/module.h".format(kernel_version),\n'
        self.output.write_text(keep + original)
        result = self.audit()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("missing.h", result.stdout)
        self.assertEqual(self.output.read_text(), keep + original)
        result = self.audit("--apply")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.output.read_text(), keep)

    def test_generate_order_and_invalid_source(self):
        result = self.generate()
        self.assertEqual(result.returncode, 0, result.stderr)
        text = self.output.read_text()
        self.assertNotIn(str(self.root), text)
        self.assertTrue(text.endswith('GKI_MODULES = [\n    "b.ko",\n    "a.ko",\n    "arm.ko",\n]\n'))
        self.source.write_text(self.source.read_text().replace('"arm.ko"', 'other_modules()'))
        self.assertNotEqual(self.generate().returncode, 0)
        self.assertEqual(self.output.read_text(), text)


if __name__ == "__main__":
    unittest.main()
