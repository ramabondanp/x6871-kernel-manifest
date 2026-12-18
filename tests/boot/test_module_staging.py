#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Host checks for flat module staging and stable repack inputs."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOLS = Path(__file__).resolve().parents[2] / "tools"
REPACK = TOOLS / "repack"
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
            sys.executable, "-B", REPACK / "stage-recovery-modules.py",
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

    def test_repack_rejects_mixed_profile_before_setup(self):
        other = self.stage.with_name("7.3.5-test")
        other.mkdir()
        link = self.stage.with_name("6.18.67-link")
        link.symlink_to(other)
        for script in ("repack-vendor-boot-latest.sh", "repack-dlkm-latest.sh"):
            for version, staging in (("7.3", self.stage), ("6.12", self.stage),
                                     ("6.18", other), ("6.18", link)):
                with self.subTest(script=script, version=version, staging=staging):
                    result = subprocess.run(
                        ["bash", TOOLS / script, "--staging", staging],
                        env=dict(os.environ, KVER=version, KERNEL_ROOT=str(self.root)),
                        capture_output=True, text=True,
                    )
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("staging harus untuk 6.18" if version == "6.18" else f"KVER={version}",
                                  result.stderr)

    def test_vendor_repack_finds_recovery_script_from_outside_manifest(self):
        ws = self.root / "ws"
        unpack = ws / "tools/mkbootimg/unpack_bootimg.py"
        unpack.parent.mkdir(parents=True)
        unpack.touch()
        packer = self.root / "packer"
        ramdisk = packer / "build/unzip_boot/root.1"
        ramdisk.mkdir(parents=True)
        out = self.root / "vendor_boot.img"
        # Incomplete staging must be rejected by the recovery helper before packing.
        for directory in (REPACK, TOOLS):
            with self.subTest(directory=directory):
                result = subprocess.run([
                    "bash", directory / "repack-vendor-boot-latest.sh", "--skip-build",
                    "--staging", self.stage, "--out", out,
                ], cwd=self.root, capture_output=True, text=True,
                    env=dict(os.environ, KERNEL_ROOT=str(ws), PACKER=str(packer),
                             KVER="6.18", DEVICE="x6871", TMPDIR=str(self.root)))
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("modul tidak ada di staging", result.stderr)
                self.assertFalse((ramdisk / "lib").exists())
                self.assertFalse(out.exists())

    def test_dlkm_latest_staging_and_protected_only_load(self):
        ws = self.root / "ws"
        versions = (ws / "out_bazel/hash/execroot/_main/bazel-out/k8/bin/kernel_device_modules-6.18"
                    / "mgk_64_k618_customer_modules_install.user/staging/lib/modules")
        for stamp, name in enumerate(("6.18.67-old", "6.18.67-current", "7.3.5-other"), 1):
            (versions / name).mkdir(parents=True)
            os.utime(versions / name, (stamp, stamp))
        tools = ws / "prebuilts/kernel-build-tools/linux_musl-x86/bin"
        tools.mkdir(parents=True)
        for name in ("mkfs.erofs", "avbtool", "fec"):
            (tools / name).symlink_to("/bin/false")
        (ws / "common/bazel").mkdir(parents=True)
        (ws / "common/bazel/modules_private.bzl").write_text(
            '_COMMON_GKI_MODULES_LIST = ["kernel/protected.ko"]\n')
        template = self.root / "base/vendor_dlkm"
        template.mkdir(parents=True)
        for name in ("modules.txt", "modules.load"):
            (template / name).write_text("protected.ko\n")
        work = self.root / "out/dlkm-latest-work"
        work.mkdir(parents=True)
        (work / ".x6871-dlkm-work").touch()
        (work / "previous").touch()
        result = subprocess.run([
            "bash", REPACK / "repack-dlkm-latest.sh", "--base", template.parent,
            "--out-dir", self.root / "out",
        ], env=dict(os.environ, KERNEL_ROOT=str(ws), KVER="6.18", DEVICE="x6871", DLKM_CFG=""),
            capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(str(versions / "6.18.67-current"), result.stdout)
        self.assertIn("vendor_dlkm/modules.load: no modules to load", result.stderr)
        self.assertTrue((work / "previous").exists())
        self.assertFalse((self.root / "out/vendor_dlkm.img").exists())


if __name__ == "__main__":
    unittest.main()
