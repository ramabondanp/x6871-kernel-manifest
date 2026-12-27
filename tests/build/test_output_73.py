# SPDX-License-Identifier: GPL-2.0-only
"""Exercise the build driver with real sources and small stand-ins for the compilers."""
import fcntl
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

PROFILE = Path(__file__).resolve().parents[2] / "profiles/7.3"
DEVICE = "kernel_device_modules-7.3"
VENDOR = "vendor/mediatek/kernel_modules"
PREFIX = {"common": "common_", DEVICE: "", VENDOR: "vendor_"}


class OutputTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.ws = self.base / "ws"
        self.out = self.base / "out-7.3"
        self.lab = self.out / "lab"
        self.profile = self.base / "manifest/profiles/7.3"
        shutil.copytree(PROFILE, self.profile)
        device = self.base / "manifest/devices/x6871/device.env"
        device.parent.mkdir(parents=True)
        device.write_text("DEVICE=x6871\nPLATFORM=mt6895\nOVERLAYS=x\nLOCALVERSION_SUFFIX=-test\n")
        self.device = device
        (self.ws / "toolchain").mkdir(parents=True)
        shutil.copy(PROFILE / "toolchain.lock", self.ws / "toolchain")
        folder = self.profile / "patches/single-boot"
        (folder / "series").write_text("# order\nloader.patch\n")
        self.patch = folder / "loader.patch"
        self.patch.write_text("diff --git a/loader.c b/loader.c\nnew file mode 100644\n"
                              "--- /dev/null\n+++ b/loader.c\n@@ -0,0 +1 @@\n+int pilot;\n")
        for repo in PREFIX:
            (self.ws / repo).mkdir(parents=True)
            self.git("init", "-q", cwd=repo)
            self.git("remote", "add", "alps", self.base / "remote", cwd=repo)
            self.update(repo, "first")

        def fake(name, body):
            (self.profile / name).write_text(
                '#!/bin/bash\nset -euo pipefail\n'
                'source "$(dirname "$0")/../../profile.env"\nstep() { echo "$1" >> "$WS/calls"\n'
                '    [[ ${FAIL:-} != "$1" ]] || exit 9; }\n' + body)

        fake("tools/build/kernel.sh", """
            verify_lab "$1"
            [[ $(cat "$1/.kernel-key" 2>/dev/null) != "$(kernel_key)" ]] || exit 0
            rm -f "$1/.kernel-key"
            step kernel
            kernel_key > "$1/.kernel-key"
        """)
        fake("tools/build/modules.sh", 'verify_lab "$1"\nstep modules')
        fake("tools/single-boot/build-single-boot.sh", """
            [[ $1 == --experimental && $2 == --with-kernelsu && $3 == --incremental ]]
            step pack
            mkdir -p "$5/M4-experimental"
            echo "{\\"inputs\\": \\"$(cat m4)\\"}" > "$5/.m4-cache.json"
            cd "$5/M4-experimental"
            echo "boot" > boot.img
            sha256sum boot.img > SHA256SUMS
            if [[ ${FAIL:-} == hash ]]; then echo broken > boot.img; fi
        """)
        fake("tools/audit/audit-m5.sh", """
            [[ $1 == --local && $# == 4 ]]
            mkdir "$4"
            step audit
            cat m4 > "$4/report.json"
        """)
        with (self.profile / "tools/single-boot/m4cache.py").open("a") as stream:
            stream.write('\ndef inputs(lab, work): return Path("m4").read_text()\n')
        (self.ws / "m4").write_text("one")

    def git(self, *args, cwd):
        return subprocess.check_output(
            ["git", "-c", "user.name=test", "-c", "user.email=test@example.org",
             "-c", "commit.gpgsign=false", *args], cwd=self.ws / cwd, text=True).strip()

    def update(self, repo, value, lock=True):
        (self.ws / repo / "source").write_text(value)
        self.git("add", "source", cwd=repo)
        self.git("commit", "-qm", value, cwd=repo)
        commit = self.git("rev-parse", "HEAD", cwd=repo)
        if lock:
            path, prefix = self.profile / "full.lock", PREFIX[repo]
            tree = self.git("rev-parse", "HEAD^{tree}", cwd=repo)
            path.write_text("".join(
                f"{prefix}commit={commit}\n" if row.startswith(prefix + "commit=") else
                f"{prefix}tree={tree}\n" if row.startswith(prefix + "tree=") else row
                for row in path.read_text().splitlines(True)))
        return commit

    def build(self, *args, steps="modules pack audit", fail="", success=True):
        calls = self.ws / "calls"
        calls.write_text("")
        result = subprocess.run([self.profile / "build-kernelsu.sh", *args], cwd=self.ws,
                                env=dict(PATH=os.environ["PATH"], FAIL=fail),
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode == 0, success, result.stderr)
        self.assertEqual(calls.read_text().split(), steps.split(), result.stderr)
        return result.stderr

    def test_sources_follow_pins_without_touching_the_workspace(self):
        self.update(DEVICE, "local work", lock=False)
        (self.ws / DEVICE / "source").write_text("uncommitted")
        self.build("--prepare-only", steps="")
        self.assertEqual((self.lab / DEVICE / "source").read_text(), "first")
        self.assertEqual((self.lab / "common/loader.c").read_text(), "int pilot;\n")
        self.assertEqual((self.ws / DEVICE / "source").read_text(), "uncommitted")
        self.assertFalse((self.ws / "common/loader.c").exists())
        source = self.lab / "common/source"
        before = source.stat().st_mtime_ns
        self.build(steps="kernel modules pack audit")
        self.assertEqual(source.stat().st_mtime_ns, before)

    def test_only_changed_parts_are_rebuilt(self):
        full = "kernel modules pack audit"
        self.build(steps=full)
        for path in (self.lab / "kept", self.out / "work/kept", self.out / "audit/old"):
            path.touch()
        self.update(VENDOR, "second")
        self.build("--development")
        self.assertEqual((self.lab / VENDOR / "source").read_text(), "second")
        self.assertTrue((self.out / "work/kept").exists())
        self.assertFalse((self.out / "audit/old").exists())
        (self.ws / "m4").write_text("two")
        self.build()
        self.assertFalse((self.out / "work/kept").exists())
        self.update("common", "second")
        self.build(steps=full)
        self.assertEqual((self.lab / "common/source").read_text(), "second")
        self.patch.write_text(self.patch.read_text().replace("pilot", "updated"))
        self.build(steps=full)
        self.assertIn("updated", (self.lab / "common/loader.c").read_text())
        self.assertTrue((self.lab / "kept").exists())
        self.device.write_text(self.device.read_text().replace("-test", "-renamed"))
        self.build(steps=full)
        self.assertTrue((self.lab / "kept").exists())
        # Kbuild tracks flags, the release name and the timestamp.
        for name in ("kbuild.sh", "kernel.sh"):
            with (self.profile / "tools/build" / name).open("a") as stream:
                stream.write("# changed\n")
            self.build(steps=full)
            self.assertTrue((self.lab / "kept").exists())
        # Other environment variables are not tracked, so they need a new lab.
        with (self.profile / "tools/build/env.sh").open("a") as stream:
            stream.write("# changed\n")
        self.build(steps=full)
        self.assertFalse((self.lab / "kept").exists())
        (self.lab / "kept").touch()
        self.build("--clean", steps=full)
        self.assertFalse((self.lab / "kept").exists())

    def test_interrupted_and_failed_steps(self):
        self.build(fail="kernel", success=False, steps="kernel")
        self.build(fail="modules", success=False, steps="kernel modules")
        self.build(fail="pack", success=False, steps="modules pack")
        self.build(fail="audit", success=False)
        self.assertFalse((self.out / "audit/report.json").exists())
        self.build(fail="hash", success=False)
        self.build()
        self.assertEqual((self.out / "audit/report.json").read_text(), "one")

    def test_changed_lab_source_is_kept_and_rejected(self):
        self.build(steps="kernel modules pack audit")
        for repo in ("common", DEVICE):
            path = self.lab / repo / "source"
            path.write_text("local")
            self.update(repo, "next")
            with self.subTest(repo=repo):
                self.build(success=False, steps="")
                self.assertEqual(path.read_text(), "local")
            path.write_text("first")
            self.build(steps="kernel modules pack audit" if repo == "common" else "modules pack audit")

    def test_trial_pins_keep_manifest_and_workspace(self):
        trial = self.update(DEVICE, "trial")
        active = self.update(DEVICE, "active")
        manifest = self.base / "manifest"
        self.git("init", "-q", cwd=manifest)
        self.git("add", "-A", cwd=manifest)
        self.git("commit", "-qm", "manifest", cwd=manifest)
        self.build(steps="kernel modules pack audit")

        def untouched():
            self.assertEqual(self.git("status", "--porcelain", cwd=manifest), "")
            self.assertEqual(self.git("rev-parse", "HEAD", cwd=DEVICE), active)

        # The shared output accepts the trial and keeps the finished kernel.
        self.build("--pin", f"device={trial}")
        self.assertEqual((self.lab / DEVICE / "source").read_text(), "trial")
        untouched()
        self.build("--pin", f"device={trial}", fail="modules", success=False, steps="modules")
        untouched()
        self.build()
        self.assertEqual((self.lab / DEVICE / "source").read_text(), "active")
        for bad in (("--pin", "device=abc"), ("--pin", f"device={'0' * 40}"),
                    ("--pin", f"device={trial}", "--pin", f"device={active}")):
            self.build(*bad, success=False, steps="")
            untouched()

    def test_protect_unowned_and_busy_paths(self):
        self.out.mkdir(mode=0o700)
        sentinel = self.out / "file"
        sentinel.touch()
        self.build("--clean", success=False, steps="")
        self.assertTrue(sentinel.exists())
        alias = self.base / "alias"
        alias.symlink_to(self.out)
        for bad in (self.ws / "out", self.profile / "out", alias):
            self.build(bad, success=False, steps="")
        sentinel.unlink()
        self.build(steps="kernel modules pack audit")
        for name in (".", "work"):
            fd = os.open(self.out / name, os.O_RDONLY)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX)
                self.build("--clean", success=False, steps="")
            finally:
                os.close(fd)
        (self.out / "audit").rename(self.base / "original")
        (self.out / "audit").symlink_to(self.base / "original")
        self.build("--clean", success=False, steps="")
        self.assertTrue((self.base / "original/report.json").exists())


if __name__ == "__main__":
    unittest.main()
