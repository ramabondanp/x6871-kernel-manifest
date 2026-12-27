# SPDX-License-Identifier: GPL-2.0-only
"""Check the 7.3 source pins and the toolchain lock."""
from pathlib import Path
import re
import runpy
import subprocess
import tempfile
import unittest

PROFILE = Path(__file__).resolve().parents[2] / "profiles/7.3"
PINS = runpy.run_path(str(PROFILE / "tools/build/pins.py"))
clang_tool = runpy.run_path(str(PROFILE / "tools/audit/toolchain.py"))["clang_tool"]


class LockTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_source_pins(self):
        pins = PINS["read_lock"]()
        self.assertEqual(PINS["common_pins"](), (pins["common_commit"], pins["aosp_commit"]))
        text = (PROFILE / "full.lock").read_text()
        lock = self.root / "full.lock"
        for bad in (text.replace(pins["commit"], "main"), text + "commit=" + "a" * 40 + "\n",
                    text.replace("vendor_tree=", "tree_vendor="),
                    text.replace(pins["aosp_commit"], pins["common_commit"])):
            lock.write_text(bad)
            with self.assertRaises(ValueError):
                PINS["read_lock"](lock)

    def test_downloads_are_locked(self):
        names = []
        for line in (PROFILE / "toolchain.lock").read_text().splitlines():
            if line.startswith("#"):
                continue
            name, digest, url = line.split()
            names.append(name)
            self.assertRegex(digest, r"^[0-9a-f]{64}$")
            self.assertRegex(url, r"^https://")
            if "googlesource" in url:
                self.assertRegex(url, r"/\+/[0-9a-f]{40}/")
        self.assertEqual(len(names), len(set(names)))
        llvm = [name for name in names if name.startswith("llvm-")]
        self.assertEqual(len(llvm), 1)
        self.assertTrue(re.fullmatch(r"llvm-[\d.]+-rust-[\d.]+-x86_64\.tar\.xz", llvm[0]))

    def test_installer_keeps_unrelated_and_current_directories(self):
        script = PROFILE / "tools/build/toolchain.sh"
        dest = self.root / "toolchain"
        dest.mkdir()
        (dest / "notes").touch()
        run = subprocess.run([script, dest], capture_output=True, text=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertTrue((dest / "notes").exists())
        (dest / "toolchain.lock").write_bytes((PROFILE / "toolchain.lock").read_bytes())
        run = subprocess.run([script, dest], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), ["toolchain"])

    def test_tool_path(self):
        tool = self.root / "toolchain/bin/llvm-nm"
        tool.parent.mkdir(parents=True)
        tool.touch()
        self.assertEqual(clang_tool(self.root, "llvm-nm"), tool)
        with self.assertRaisesRegex(ValueError, "tidak tersedia"):
            clang_tool(self.root, "clang")


if __name__ == "__main__":
    unittest.main()
