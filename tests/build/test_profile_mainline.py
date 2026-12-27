# SPDX-License-Identifier: GPL-2.0-only
"""The mainline profile reuses the 7.3 tools with its own pins and settings."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
TOOLS = ROOT / "profiles/7.3/tools"
MAINLINE = ROOT / "profiles/mainline"


def python(code, profile=None):
    env = {k: v for k, v in os.environ.items() if k != "X6871_PROFILE"}
    if profile:
        env["X6871_PROFILE"] = str(profile)
    return subprocess.run([sys.executable, "-B", "-c", code], cwd=TOOLS, env=env,
                          capture_output=True, text=True, check=True).stdout.strip()


def lock(profile):
    return dict(line.split("=", 1) for line in (profile / "full.lock").read_text().splitlines()
                if line and not line.startswith("#"))


class MainlineProfile(unittest.TestCase):
    def test_tools_follow_selected_profile(self):
        code = ("from build.pins import LOCK; from helpers import setting; "
                "print(LOCK, setting('LINUX_SERIES'))")
        self.assertEqual(python(code), f"{ROOT / 'profiles/7.3/full.lock'} 7.3")
        self.assertEqual(python(code, MAINLINE), f"{MAINLINE / 'full.lock'} 7.4")

    def test_missing_setting(self):
        with self.assertRaises(subprocess.CalledProcessError):
            python("from helpers import setting; setting('NONE')")

    def test_shared_files_are_links(self):
        for name in ("toolchain.lock", "firmware.env", "patches", "ramdisk"):
            with self.subTest(name=name):
                self.assertEqual((MAINLINE / name).readlink(), Path("../7.3") / name)

    def test_builtin_timer_replaces_module(self):
        code = ("import sys; sys.path.insert(0, '../../../tools'); "
                "from helpers import device_list; from module_list import read_module_list; "
                "print(*read_module_list(device_list('%s')))")
        for name in ("modules.load", "modules.load.recovery", "recovery-modules.txt",
                     "stage2-modules.txt", "ondemand-modules.txt"):
            with self.subTest(name=name):
                base, main = python(code % name).split(), python(code % name, MAINLINE).split()
                self.assertNotIn("timer-mediatek.ko", main)
                self.assertEqual([m for m in base if m != "timer-mediatek.ko"], main)

    def test_builtin_names(self):
        with tempfile.TemporaryDirectory() as directory:
            info = Path(directory) / "modinfo"
            info.write_bytes(b"timer-mediatek.description=a.b\0timer_mediatek.file=x\0zram.parm=n:c\0")
            self.assertEqual(python("from pathlib import Path; from helpers import builtin_modules; "
                                    f"print(*sorted(builtin_modules(Path({str(info)!r}))))"),
                             "timer_mediatek zram")

    def test_pins(self):
        python("from build import pins; pins.common_pins()", MAINLINE)
        main, base = lock(MAINLINE), lock(ROOT / "profiles/7.3")
        self.assertEqual(main.keys(), base.keys())
        self.assertNotEqual(main["common_commit"], base["common_commit"])


if __name__ == "__main__":
    unittest.main()
