#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Host regressions for the isolated X6871 GKI profile."""

import os
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
PROFILE = ROOT / "experiment/7.3"
GKI = runpy.run_path(str(PROFILE / "verify-gki.py"))


class GkiProfileTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.ws = Path(temp.name) / "ws"
        for sub in (".repo/manifests", "kernel_device_modules-7.3",
                    "vendor/mediatek/kernel_modules", "tools"):
            (self.ws / sub).mkdir(parents=True)
        bazel = self.ws / "tools/bazel"
        bazel.write_text('#!/bin/sh\nprintf "%s\\n" "$@"\n')
        bazel.chmod(0o755)

    def command(self, *args, **env):
        return subprocess.run(args, cwd=self.ws, env={"PATH": os.environ["PATH"], **env},
                              text=True, capture_output=True)

    def test_registry_target_and_cache(self):
        result = self.command("bash", "-ec", 'source "$1"; echo "$DEVICE_TARGET $OUT $OVERLAYS"',
                              "profile", str(PROFILE / "profile.env"))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("//kernel_device_modules-7.3:mgk_64_k73_customer_modules_install.user",
                      result.stdout)
        self.assertIn(str(self.ws / "out_bazel_7.3"), result.stdout)
        self.assertIn("mtk_7.3_oot.config", result.stdout)
        self.assertNotIn("6.18", result.stdout)
        stable = self.command("bash", str(ROOT / "build.sh"), "user")
        self.assertEqual(stable.returncode, 0, stable.stderr)
        self.assertIn("//kernel_device_modules-6.18:mgk_64_k618_customer_modules_install.user",
                      stable.stdout)
        self.assertIn(f"--output_user_root={self.ws}/out_bazel\n", stable.stdout)

    def test_reject_mixed_profiles_before_setup(self):
        for env in ({"KVER": "6.18"}, {"DEVICE": "unknown"}, {"TARGET_DEVICE": "other"},
                    {"OUT_DIR": str(self.ws / "out_bazel_6.18_lts")}, {"JOBS": "0"}):
            with self.subTest(env=env):
                result = self.command("bash", str(PROFILE / "build.sh"), "gki", **env)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("ERROR", result.stderr)
                self.assertFalse((self.ws / "out_bazel_7.3").exists())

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
        mgk.write_text('GKI_MODULES = ["a.ko", "test.ko"]\n')
        with self.assertRaisesRegex(ValueError, "MGK"):
            GKI["inventory"](common.parent, device)

    def test_dlkm_order_release_and_signature(self):
        load = self.ws / "modules.load"
        for name in ("a", "b", "kunit"):
            (self.ws / f"{name}.ko").write_bytes(b"vermagic=7.3 SMP\0~Module signature appended~\n")
        def check(release="7.3"):
            return GKI["check_modules"](self.ws, load, release, ["a.ko", "b.ko"], ["kunit.ko"])
        load.write_text("kernel/b.ko\nkernel/kunit.ko\n")
        with self.assertRaisesRegex(ValueError, "system_dlkm"):
            check()
        load.write_text("kernel/b.ko\nkernel/a.ko\n")
        self.assertEqual(check(), ["b.ko", "a.ko"])
        with self.assertRaisesRegex(ValueError, "vermagic"):
            check("6.18")
        (self.ws / "a.ko").write_bytes(b"vermagic=7.3 SMP\0")
        with self.assertRaisesRegex(ValueError, "tanda tangan"):
            check()


if __name__ == "__main__":
    unittest.main()
