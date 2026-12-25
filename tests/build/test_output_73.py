# SPDX-License-Identifier: GPL-2.0-only
"""Exercise the real Single Boot driver with small stand-ins for compilers."""
import fcntl
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET

PROFILE = Path(__file__).resolve().parents[2] / "experiment/7.3"


class OutputTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.ws = self.base / "ws"
        self.out = self.base / "out-7.3"
        self.profile = self.base / "manifest/experiment/7.3"
        shutil.copytree(PROFILE, self.profile)
        device = self.base / "manifest/devices/x6871/device.env"
        device.parent.mkdir(parents=True)
        device.write_text("DEVICE=x6871\nOVERLAYS=x\n")
        for name in (".repo/manifests", "kernel_device_modules-7.3", "vendor/mediatek/kernel_modules",
                     "tools", "common"):
            (self.ws / name).mkdir(parents=True)
        (self.ws / "tools/bazel").touch(mode=0o700)
        subprocess.run(["git", "init", "-q"], cwd=self.ws / "common", check=True)
        subprocess.run(["git", "-c", "user.name=test", "-c", "user.email=test@example.org",
                        "commit", "--allow-empty", "-qm", "pin"], cwd=self.ws / "common", check=True)
        (self.profile / "tools/build/verify-manifest.py").write_text("")
        # XML fixture harus memuat proyek common agar kunci konfigurasi
        # ternormalisasi menemukan revision-nya (seperti XML asli).
        xml0 = self.profile / "local_manifest-7.3.xml"
        if "android_kernel_common-7.3.git" not in xml0.read_text():
            xml0.write_text('<?xml version="1.0" encoding="UTF-8"?>\n<manifest>\n'
                            '  <project path="common" name="android_kernel_common-7.3.git"\n'
                            '           remote="alps" revision="' + "0" * 40 + '"\n'
                            '           upstream="refs/heads/x6871-android18-7.3" />\n</manifest>\n')

        def fake(name, body):
            (self.profile / name).write_text("#!/bin/bash\nset -eu\n" + body)

        fake("tools/build/prepare-full.sh", 'mkdir -p "$1/common/.git"; cp "$(dirname "$0")/../../full.lock" "$1/"')
        fake("tools/build/build-full.sh", 'if [[ $2 == "$FAIL" ]]; then exit 9; fi')
        fake("tools/build/refresh-full-modules.sh",
             'cp "$(dirname "$0")/../../full.lock" "$1/"')
        with (self.profile / "tools/single-boot/m4cache.py").open("a") as stream:
            stream.write('\ndef inputs(ws, lab, work): return (ws / "m4").read_text()\n')
        fake("tools/single-boot/build-single-boot.sh", """
            [[ $1 == --experimental && $2 == --with-kernelsu && $3 == --incremental ]]
            echo "assert M4"
            mkdir -p "$5/M4-experimental"
            echo "{\\"inputs\\": \\"$(cat m4)\\"}" > "$5/.m4-cache.json"
            cd "$5/M4-experimental"
            echo "boot" > boot.img
            sha256sum boot.img > SHA256SUMS
            if [[ $FAIL == hash ]]; then echo broken > boot.img; fi
        """)
        fake("tools/audit/audit-m5.sh", """
            [[ $1 == --local && $# == 4 ]]
            mkdir "$4"
            if [[ $FAIL == audit ]]; then exit 17; fi
            cat m4 > "$4/report.json"
        """)
        (self.ws / "m4").write_text("one")

    def build(self, *args, fail="", success=True):
        result = subprocess.run([self.profile / "build-kernelsu.sh", *args], cwd=self.ws,
                                env=dict(PATH=os.environ["PATH"], FAIL=fail),
                                capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode == 0, success, result.stderr)
        if success and "--prepare-only" not in args:
            self.assertEqual(result.stdout.count("assert M4"), 1)
            self.assertEqual(result.stderr.count("[time] M5.local "), 1)
        return result.stderr

    def real_sources(self):
        for script in ("tools/build/prepare-full.sh", "tools/build/refresh-full-modules.sh"):
            shutil.copyfile(PROFILE / script, self.profile / script)
        device = "kernel_device_modules-7.3"
        vendor = "vendor/mediatek/kernel_modules"
        def pin(repo, value, prefix=""):
            def git(*args):
                return subprocess.check_output(
                    ["git", "-c", "user.name=test", "-c", "user.email=test@example.org", *args],
                    cwd=self.ws / repo, text=True).strip()
            git("init", "-q")
            (self.ws / repo / "source").write_text(value)
            git("add", "source")
            git("commit", "-qm", value)
            return (prefix + "commit=" + git("rev-parse", "HEAD") + "\n" +
                    prefix + "tree=" + git("rev-parse", "HEAD^{tree}") + "\n")

        def update_common(value):
            commit = pin("common", value).splitlines()[0].split("=")[1]
            manifest = self.profile / "local_manifest-7.3.xml"
            xml = ET.parse(manifest)
            xml.find("project[@path='common']").set("revision", commit)
            xml.write(manifest)
            (self.profile / "tools/build/verify-manifest.py").write_text(
                f'import sys\nif "--common-pin" in sys.argv: print("{commit}")\n')

        update_common("fork")
        vendor_pin = pin(vendor, "vendor", "vendor_")

        def update_device(value):
            (self.profile / "full.lock").write_text(pin(device, value) + vendor_pin)

        return update_common, update_device

    def test_real_source_preparation_and_module_refresh(self):
        _, update_device = self.real_sources()
        device = "kernel_device_modules-7.3"
        lab = self.out / "lab"
        for value in ("initial", "updated"):
            update_device(value)
            log = self.build("--prepare-only", "--no-reuse-gki")
            self.assertNotIn("M3.gki", log)
            self.assertEqual((lab / device / "source").read_text(), value)
            self.assertEqual((lab / "common/source").read_text(), "fork")
            self.assertEqual(subprocess.check_output(
                ["git", "status", "--porcelain"], cwd=lab / "common"), b"")
            if value == "initial":
                (lab / "kept").touch()
        self.assertTrue((lab / "kept").exists())
        self.assertIn("M3.gki", self.build("--no-reuse-gki"))

    def test_relink_switch_and_series_invalidate_gki(self):
        self.assertIn("REUSE_GKI=1", self.build("--prepare-only"))
        self.assertNotIn("M3.source", self.build("--low-resource"))
        self.assertNotIn("M3.gki", self.build("--reuse-gki"))
        (self.profile / "full.lock").write_text("new OOT")
        self.assertNotIn("M3.gki", self.build("--reuse-gki"))
        with (self.profile / "patches/single-boot/loader.patch").open("a") as f:
            f.write("\n")
        self.assertIn("M3.gki", self.build())
        self.assertIn("M3.gki", self.build("--no-reuse-gki"))
        self.assertNotIn("M3.gki", self.build("--no-reuse-gki"))
        self.assertIn("M3.gki", self.build("--auto"))
        self.build("--reuse-gki", "--no-reuse-gki", success=False)
        paths = [self.base / name for name in ("lab", "work", "audit")]
        self.assertIn("REUSE_GKI=0", self.build("--incremental", *paths))
        self.build("--reuse-gki", *paths, success=False)
        from unittest.mock import patch
        binary = self.base / "ccache"
        binary.write_text("#!/bin/sh\necho 'ccache version 4.11'\n")
        binary.chmod(0o700)
        (self.profile / "tools/build/compiler-cache.sh").write_text("#!/bin/bash\nexit 0\n")
        with patch.dict(os.environ, PATH=f"{self.base}:{os.environ['PATH']}"):
            self.assertIn("REUSE_GKI=0", self.build("--ccache"))
        self.build("--ccache", "--reuse-gki", success=False)

    def test_reuse_and_invalidation(self):
        self.build("--prepare-only")
        self.assertNotIn("M3.source", self.build())
        lab, work, audit = (self.out / name for name in ("lab", "work", "audit"))
        for path in (lab, work, audit):
            (path / "old").touch()
        (self.profile / "full.lock").write_text("module pin")
        self.assertIn("M3.refresh", self.build("--development"))
        self.assertTrue((lab / "old").exists() and (work / "old").exists())
        self.assertFalse((audit / "old").exists())
        self.assertEqual((audit / "report.json").read_text(), "one")
        (self.ws / "m4").write_text("two")
        self.build()
        self.assertFalse((work / "old").exists())
        self.assertTrue((lab / "old").exists())
        with (self.profile / "patches/nomount/nomount.patch").open("a") as stream:
            stream.write("\n# changed\n")
        self.assertNotIn("M3.gki", self.build())
        with (self.profile / "local_manifest-7.3.xml").open("a") as stream:
            stream.write("\n")
        self.assertIn("M3.gki", self.build())
        self.assertFalse((lab / "old").exists())
        self.assertEqual((audit / "report.json").read_text(), "two")
        self.assertIn("M3.source", self.build("--clean"))

    def test_pin_change_refreshes_lab_without_full_reset(self):
        update_common, update_device = self.real_sources()
        update_device("initial")
        folder = self.profile / "patches/single-boot"
        (folder / "series").write_text("loader.patch\n")
        patch = folder / "loader.patch"
        patch.write_text("diff --git a/loader.c b/loader.c\nnew file mode 100644\n"
                         "--- /dev/null\n+++ b/loader.c\n@@ -0,0 +1 @@\n+int pilot;\n")
        # Simulate Bazel outputs and enforce the real snapshot guard.
        (self.profile / "tools/build/build-full.sh").write_text("""#!/bin/bash
set -euo pipefail
source "$(dirname "$0")/../../profile.env"
LAB=$1
echo "$2" >> "$LAB/calls"
[[ $2 != "$FAIL" ]] || exit 9
M2=$LAB/out_bazel_7.3/m2
if [[ $2 == gki ]]; then
 if [[ -d $LAB/single_boot ]]; then
  [[ ! -e $LAB/gki/m1/baseline ]] || die "Bukti M3 sudah ada, gunakan --clean"
  mkdir -p "$LAB/gki/m1/baseline"
  touch "$LAB/gki/m1/relink.json"
 fi
 mkdir -p "$LAB/bazel-bin/common/kernel_aarch64"
 touch "$LAB/bazel-bin/common/kernel_aarch64/Module.symvers"
 cp "$PROFILE/local_manifest-7.3.xml" "$LAB/manifest.xml"
elif [[ $2 == prepare ]]; then
 mkdir -p "$M2"
 mgk_inputs "$LAB" | sha256sum > "$M2/mgk-inputs.sha256"
 mgk_base_inputs "$LAB" | sha256sum > "$M2/mgk-base.sha256"
fi
""")
        lab = self.out / "lab"
        calls = lab / "calls"

        def check_steps(*flags, expected="gki prepare modules", fail=""):
            self.build(*flags, fail=fail, success=not fail)
            self.assertEqual(calls.read_text().split(), expected.split())
            calls.write_text("")

        check_steps()
        (lab / "gki/cache-kept").touch()
        update_common("new")
        check_steps("--prepare-only", expected="")
        self.assertEqual((lab / "common/source").read_text(), "new")
        for fail, expected in (("gki", "gki"), ("prepare", "gki prepare")):
            check_steps(fail=fail, expected=expected)
            self.assertTrue((lab / ".gki-stale").is_file())
            self.assertFalse((lab / ".m3-ready").exists())
        check_steps()
        self.assertFalse((lab / ".gki-stale").exists())
        check_steps(expected="modules")
        patch.write_text(patch.read_text().replace("pilot", "updated"))
        check_steps()
        self.assertIn("updated", (lab / "common/loader.c").read_text())
        check_steps("--no-reuse-gki")
        self.assertFalse((lab / "common/loader.c").exists())
        check_steps()
        self.assertTrue((lab / "gki/cache-kept").exists())
        (lab / "common/source").write_text("local")
        update_common("next")
        self.build(success=False)
        self.assertEqual((lab / "common/source").read_text(), "local")

    def test_trial_pins_keep_manifest_and_workspace(self):
        _, update_device = self.real_sources()
        device = self.ws / "kernel_device_modules-7.3"

        def git(*args, cwd=device):
            return subprocess.check_output(
                ["git", "-c", "user.name=test", "-c", "user.email=test@example.org", *args],
                cwd=cwd, text=True).strip()

        (self.profile / "tools/build/refresh-full-modules.sh").write_text(
            '#!/bin/bash\nset -eu\ncp "$(dirname "$0")/../../full.lock" "$1/"\n')
        update_device("trial")
        trial = git("rev-parse", "HEAD")
        update_device("active")
        active = git("rev-parse", "HEAD")
        branch = git("symbolic-ref", "--short", "HEAD")
        overlay = self.ws / ".repo/local_manifests/x6871-7.3.xml"
        overlay.parent.mkdir()
        shutil.copyfile(self.profile / "local_manifest-7.3.xml", overlay)
        manifest = self.base / "manifest"
        git("init", "-q", cwd=manifest)
        git("add", "-A", cwd=manifest)
        git("commit", "-qm", "manifest", cwd=manifest)
        common = git("rev-parse", "HEAD", cwd=self.ws / "common")
        before = overlay.read_bytes()

        def untouched():
            self.assertEqual(git("status", "--porcelain", cwd=manifest), "")
            self.assertEqual(git("rev-parse", "HEAD"), active)
            self.assertEqual(git("symbolic-ref", "--short", "HEAD"), branch)
            self.assertEqual(git("rev-parse", "HEAD", cwd=self.ws / "common"), common)
            self.assertEqual(overlay.read_bytes(), before)
            self.assertFalse((self.base / "manifest-uji/.restore").exists())

        self.build("--no-reuse-gki")
        lab = self.out / "lab"
        pins = ("--no-reuse-gki", "--pin", f"device={trial}")
        # Output bersama tetap diterima dan GKI tidak dibangun ulang.
        self.assertNotIn("M3.gki", self.build(*pins, "--pin", f"common={common}"))
        self.assertIn(f"commit={trial}", (lab / "full.lock").read_text())
        untouched()
        self.build(*pins, fail="modules", success=False)
        untouched()
        # Sisa build yang terputus dipulihkan sebelum pin baru dipasang.
        git("checkout", "-q", "--detach", trial)
        (self.base / "manifest-uji/.restore").write_text(f"kernel_device_modules-7.3 {branch}\n")
        self.build(*pins)
        untouched()
        self.build("--no-reuse-gki")
        self.assertIn(f"commit={active}", (lab / "full.lock").read_text())
        for bad in (("--pin", "device=abc"), ("--pin", f"device={'0' * 40}"),
                    ("--pin", f"device={trial}", "--pin", f"device={active}")):
            self.build(*bad, success=False)
            untouched()
        (device / "source").write_text("local")
        self.build(*pins, success=False)
        self.assertEqual((device / "source").read_text(), "local")

    def test_interruption_and_failed_audit(self):
        self.build(fail="gki", success=False)
        self.assertIn("M3.gki", self.build())
        (self.ws / "m4").write_text("failed")
        for fail in ("audit", "hash", "modules"):
            self.build(fail=fail, success=False)
            self.assertFalse((self.out / "previous.stg").exists())
            if fail == "audit":
                self.assertFalse((self.out / "audit/report.json").exists())
        (self.out / "work/.m4-cache.json").unlink(missing_ok=True)
        self.build()
        self.assertEqual((self.out / "audit/report.json").read_text(), "failed")

    def test_custom_output_ignores_legacy_stg(self):
        out = self.base / "custom"
        self.build(out)
        self.build("--prepare-only", out)
        self.assertFalse(self.out.exists())
        self.assertTrue((out / "audit/report.json").exists())
        previous = out / "previous.stg"
        previous.write_text("legacy")
        (out / "previous.verified").write_text("obsolete")
        self.build(out)
        self.assertEqual(previous.read_text(), "legacy")
        self.assertFalse((out / "audit/candidate.stg").exists())

    def test_protect_unowned_and_busy_paths(self):
        self.out.mkdir(mode=0o700)
        sentinel = self.out / "file"
        sentinel.touch()
        self.build("--clean", success=False)
        self.assertTrue(sentinel.exists())
        self.build(self.ws / "out", success=False)
        self.build(self.profile / "out", success=False)
        alias = self.base / "alias"
        alias.symlink_to(self.out)
        self.build(alias, success=False)
        sentinel.unlink()
        self.build()
        for name in (".", "work"):
            fd = os.open(self.out / name, os.O_RDONLY)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX)
                self.build("--clean", success=False)
            finally:
                os.close(fd)
        (self.out / "audit").rename(self.base / "original")
        (self.out / "audit").symlink_to(self.base / "original")
        self.build("--clean", success=False)
        self.assertTrue((self.base / "original/report.json").exists())
