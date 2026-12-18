#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Host checks for flat module staging and stable repack inputs."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
from module_list import index_modules, read_depmod


class ModuleStagingTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "kernel"
        self.stage = self.root / "ws/lib/modules/6.18.67-test"
        self.stage.mkdir(parents=True)
        self.dest = self.root / "ramdisk/lib/modules"
        self.dest.mkdir(parents=True)
        (self.dest / "old.ko").write_text("original")
        (self.stage / "new.ko").write_text("fresh")
        self.names = self.root / "list"
        self.names.write_text("new.ko\n")
        self.depmod = self.root / "depmod"
        self.depmod.write_text("""#!/bin/sh
set -eu
cd "$2/lib/modules/$3"
touch modules.alias modules.softdep
echo "new.ko:" > modules.dep
""")
        self.depmod.chmod(0o755)

    def recovery(self, *extra):
        return subprocess.run([
            sys.executable, "-B", TOOLS / "stage-recovery-modules.py",
            "--staging", self.stage, "--list", self.names, "--dest", self.dest,
            "--load-list", self.names, "--recovery-load-list", self.names,
            "--strip", "true", "--depmod", self.depmod, *extra,
        ], capture_output=True, text=True)

    def test_duplicate_priority_is_relative_to_release(self):
        for paths in (("kernel/drivers", "extra/vendor/kernel"),
                      ("extra/driver", "kernel/soc")):
            release = self.stage / paths[0].split("/")[0]
            for sub in paths:
                (release / sub).mkdir(parents=True)
                (release / sub / "mtk-socinfo.ko").touch()
            chosen = index_modules(release)["mtk-socinfo.ko"]
            self.assertEqual(chosen.relative_to(release).parts[0], "kernel")

    def test_ambiguous_duplicate_rejected(self):
        for sub in ("kernel/drivers", "kernel/soc"):
            (self.stage / sub).mkdir(parents=True)
            (self.stage / sub / "new.ko").touch()
        result = self.recovery()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ambiguous module new.ko", result.stderr)
        self.assertTrue((self.dest / "old.ko").exists())

    def test_depmod_coverage_and_flattening(self):
        dep = self.root / "modules.dep"
        dep.write_text("extra/a.ko: kernel/b.ko\nkernel/b.ko:\n")
        args = (dep, ["a.ko", "b.ko"], "/vendor_dlkm/lib/modules")
        deps, lines = read_depmod(*args)
        self.assertEqual(deps, {"a.ko": ["b.ko"], "b.ko": []})
        self.assertEqual(lines, ["/vendor_dlkm/lib/modules/a.ko: /vendor_dlkm/lib/modules/b.ko",
                                 "/vendor_dlkm/lib/modules/b.ko:"])
        for text in ("a.ko:\n", "a.ko:\nb.ko: x.ko\n", "a.ko:\na.ko:\nb.ko:\n", "a.ko\nb.ko:\n"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                dep.write_text(text)
                read_depmod(*args)

    def test_failed_recovery_keeps_previous_files(self):
        self.depmod.write_text(self.depmod.read_text().replace("new.ko:", ""))
        for args in (("--strip", "false"), ("--depmod", "false"), (), ("--version", "7.3/../../foo")):
            with self.subTest(args=args):
                result = self.recovery(*args)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual((self.dest / "old.ko").read_text(), "original")
                self.assertEqual(list(self.dest.parent.iterdir()), [self.dest])
                self.assertFalse((self.dest / "new.ko").exists())

    def test_recovery_rejects_symlink_destination(self):
        previous = self.dest.rename(self.root / "previous")
        self.dest.symlink_to(previous)
        result = self.recovery()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("symlink", result.stderr)
        self.assertEqual((previous / "old.ko").read_text(), "original")

    def test_successful_recovery_publishes_clean_tree(self):
        self.dest.chmod(0o755)
        result = self.recovery()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.dest.stat().st_mode & 0o777, 0o755)
        self.assertEqual(list(self.dest.parent.iterdir()), [self.dest])
        self.assertFalse((self.dest / "old.ko").exists())
        self.assertEqual((self.dest / "new.ko").read_text(), "fresh")
        for name in ("modules.load", "modules.load.recovery"):
            self.assertEqual((self.dest / name).read_text(), "new.ko\n")
        self.assertEqual((self.dest / "modules.dep").read_text(), "/lib/modules/new.ko:\n")


if __name__ == "__main__":
    unittest.main()
