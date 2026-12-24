#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Host regressions for the isolated X6871 GKI profile."""

import os
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
PROFILE = ROOT / "experiment/7.3"
read_list = runpy.run_path(str(ROOT / "tools/module_list.py"))["read_module_list"]
GKI = runpy.run_path(str(PROFILE / "tools/build/verify-gki.py"))


OBJECTS = runpy.run_path(str(PROFILE / "tools/build/objects.py"))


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

    def test_low_resource_kleaf_flags(self):
        result = self.command(
            "bash", "-ec",
            'source "$1"; printf "%s\\n" "${bazel_startup[@]}" "${bazel_flags[@]}" "${GKI_TARGETS[@]}"',
            "profile", str(PROFILE / "profile.env"), JOBS="2", BUILD_MODE="low-resource",
            BAZEL_HEAP_MIB="1536")
        self.assertEqual(result.returncode, 0, result.stderr)
        args = result.stdout.splitlines()
        self.assertIn("--host_jvm_args=-Xmx1536m", args)
        self.assertIn("--host_jvm_args=-XX:ActiveProcessorCount=2", args)
        self.assertIn("--jobs=1", args)
        self.assertIn("--make_jobs=2", args)
        self.assertEqual([arg for arg in args if arg.startswith("//")],
                         ["//common:kernel_aarch64", "//common:kernel_aarch64_system_dlkm_image"])

    def test_full_stamp_only_changes_clean_common(self):
        status = self.ws / "build/kernel/kleaf/workspace_status.sh"
        status.parent.mkdir(parents=True)
        dirty = 'STABLE_SCMVERSIONS {"common": "-g0123456789ab-dirty", "vendor": "-gabc-dirty"}'
        clean = dirty.replace("-dirty", "", 1)
        status.write_text(f"#!/bin/sh\ncat <<'EOF'\n{dirty}\n{clean}\nEOF\n")
        status.chmod(0o755)
        result = self.command(str(PROFILE / "tools/build/full-stamp.sh"))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(),
                         [dirty, dirty.replace("-dirty", "-x6871-rama982", 1)])

        (self.ws / "single_boot").mkdir()
        (self.ws / "single_boot/loader.config").write_text("CONFIG_SINGLE_BOOT_LOADER=y\n")
        result = self.command(str(PROFILE / "tools/build/full-stamp.sh"))
        self.assertEqual(result.stdout.splitlines(), [dirty.replace("-dirty", "-x6871-rama982", 1)] * 2)

    def test_registry_target_and_cache(self):
        result = self.command("bash", "-ec", 'source "$1"; echo "$DEVICE_TARGET $OUT $OVERLAYS"',
                              "profile", str(PROFILE / "profile.env"))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("//kernel_device_modules-7.3:mgk_64_k73_customer_modules_install.user",
                      result.stdout)
        self.assertIn(str(self.ws / "out_bazel_7.3"), result.stdout)
        self.assertIn("mtk_7.3_oot.config", result.stdout)
        self.assertNotIn("6.18", result.stdout)
        missing = self.command("bash", str(ROOT / "build.sh"), "user")
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn("kernel_device_modules-6.18", missing.stderr)
        (self.ws / "kernel_device_modules-6.18").mkdir()
        stable = self.command("bash", str(ROOT / "build.sh"), "user")
        self.assertEqual(stable.returncode, 0, stable.stderr)
        self.assertIn("//kernel_device_modules-6.18:mgk_64_k618_customer_modules_install.user",
                      stable.stdout)
        self.assertIn(f"--output_user_root={self.ws}/out_bazel\n", stable.stdout)

    def test_root_scripts_reject_other_versions_before_setup(self):
        rules = self.ws / "build/bazel_mgk_rules/bzlmod"
        rules.mkdir(parents=True)
        (rules / "mgk.MODULE.bazel").write_text("MGK\n")
        (self.ws / "common").mkdir()
        (self.ws / "common/MODULE.bazel").write_text("original\n")
        (self.ws / "MODULE.bazel").symlink_to("common/MODULE.bazel")
        for version in ("7.3", "6.12", "6.19"):
            (self.ws / f"kernel_device_modules-{version}").mkdir(exist_ok=True)
            for script in ("setup.sh", "build.sh"):
                with self.subTest(script=script, version=version):
                    result = self.command("bash", str(ROOT / script), KVER=version)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(version, result.stderr)
                    self.assertTrue((self.ws / "MODULE.bazel").is_symlink())
                    self.assertFalse((self.ws / f"common-{version}").exists())
                    self.assertFalse((self.ws.parent / "vendor").exists())
                    self.assertFalse((self.ws.parent / "tmp").exists())

    def test_reject_mixed_profiles_before_setup(self):
        for env in ({"KVER": "6.18"}, {"DEVICE": "unknown"}, {"TARGET_DEVICE": "other"},
                    {"OUT_DIR": str(self.ws / "out_bazel_6.18_lts")}, {"JOBS": "0"}):
            with self.subTest(env=env):
                result = self.command("bash", str(PROFILE / "tools/build/build-minimal.sh"), "gki", **env)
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
        with (common / "modules_private.bzl").open("a") as stream:
            stream.write('_KUNIT_OF_MODULES_LIST = ["of.ko"]\n')
        mgk.write_text('GKI_MODULES = ["b.ko", "a.ko"]\n')
        self.assertEqual(GKI["inventory"](common.parent, device),
                         (["a.ko", "b.ko"], ["test.ko", "of.ko"]))
        mgk.write_text('GKI_MODULES = ["a.ko", "test.ko"]\n')
        with self.assertRaisesRegex(ValueError, "MGK"):
            GKI["inventory"](common.parent, device)

    def test_minimum_oot_staging_and_load_order(self):
        device = Path("devices/x6871")
        removed = {
            "vendor_dlkm": {"task_turbo.ko", "vip_engine.ko", "mtk-vcodec-sys-api.ko",
                            "cfg80211.ko", "mac80211.ko"},
            "odm_dlkm": {"hiber.ko", "zram.ko", "zsmalloc.ko"},
        }
        for partition, names in removed.items():
            sub = device / "dlkm" / partition
            for filename in ("modules.txt", "modules.load"):
                with self.subTest(partition=partition, filename=filename):
                    stable = read_list(ROOT / sub / filename)
                    minimum = read_list(PROFILE / sub / "minimal" / filename)
                    self.assertTrue(names.issubset(stable))
                    self.assertEqual(minimum, [mod for mod in stable if mod not in names])
            self.assertTrue(set(read_list(PROFILE / sub / "minimal/modules.load")).issubset(
                read_list(PROFILE / sub / "minimal/modules.txt")))
        # cfg80211 is supplied by GKI but must still seed the post-vendor phase.
        self.assertIn("cfg80211.ko", read_list(ROOT / device / "stage2-modules.txt"))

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

    def test_user_graph_needs_core_and_ddk_configs(self):
        def label(name, output="makefiles"):
            return f"//kernel_device_modules-7.3/drivers/test:{name}.mgk_64_k73.7.3.user_{output}"

        configs = sorted(OBJECTS["CONFIGURED"])
        rules = [label(n) for n in sorted(OBJECTS["CORE"]) + configs]
        labels = rules + [label(n, "config") for n in configs]
        self.assertEqual(len(OBJECTS["targets"](labels)[0]), len(rules))
        full = labels + [label(n) for n in sorted(OBJECTS["RESTORED"])]
        self.assertEqual(len(OBJECTS["targets"](full, full=True)[0]), len(rules) + 5)
        for bad in (full[:-1], [n for n in full if n != label("trans_sched")],
                    full + [label("irq_monitor")]):
            with self.assertRaises(ValueError):
                OBJECTS["targets"](bad, full=True)
        for bad in (labels[:-1], labels[1:], labels + [label("irq_monitor")],
                    labels + [label("trans_sched")],
                    labels + [label("task_turbo")], labels + [label("stray", "config")],
                    labels + [label("wrong").replace("7.3", "6.18")],
                    labels + [label("wrong").replace("/drivers/", "/../")]):
            with self.assertRaises(ValueError):
                OBJECTS["targets"](bad)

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
