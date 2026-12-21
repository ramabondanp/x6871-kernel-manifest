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

        fake("prepare-full.sh", 'mkdir "$1"; cp "$(dirname "$0")/full.lock" "$1/"')
        fake("build-full.sh", 'if [[ $2 == "$FAIL" ]]; then exit 9; fi')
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
        fake("tools/abi/audit-m5.sh", """
            [[ $1 == --local ]]
            mkdir "$4"
            if [[ $# == 5 ]]; then cat "$5" > "$4/compared"; fi
            cat m4 > "$4/candidate.stg"
            if [[ $FAIL == audit ]]; then exit 17; fi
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

    def test_real_source_preparation_and_module_refresh(self):
        for script in ("prepare-full.sh", "tools/build/refresh-full-modules.sh"):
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

        commit = pin("common", "fork").splitlines()[0].split("=")[1]
        manifest = self.profile / "local_manifest-7.3.xml"
        xml = ET.parse(manifest)
        xml.find("project[@path='common']").set("revision", commit)
        xml.write(manifest)
        (self.profile / "tools/build/verify-manifest.py").write_text(
            f'import sys\nif "--common-pin" in sys.argv: print("{commit}")\n')
        vendor_pin = pin(vendor, "vendor", "vendor_")
        lab = self.out / "lab"
        for value in ("initial", "updated"):
            (self.profile / "full.lock").write_text(pin(device, value) + vendor_pin)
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

    def test_relink_switch_and_series_force_fresh_lab(self):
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
        self.assertEqual((audit / "compared").read_text(), "one")
        (self.ws / "m4").write_text("two")
        self.build()
        self.assertFalse((work / "old").exists())
        self.assertTrue((lab / "old").exists())
        with (self.profile / "patches/common-7.3/series").open("a") as stream:
            stream.write("\n# changed\n")
        self.assertNotIn("M3.gki", self.build())
        with (self.profile / "local_manifest-7.3.xml").open("a") as stream:
            stream.write("\n")
        self.assertIn("M3.gki", self.build())
        self.assertFalse((lab / "old").exists())
        self.assertEqual((audit / "compared").read_text(), "two")
        self.assertIn("M3.source", self.build("--clean"))

    def test_pin_change_refreshes_lab_without_full_reset(self):
        # Pin common berubah (mis. modul baru): lab dipertahankan dan
        # diselaraskan via M3.refresh, bukan M3.source penuh. Simulasi
        # pin baru = commit dummy baru di ws/common + revision di XML
        # diganti; kunci konfigurasi tidak boleh berubah karenanya.
        import re
        self.build("--prepare-only")
        self.build()
        lab, work, audit = (self.out / name for name in ("lab", "work", "audit"))
        (lab / "keep").touch()
        (lab / "old").touch()
        new_pin = subprocess.run(["git", "rev-parse", "HEAD"], cwd=self.ws / "common",
                                 capture_output=True, text=True, check=True).stdout.strip()
        # Commit kedua agar HEAD benar-benar pin baru.
        subprocess.run(["git", "-c", "user.name=test", "-c", "user.email=test@example.org",
                        "commit", "--allow-empty", "-qm", "pin2"],
                       cwd=self.ws / "common", check=True)
        new_pin = subprocess.run(["git", "rev-parse", "HEAD"], cwd=self.ws / "common",
                                 capture_output=True, text=True, check=True).stdout.strip()
        xml = self.profile / "local_manifest-7.3.xml"
        text = xml.read_text()
        text, n = re.subn(r'(name="android_kernel_common-7\.3\.git"[^>]*?revision=")[0-9a-f]{40}(")',
                          r"\g<1>" + new_pin + r"\g<2>", text, flags=re.S)
        self.assertEqual(n, 1, "revision common di XML uji tidak ditemukan tunggal")
        xml.write_text(text)
        (lab / "common").mkdir(exist_ok=True)
        log = self.build()
        self.assertIn("M3.refresh", log)
        self.assertNotIn("M3.source", log)
        self.assertTrue((lab / "keep").exists())
        # Perubahan config nyata (baris baru di XML) tetap reset lab penuh.
        with xml.open("a") as stream:
            stream.write("\n<!-- config berubah -->\n")
        log = self.build()
        self.assertIn("M3.source", log)
        self.assertFalse((lab / "keep").exists())

    def test_interruption_and_failed_audit(self):
        self.build(fail="gki", success=False)
        self.assertIn("M3.source", self.build())
        (self.ws / "m4").write_text("failed")
        for fail in ("audit", "hash", "modules"):
            self.build(fail=fail, success=False)
            self.assertFalse((self.out / "audit/.verified").exists())
            self.assertEqual((self.out / "previous.stg").read_text(), "one")
        (self.out / "work/.m4-cache.json").unlink(missing_ok=True)
        self.build()
        self.assertEqual((self.out / "audit/compared").read_text(), "one")

    def test_custom_output_and_stg_integrity(self):
        out = self.base / "custom"
        self.build(out)
        self.build("--prepare-only", out)
        self.assertFalse(self.out.exists())
        # Build kedua mempromosikan candidate.stg sukses ke previous.stg.
        # Mengubah previous.stg harus ditolak build berikutnya.
        prev = out / "previous.stg"
        self.assertTrue(prev.is_file())
        prev.write_text("changed")
        self.build(out, success=False)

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
        self.assertTrue((self.base / "original/.verified").exists())
