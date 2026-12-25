# SPDX-License-Identifier: GPL-2.0-only
"""Shell and Python tools must follow the Clang release pinned by GKI."""
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest

PROFILE = Path(__file__).resolve().parents[2] / "experiment/7.3"
clang_tool = runpy.run_path(str(PROFILE / "tools/audit/toolchain.py"))["clang_tool"]


class Toolchain(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.ws = Path(temp.name)
        self.constants = self.ws / "common/bazel/constants.scl"
        self.constants.parent.mkdir(parents=True)
        self.constants.write_text('BRANCH="android18-7.3"\nCLANG_VERSION="r1"\n')
        self.tool = self.ws / "prebuilts/clang/host/linux-x86/clang-r1/bin/llvm-nm"
        self.tool.parent.mkdir(parents=True)
        self.tool.touch(mode=0o700)

    def shell(self, name):
        # Take only the helpers; sourcing the profile needs a full workspace.
        text = (PROFILE / "profile.env").read_text()
        helpers = ""
        for start, end in (("\ndie() ", "\n"), ("\nconstant() ", "\n"), ("\nclang_tool() {", "\n}")):
            begin = text.index(start) + 1
            helpers += "\n" + text[begin:text.index(end, begin) + len(end)]
        return subprocess.run(["bash", "-euc", helpers + '\nclang_tool "$1"', "test", name],
                              env={"WS": str(self.ws), "PATH": "/usr/bin:/bin"},
                              capture_output=True, text=True)

    def test_pinned_release(self):
        self.assertEqual(clang_tool(self.ws, "llvm-nm"), self.tool)
        self.assertEqual(self.shell("llvm-nm").stdout.strip(), str(self.tool))

    def test_missing_release_or_tool(self):
        self.assertNotEqual(self.shell("clang").returncode, 0)
        with self.assertRaisesRegex(ValueError, "tidak tersedia"):
            clang_tool(self.ws, "clang")
        self.constants.write_text("")
        self.assertNotEqual(self.shell("llvm-nm").returncode, 0)
        with self.assertRaisesRegex(ValueError, "CLANG_VERSION"):
            clang_tool(self.ws, "llvm-nm")

    def test_no_script_names_a_release(self):
        for path in PROFILE.rglob("*"):
            if path.suffix in (".sh", ".py", ".env"):
                with self.subTest(path=path.name):
                    self.assertNotRegex(path.read_text(), r"clang-r\d")


if __name__ == "__main__":
    unittest.main()
