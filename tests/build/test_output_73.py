# SPDX-License-Identifier: GPL-2.0-only
"""Exercise the build driver with real sources and small stand-ins for the compilers."""
import fcntl
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

from build import output
from image import pack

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
        shutil.copytree(PROFILE.parents[1] / "devices", self.base / "manifest/devices")
        (self.base / "manifest/tools").mkdir()
        shutil.copy(PROFILE.parents[1] / "tools/module_list.py", self.base / "manifest/tools")
        device.write_text("DEVICE=x6871\nPLATFORM=mt6895\nOVERLAYS=x\nLOCALVERSION_SUFFIX=-test\n")
        self.device = device
        (self.ws / "toolchain").mkdir(parents=True)
        shutil.copy(PROFILE / "toolchain.lock", self.ws / "toolchain")
        folder = self.profile / "patches/single-boot"
        (folder / "series").write_text("# order\nloader.patch\n")
        self.patch = folder / "loader.patch"
        self.patch.write_text("diff --git a/loader.c b/loader.c\nnew file mode 100644\n"
                              "--- /dev/null\n+++ b/loader.c\n@@ -0,0 +1 @@\n+int patched;\n")
        for repo in PREFIX:
            (self.ws / repo).mkdir(parents=True)
            self.git("init", "-q", cwd=repo)
            self.git("remote", "add", "alps", self.base / "remote", cwd=repo)
            self.update(repo, "first")

        def fake(name, body):
            (self.profile / name).write_text(
                '#!/bin/bash\nset -euo pipefail\n'
                'source "$(dirname "$0")/../common.sh"\nstep() { echo "$1" >> "$WS/calls"\n'
                '    [[ ${FAIL:-} != "$1" ]] || exit 9; }\n' + body)

        fake("tools/build/kernel.sh", """
            verify_lab "$1"
            [[ $(cat "$1/.kernel-key" 2>/dev/null) != "$(kernel_key)" ]] || exit 0
            rm -f "$1/.kernel-key"
            step kernel
            kernel_key > "$1/.kernel-key"
        """)
        fake("tools/build/modules.sh", """
            verify_lab "$1"
            rm -f "$1/.modules-key"
            step modules
            modules_key > "$1/.modules-key"
        """)
        # Keep preflight checks real even though no kernel is compiled here.
        package = self.ws / "package"
        package.mkdir()
        info = dict(pack.read_target(), boot_bytes=4, kernelsu_ramdisk_bytes=1)
        (package / ".buildinfo").write_text("".join(f"{k}={v}\n" for k, v in info.items()))
        (package / pack.TARGET_NOTE_NAME).write_text(pack.target_note(info))
        (package / pack.BASE_BOOT_NAME).write_bytes(b"boot")
        (package / pack.KERNELSU_BOOT_NAME).write_bytes(b"root")
        pack.write_checksums(package)
        fake("tools/image/image.sh", """
            [[ $# == 2 ]]
            step pack
            mkdir -p "$2/dist"
            cp "$1/.modules-key" "$2/"
            mkdir -p "$2/out" "$2/stage/rd/lib/modules"
            touch "$2/out/vmlinux"
            echo "{\\"inputs\\": \\"$(cat inputs)\\"}" > "$2/.cache.json"
            cp -a package/. "$2/dist/"
            if [[ ${FAIL:-} == hash ]]; then echo broken > "$2/dist/boot.img"; fi
        """)
        fake("tools/verify/audit.sh", """
            [[ $# == 3 ]]
            mkdir "$3"
            step audit
            cat inputs > "$3/report.json"
        """)
        with (self.profile / "tools/image/cache.py").open("a") as stream:
            stream.write('\ndef inputs(lab, work): return Path("inputs").read_text()\n')
        (self.ws / "inputs").write_text("one")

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
        result = subprocess.run([self.profile / "build.sh", *args], cwd=self.ws,
                                env=dict(PATH=os.environ["PATH"], FAIL=fail),
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode == 0, success, result.stderr)
        self.assertEqual(calls.read_text().split(), steps.split(), result.stderr)
        return result.stderr

    def test_sources_follow_pins_without_touching_the_workspace(self):
        self.update(DEVICE, "local work", lock=False)
        (self.ws / DEVICE / "source").write_text("uncommitted")
        self.build("source", steps="")
        self.assertEqual((self.lab / DEVICE / "source").read_text(), "first")
        self.assertEqual((self.lab / "common/loader.c").read_text(), "int patched;\n")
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
        (self.ws / "inputs").write_text("two")
        self.build()
        self.assertFalse((self.out / "work/kept").exists())
        self.update("common", "second")
        self.build(steps=full)
        self.assertEqual((self.lab / "common/source").read_text(), "second")
        self.patch.write_text(self.patch.read_text().replace("patched", "updated"))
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

    def test_single_stage(self):
        for stage in ("kernel", "audit"):
            self.build(stage, success=False, steps="")
        for args in (("source",), ("kernel",), ("modules",), ("image",), ("audit",)):
            steps = {"source": "", "image": "pack"}.get(args[0], args[0])
            self.build(*args, steps=steps)
        self.assertEqual((self.out / "audit/report.json").read_text(), "one")
        # A later audit keeps the package. A new toolchain never drops the lab by surprise.
        (self.out / "work/kept").touch()
        self.build("audit", self.out, steps="audit")
        self.assertTrue((self.out / "work/kept").exists())
        self.build("--clean", "kernel", success=False, steps="")
        with (self.profile / "tools/build/env.sh").open("a") as stream:
            stream.write("# changed\n")
        self.build("modules", success=False, steps="")
        self.assertTrue((self.out / "work/kept").exists())
        self.build(steps="kernel modules pack audit")

    def refuse(self, *stages):
        """A refused stage must keep the finished package and its report."""
        for stage in stages:
            with self.subTest(stage=stage):
                error = self.build(stage, success=False, steps="")
                self.assertIn("dahulu", error)
                self.assertEqual((self.out / "audit/report.json").read_text(), "one")
                self.assertTrue((self.out / "work/dist/boot.img").exists())

    def test_refused_stage_keeps_results(self):
        self.build(steps="kernel modules pack audit")
        saved = self.device.read_text()
        self.device.write_text(saved.replace("-test", "-renamed"))
        self.refuse("modules", "image", "audit")
        self.device.write_text(saved)
        lock = (self.profile / "full.lock").read_text()
        self.update(DEVICE, "second")
        self.refuse("kernel", "modules", "image", "audit")
        (self.profile / "full.lock").write_text(lock)
        self.build("audit", steps="audit")

    def test_module_settings_reach_the_package(self):
        self.build(steps="kernel modules pack audit")
        settings = [(self.device, "OVERLAYS=x", "OVERLAYS=y"),
                    (self.device, "PLATFORM=mt6895", "PLATFORM=other")]
        settings += [(self.profile / "tools/build" / name, None, "# changed\n")
                     for name in ("modules.sh", "module_rules.py", "objects.py")]
        for path, old, new in settings:
            text = path.read_text()
            path.write_text(text.replace(old, new) if old else text + new)
            with self.subTest(path=path.name, new=new):
                self.refuse("image", "audit")
            path.write_text(text)
        # The device lists only include these. A comment does not change them.
        lists = self.base / "manifest/devices/soc/mt6895"
        path = lists / "ondemand-modules.txt"
        path.write_text("# changed\n" + path.read_text())
        self.build("audit", steps="audit")
        path = lists / "dlkm/vendor_dlkm/modules.txt"
        rows = path.read_text().splitlines(True)
        path.write_text("".join(rows[:-1]))
        self.refuse("image", "audit")
        self.build("modules", steps="modules")
        # The finished package still holds the previous modules.
        self.assertIn("tahap image", self.build("audit", success=False, steps=""))
        self.build("image", steps="pack")
        self.build("audit", steps="audit")

    def test_audit_needs_a_complete_package(self):
        self.build(steps="kernel modules pack audit")
        report = self.out / "audit/report.json"
        work = self.out / "work"
        for name in ("dist", "dist/boot.img", "dist/SHA256SUMS", "out/vmlinux",
                     "stage/rd/lib/modules"):
            with self.subTest(missing=name):
                (work / name).rename(self.base / "aside")
                self.assertIn("dahulu", self.build("audit", success=False, steps=""))
                self.assertTrue(report.exists())
                (self.base / "aside").rename(work / name)
        (work / "dist/boot.img").write_text("changed")
        self.build("audit", success=False, steps="")
        self.assertTrue(report.exists())

    def test_truncated_checksums_keep_audit_report(self):
        self.build(steps="kernel modules pack audit")
        sums = self.out / "work/dist/SHA256SUMS"
        # A complete first line alone still passes sha256sum --strict -c.
        sums.write_text(sums.read_text().splitlines(keepends=True)[0])
        self.refuse("audit")

    def test_lab_from_older_scripts_is_rebuilt(self):
        self.build(steps="kernel modules pack audit")
        (self.lab / ".patched-tree").rename(self.lab / ".pilot-tree")
        old = subprocess.check_output(
            "{ cat toolchain.lock tools/build/env.sh; echo ccache=0; } | sha256sum | cut -d' ' -f1",
            shell=True, cwd=self.profile, text=True)
        (self.lab / ".config-key").write_text(old)
        self.assertIn("bangun dari nol", self.build(steps="kernel modules pack audit"))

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
        self.build("--pin", f"device={trial}", "source", self.out, steps="")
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


class OutputRootTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.root = self.base / "out 7.3"
        self.root.mkdir(mode=0o700)
        self.check()

    def check(self, *mounts):
        info = self.base / "mountinfo"
        info.write_text("".join(f"{i} 1 0:{i} / {path} rw shared:1 - ext4 /dev/x rw\n"
                                for i, path in enumerate(("/", *mounts))))
        found = output.mount_points(info)
        # build.sh opens the output on fd 5 before it calls this check.
        with mock.patch.object(output.os, "fstat", return_value=self.root.stat()), \
                mock.patch.object(output, "mount_points", return_value=found):
            output.check_root(self.root, self.base / "ws")

    def test_overlayfs_file_is_not_a_mount(self):
        (self.root / "lab.pipeline.lock").touch()
        # Files and directories may report different devices on overlayfs.
        with mock.patch.object(Path, "is_mount", return_value=True):
            self.check()

    def test_mount_and_symlink_are_rejected(self):
        (self.root / "lab").mkdir()
        with self.assertRaisesRegex(ValueError, "mount di root output"):
            self.check(str(self.root / "lab").replace(" ", "\\040"))
        (self.root / "work").symlink_to(self.base)
        with self.assertRaisesRegex(ValueError, "Symlink"):
            self.check()

    def test_kernel_mount_table_is_readable(self):
        self.assertIn(Path("/"), output.mount_points())


if __name__ == "__main__":
    unittest.main()
