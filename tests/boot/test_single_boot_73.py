# SPDX-License-Identifier: GPL-2.0-only
"""Negative tests for local 7.3 Single Boot gates."""
from pathlib import Path
import os
import runpy
import tempfile
import unittest

TOOLS = Path(__file__).resolve().parents[2] / "experiment/7.3/tools"
verify = runpy.run_path(str(TOOLS / "single-boot/verify-single-boot.py"))
pack = runpy.run_path(str(TOOLS / "single-boot/pack.py"))


class ModuleOrder(unittest.TestCase):
    def setUp(self):
        self.first = ["single_boot_dlkm.ko"]
        self.batch = ["incrementalfs.ko", "task_turbo.ko", "vip_engine.ko", "hiber.ko",
                      "scheduler.ko", "trans_sched.ko"]
        self.late = ["cfg80211.ko", "wifi.ko"]
        self.graph = {x: set() for x in self.first + self.batch + self.late}
        self.graph["wifi.ko"].add("cfg80211.ko")
        self.graph["trans_sched.ko"].add("scheduler.ko")

    def check(self):
        verify["phases"](self.graph, self.first, [], self.batch, self.late, {"cfg80211.ko"})

    def test_valid(self):
        self.check()

    def test_firmware_dependency(self):
        self.batch.append(self.late.pop())
        with self.assertRaises(ValueError):
            self.check()

    def test_cfg80211_before_vendor(self):
        self.batch.append(self.late.pop(0))
        with self.assertRaises(ValueError):
            self.check()

    def test_duplicate(self):
        self.late.append("hiber.ko")
        with self.assertRaises(ValueError):
            self.check()

    def test_reversed_vip(self):
        self.batch[1:3] = reversed(self.batch[1:3])
        with self.assertRaises(ValueError):
            self.check()

    def test_trans_sched_requires_provider(self):
        self.graph["trans_sched.ko"].clear()
        with self.assertRaisesRegex(ValueError, "Dependensi trans_sched"):
            self.check()

    def test_trans_sched_wrong_order(self):
        self.batch[-2:] = reversed(self.batch[-2:])
        with self.assertRaisesRegex(ValueError, "Urutan salah trans_sched"):
            self.check()

    def test_missing_trans_sched(self):
        self.batch.remove("trans_sched.ko")
        del self.graph["trans_sched.ko"]
        with self.assertRaisesRegex(ValueError, "Modul wajib hilang trans_sched"):
            self.check()

    def test_missing_trigger(self):
        self.first.clear()
        with self.assertRaises(ValueError):
            self.check()


class ImageChecks(unittest.TestCase):
    def test_signature_trailer_alone_is_insufficient(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            module = root / "cfg80211.ko"
            module.write_bytes(b"x" * 16 + verify["SIG"])
            with self.assertRaises(ValueError):
                verify["verify_signature"](module, root / "cert.pem", root)

    def test_archive_rejects_escape(self):
        name = b"lib/modules/..\0"
        fields = [0] * 13
        fields[11] = len(name)
        header = "070701" + "".join(f"{x:08x}" for x in fields)
        with self.assertRaisesRegex(ValueError, "Entri newc"):
            pack["check_archive"](header.encode() + name, Path("."))


class PatchSeries(unittest.TestCase):
    def test_single_boot_series_is_complete(self):
        series_dir = TOOLS.parent / "patches/single-boot"
        series = series_dir / "series"
        self.assertTrue(series.is_file())
        patches = [line.strip() for line in series.read_text().splitlines()
                   if line.strip() and not line.strip().startswith("#")]
        self.assertGreaterEqual(len(patches), 2)
        self.assertEqual(patches[0], "loader.patch")
        self.assertEqual(len(patches), len(set(patches)))
        for name in patches:
            patch = series_dir / name
            self.assertTrue(patch.is_file(), name)
            self.assertIn("SPDX-License-Identifier:", patch.read_text().splitlines()[0], name)


class KernelSuRamdisk(unittest.TestCase):
    def test_bundled_ramdisk_checksum_and_lz4_header(self):
        rd_dir = TOOLS.parent / "ramdisk"
        sums = dict(reversed(line.split()) for line in (rd_dir / "SHA256SUMS").read_text().splitlines() if line)
        self.assertIn("kernelsu-ramdisk-7.3.lz4", sums)
        ramdisk = pack["resolve_kernelsu_ramdisk"](None)
        self.assertEqual(ramdisk, (rd_dir / "kernelsu-ramdisk-7.3.lz4").resolve())
        self.assertEqual(pack["sha"](ramdisk), sums["kernelsu-ramdisk-7.3.lz4"])
        self.assertEqual(ramdisk.read_bytes()[:4], b"\x02\x21\x4c\x18")

    def test_missing_ramdisk_rejected(self):
        with self.assertRaisesRegex(ValueError, "Ramdisk KernelSU"):
            pack["resolve_kernelsu_ramdisk"]("/nonexistent/kernelsu-ramdisk.lz4")


cache = runpy.run_path(str(TOOLS / "single-boot/m4cache.py"))
shared = runpy.run_path(str(TOOLS.parents[2] / "tools/single-boot/stage-single-boot.py"))


class WarmBuild(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        for name in ("out", "trigger", "stage/rd/lib/modules"):
            (self.work / name).mkdir(parents=True)
        for name in ("out/vmlinux", "out/a.o", "trigger/loader.ko",
                     "initramfs.cpio", "initramfs.cpio.zst", "stage/rd/lib/modules/test.ko"):
            (self.work / name).write_bytes(b"initial")
        self.inputs = dict(pin="pinned", tools="clang")
        cache["start"](self.work, self.inputs, False)
        self.assertFalse(cache["reuse_image"](self.work))
        cache["finish"](self.work, self.inputs)

    def test_hit_then_interruption(self):
        cache["start"](self.work, self.inputs, True)
        self.assertTrue(cache["reuse_image"](self.work))
        with self.assertRaises(ValueError):
            cache["start"](self.work, self.inputs, True)

    def test_pin_and_toolchain_invalidation(self):
        for field in self.inputs:
            with self.subTest(field=field), self.assertRaises(ValueError):
                cache["start"](self.work, {**self.inputs, field: "other"}, True)

    def test_trigger_and_partial_output_corruption(self):
        for name in ("out/vmlinux", "out/a.o", "trigger/loader.ko"):
            path = self.work / name
            for data, keep_mtime in ((b"other", False), (b"changed", True)):
                cache["start"](self.work, self.inputs, True)
                cache["finish"](self.work, self.inputs)
                before = path.stat()
                path.write_bytes(data)
                if keep_mtime:
                    os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))
                with self.subTest(name=name, data=data), self.assertRaises(ValueError):
                    cache["start"](self.work, self.inputs, True)
                (self.work / ".m4-cache.json").unlink()
                cache["start"](self.work, self.inputs, False)
                cache["finish"](self.work, self.inputs)

    def test_payload_invalidates_only_image(self):
        from unittest.mock import patch
        import os
        cache["start"](self.work, self.inputs, True)
        with patch.dict(os.environ, ZSTD_LEVEL="changed"):
            self.assertFalse(cache["reuse_image"](self.work))
        for name in ("stage/rd/lib/modules/test.ko", "initramfs.cpio.zst"):
            path = self.work / name
            path.write_bytes(b"other")
            self.assertFalse(cache["reuse_image"](self.work))
            path.write_bytes(b"initial")
        (self.work / "stage/rd/lib/modules/modules.load").touch()
        self.assertFalse(cache["reuse_image"](self.work))

    def test_change_during_build_is_rejected(self):
        cache["start"](self.work, self.inputs, True)
        with self.assertRaises(ValueError):
            cache["finish"](self.work, dict(pin="other"))
        self.assertFalse((self.work / ".m4-cache.json").exists())

    def test_module_hit_only_for_same_input_and_strip(self):
        cls = shared["ModuleCache"]
        root = self.work / "module-cache"
        src, dst = self.work / "raw", self.work / "module.ko"
        src.write_bytes(b"raw")
        first = cls(root, "true")
        self.assertFalse(first.restore(src, dst, True))
        dst.write_bytes(b"stripped")
        first.save()
        dst.unlink()
        self.assertTrue(cls(root, "true").restore(src, dst, True))
        self.assertEqual(dst.read_bytes(), b"stripped")
        dst.unlink()
        self.assertFalse(cls(root, "false").restore(src, dst, True))
        self.assertFalse(cls(root, "true").restore(src, dst, False))
        src.write_bytes(b"changed")
        self.assertFalse(cls(root, "true").restore(src, dst, True))
        src.write_bytes(b"raw")
        (root / dst.name).write_bytes(b"corrupt")
        self.assertFalse(cls(root, "true").restore(src, dst, True))

    def test_replace_only_generated_distribution(self):
        prior = self.work / "M4-experimental"
        prior.mkdir()
        (prior / ".buildinfo").write_text("first")
        pack["write_checksums"](prior)
        fresh = self.work / "dist"
        fresh.mkdir()
        (fresh / ".buildinfo").write_text("second")
        with self.assertRaises(ValueError):
            pack["publish"](fresh, prior, False)
        extra = prior / "notes"
        extra.touch()
        with self.assertRaises(ValueError):
            pack["publish"](fresh, prior, True)
        extra.unlink()
        pack["publish"](fresh, prior, True)
        self.assertEqual((prior / ".buildinfo").read_text(), "second")


class PipelineArguments(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.ws = self.root / "ws"
        for path in (".repo/manifests", "tools", "kernel_device_modules-7.3",
                     "vendor/mediatek/kernel_modules"):
            (self.ws / path).mkdir(parents=True)
        bazel = self.ws / "tools/bazel"
        bazel.touch(mode=0o700)

    def reject(self, report, expected, level="19"):
        import os
        import subprocess
        run = subprocess.run(
            [TOOLS.parent / "build-kernelsu.sh", "--incremental", "../lab", "../work", report],
            cwd=self.ws, env={"PATH": os.environ["PATH"], "ZSTD_LEVEL": level},
            capture_output=True, text=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn(expected, run.stderr)
        self.assertFalse((self.root / "lab.pipeline.lock").exists())

    def test_report_cannot_alias_build_paths(self):
        for path in ("../lab", "../work", "../lab/results", "../work/results", "results"):
            with self.subTest(path=path):
                self.reject(path, "Pisahkan workspace")

    def test_invalid_zstd_fails_before_build(self):
        for level in ("0", "20", "abc"):
            with self.subTest(level=level):
                self.reject("../report", "ZSTD_LEVEL", level)

    def test_mgk_inputs_track_device_overlay_order(self):
        import os
        import shutil
        import subprocess

        profile = self.root / "experiment/7.3"
        shutil.copytree(TOOLS.parent, profile)
        device = self.root / "devices/x6871/device.env"
        device.parent.mkdir(parents=True)
        content = 'DEVICE=x6871\nPLATFORM=mt6895\nOVERLAYS="first.config second.config"\n'
        device.write_text(content)
        for name in ("kernel_device_modules-7.3", "vendor/mediatek/kernel_modules"):
            repo = self.ws / name
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            subprocess.run(["git", "-c", "core.hooksPath=/dev/null",
                            "-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
                            "commit", "-qm", "fixture", "--allow-empty", "--no-gpg-sign"],
                           cwd=repo, check=True)

        def fingerprint():
            return subprocess.check_output(
                ["bash", "-euc", 'source "$1"; mgk_inputs "$WS"', "test", profile / "profile.env"],
                cwd=self.ws, env={"PATH": os.environ["PATH"]})

        def base_fingerprint():
            return subprocess.check_output(
                ["bash", "-euc", 'source "$1"; mgk_base_inputs "$WS"', "test", profile / "profile.env"],
                cwd=self.ws, env={"PATH": os.environ["PATH"]})

        original = fingerprint()
        base = base_fingerprint()
        device.write_text(content.replace("first.config second.config", "second.config first.config"))
        self.assertNotEqual(fingerprint(), original)
        self.assertNotEqual(base_fingerprint(), base)
        device.write_text(content)
        self.assertEqual(fingerprint(), original)

        repo = self.ws / "kernel_device_modules-7.3"
        (repo / "BUILD.bazel").write_text("# fixture\n")
        subprocess.run(["git", "-c", "core.hooksPath=/dev/null",
                        "-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
                        "add", "BUILD.bazel"], cwd=repo, check=True)
        subprocess.run(["git", "-c", "core.hooksPath=/dev/null",
                        "-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
                        "commit", "-qm", "graph", "--no-gpg-sign"], cwd=repo, check=True)
        self.assertNotEqual(fingerprint(), original)
        self.assertEqual(base_fingerprint(), base)


class RelinkTests(unittest.TestCase):
    reuse = runpy.run_path(str(TOOLS / "single-boot/reuse.py"))

    def test_only_initramfs_and_link_metadata(self):
        with tempfile.TemporaryDirectory() as folder:
            work = Path(folder)
            log = work / "relink.log"
            good = ("# AS      usr/initramfs_data.o\n# LD      vmlinux.o\n"
                    "# CC      init/version-timestamp.o\n  AS      .tmp_vmlinux1.kallsyms.o\n"
                    "  LD      vmlinux.unstripped\n")
            log.write_text(good)
            self.reuse["trace"](work)
            for command in ("# CC      kernel/fork.o", "  RUSTC   rust/kernel.o",
                            "# AS      arch/arm64/kernel/head.o"):
                log.write_text(good + command + "\n")
                with self.assertRaisesRegex(ValueError, "Kompilasi inti"):
                    self.reuse["trace"](work)
            log.write_text("# AS      usr/initramfs_data.o\n")
            with self.assertRaisesRegex(ValueError, "tidak lengkap"):
                self.reuse["trace"](work)

    def test_isolated_copy_no_private_key_or_shared_writes(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            base, out = root / "base", root / "out"
            (base / "usr").mkdir(parents=True)
            (base / "certs").mkdir()
            (base / "certs/signing_key.pem").write_bytes(b"private")
            (base / "certs/signing_key.x509").write_bytes(b"public")
            (base / "source").symlink_to(base, target_is_directory=True)
            (base / "vmlinux.a").write_bytes(b"!<thin>\n")
            obj = "usr/initramfs_data.o"
            (base / obj).write_bytes(b"old")
            # Pipeline membuat work/out kosong sebelum relink; isolate
            # harus menerimanya, tetapi menolak direktori berisi.
            out.mkdir()
            with patch("subprocess.check_output", return_value=obj + "\n"):
                self.reuse["isolate"](base, out)
            busy = root / "busy"
            busy.mkdir()
            (busy / "stale").write_bytes(b"stale")
            with patch("subprocess.check_output", return_value=obj + "\n"):
                with self.assertRaisesRegex(ValueError, "relink baru"):
                    self.reuse["isolate"](base, busy)
            (out / obj).write_bytes(b"new")
            self.assertEqual((base / obj).read_bytes(), b"old")
            self.assertFalse((out / "source").is_symlink())
            self.assertFalse((out / "certs/signing_key.pem").exists())
            self.assertEqual((out / "certs/signing_key.x509").read_bytes(), b"public")
            with patch("subprocess.check_output", return_value=obj + "\n../base/" + obj):
                with self.assertRaisesRegex(ValueError, "tidak lokal"):
                    self.reuse["isolate"](base, root / "bad")
