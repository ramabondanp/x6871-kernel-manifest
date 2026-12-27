#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Check the 7.3 build environment, GKI inventory and object checks."""

import os
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
PROFILE = ROOT / "profiles/7.3"
read_list = runpy.run_path(str(ROOT / "tools/module_list.py"))["read_module_list"]
GKI = runpy.run_path(str(PROFILE / "tools/build/verify-gki.py"))


OBJECTS = runpy.run_path(str(PROFILE / "tools/build/objects.py"))


class GkiProfileTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.ws = Path(temp.name) / "ws"
        for sub in ("common", "kernel_device_modules-7.3", "vendor/mediatek/kernel_modules",
                    "toolchain"):
            (self.ws / sub).mkdir(parents=True)
        shutil.copy(PROFILE / "toolchain.lock", self.ws / "toolchain")

    def command(self, *args, **env):
        return subprocess.run(args, cwd=self.ws, env={"PATH": os.environ["PATH"], **env},
                              text=True, capture_output=True)

    def profile(self, script, **env):
        return self.command("bash", "-euc", 'source "$1"; ' + script, "profile",
                            str(PROFILE / "profile.env"), **env)

    def test_build_environment(self):
        result = self.profile('echo "$OVERLAYS"; echo "${TOOL_ARGS[@]}"; echo "${PATH%%:*} $JOBS"',
                              JOBS="2", MAKEFLAGS="-j99", USE_CCACHE="1")
        self.assertEqual(result.returncode, 0, result.stderr)
        overlays, args, path = result.stdout.splitlines()
        self.assertIn("mtk_7.3_oot.config", overlays)
        self.assertNotIn("6.18", overlays)
        self.assertEqual(args, "LLVM=1 DEPMOD=depmod CC=ccache clang")
        self.assertEqual(path, f"{self.ws}/toolchain/bin 2")

    def test_reject_other_profiles_and_toolchains(self):
        for env in ({"KVER": "6.18"}, {"DEVICE": "unknown"}, {"TARGET_DEVICE": "other"}, {"JOBS": "0"}):
            with self.subTest(env=env):
                result = self.profile("true", **env)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("ERROR", result.stderr)
        with (self.ws / "toolchain/toolchain.lock").open("a") as stream:
            stream.write("\n")
        self.assertIn("sync.sh", self.profile("true").stderr)

    def test_changed_input_is_regenerated_and_failure_stops(self):
        result = self.profile("""
            kmake() { echo "$*"; }
            mkdir out
            echo A=y | configure out; echo done > out/.config
            echo A=y | configure out; cat out/.config
            echo B=y | configure out; cat out/.config
            echo same | update out/file; touch -d 2020-01-01 out/file
            echo same | update out/file; stat -c %Y out/file
            step() { false; echo unreachable; }
            timed_step demo step
        """)
        self.assertNotEqual(result.returncode, 0)
        make = "out -s olddefconfig"
        stamp = result.stdout.splitlines()[-1]
        self.assertEqual(result.stdout.splitlines()[:-1], [make, make, "done", make, "B=y"])
        self.assertLess(int(stamp), 1580000000)

    def test_inventory_uses_private_lists_and_excludes_tests(self):
        common = self.ws / "common/bazel"
        common.mkdir(parents=True)
        (common / "modules_private.bzl").write_text(
            '_COMMON_GKI_MODULES_LIST = ["a.ko"]\n_ARM64_GKI_MODULES_LIST = ["b.ko"]\n'
            '_RUST_GKI_MODULES_LIST = []\n_KUNIT_FRAMEWORK_MODULES = ["test.ko"]\n'
            '_KUNIT_COMMON_MODULES_LIST = []\n_KUNIT_CLK_MODULES_LIST = []\n'
            '_KUNIT_RUST_MODULES_LIST = []\n_X86_GKI_MODULES_LIST = ["x86.ko"]\n'
        )
        device = self.ws / "kernel_device_modules-7.3"
        mgk = device / "kernel/kleaf/gki_modules_7.3.bzl"
        mgk.parent.mkdir(parents=True)
        mgk.write_text('GKI_MODULES = ["a.ko", "b.ko"]\n')
        self.assertEqual(GKI["inventory"](common.parent, device), (["a.ko", "b.ko"], ["test.ko"]))
        with (common / "modules_private.bzl").open("a") as stream:
            stream.write('_KUNIT_OF_MODULES_LIST = ["of.ko"]\n')
        mgk.write_text('GKI_MODULES = ["b.ko", "a.ko"]\n')
        self.assertEqual(GKI["inventory"](common.parent, device),
                         (["a.ko", "b.ko"], ["test.ko", "of.ko"]))
        mgk.write_text('GKI_MODULES = ["a.ko", "test.ko"]\n')
        with self.assertRaisesRegex(ValueError, "MGK"):
            GKI["inventory"](common.parent, device)

    def test_stage2_includes_gki_wifi(self):
        # cfg80211 is supplied by GKI but must still seed the post-vendor phase.
        self.assertIn("cfg80211.ko", read_list(ROOT / "devices/x6871/stage2-modules.txt"))

    def test_full_preserves_device_order_and_skips_gki(self):
        for part, gki in (("vendor_dlkm", {"cfg80211.ko", "mac80211.ko"}),
                          ("odm_dlkm", {"zram.ko", "zsmalloc.ko"})):
            sub = Path("devices/x6871/dlkm") / part
            for filename in ("modules.txt", "modules.load"):
                stable = read_list(ROOT / sub / filename)
                full = read_list(PROFILE / sub / "full" / filename)
                excluded = gki | {"gt9886.ko"}
                expected = [m for m in stable if m not in excluded]
                if part == "odm_dlkm":
                    expected += ["trans_sched.ko", "tran_audio_typec.ko"]
                self.assertEqual(full, expected)

    def test_objects_reject_wrong_architecture_and_duplicates(self):
        names = sorted(OBJECTS["CORE"])
        order = self.ws / "modules.order"
        entries = "".join(f"{name}.o\n" for name in names)
        order.write_text(entries)
        for name in names:
            (self.ws / f"{name}.o").write_bytes(
                b"\x7fELF\x02\x01" + bytes(10) + b"\x01\x00\xb7\x00")
        self.assertEqual(OBJECTS["inventory"](self.ws), {n + ".ko" for n in names})
        order.write_text(entries + entries)
        with self.assertRaisesRegex(ValueError, "ganda"):
            OBJECTS["inventory"](self.ws)
        order.write_text(entries)
        (self.ws / f"{names[0]}.o").write_bytes(b"wrong arch")
        with self.assertRaisesRegex(ValueError, "AArch64"):
            OBJECTS["inventory"](self.ws)

    def test_dlkm_order_release_and_signature(self):
        for name in ("a", "b", "kunit"):
            (self.ws / f"{name}.ko").write_bytes(b"vermagic=7.3 SMP\0~Module signature appended~\n")

        def check(order, release="7.3"):
            return GKI["check_modules"](self.ws, order, release, ["a.ko", "b.ko"], ["kunit.ko"])
        order = ["b.o", "kunit.o", "a.o"]
        with self.assertRaisesRegex(ValueError, "daftar produksi"):
            check(order[:2])
        self.assertEqual(check(order), ["b.ko", "a.ko"])
        with self.assertRaisesRegex(ValueError, "vermagic"):
            check(order, "6.18")
        (self.ws / "a.ko").write_bytes(b"vermagic=7.3 SMP\0")
        with self.assertRaisesRegex(ValueError, "tanda tangan"):
            check(order)


if __name__ == "__main__":
    unittest.main()
