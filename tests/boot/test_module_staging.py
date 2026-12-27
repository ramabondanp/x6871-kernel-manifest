#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Host checks for flat module staging inputs."""

from pathlib import Path
import sys
import tempfile
import unittest

TOOLS = Path(__file__).resolve().parents[2] / "tools"
sys.path.insert(0, str(TOOLS))
from module_list import index_modules, read_depmod


class ModuleStagingTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.stage = self.root / "lib/modules/7.3.11-test"
        self.stage.mkdir(parents=True)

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
        with self.assertRaisesRegex(ValueError, "ambiguous module new.ko"):
            index_modules(self.stage)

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


if __name__ == "__main__":
    unittest.main()
