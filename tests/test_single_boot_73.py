# SPDX-License-Identifier: GPL-2.0-only
"""Negative tests for local 7.3 Single Boot gates."""
from pathlib import Path
import runpy
import tempfile
import unittest

TOOLS = Path(__file__).resolve().parents[1] / "experiment/7.3/tools"
verify = runpy.run_path(str(TOOLS / "verify-single-boot.py"))
pack = runpy.run_path(str(TOOLS / "pack.py"))


class ModuleOrder(unittest.TestCase):
    def setUp(self):
        self.first = ["single_boot_dlkm.ko"]
        self.batch = ["incrementalfs.ko", "task_turbo.ko", "vip_engine.ko", "hiber.ko"]
        self.late = ["cfg80211.ko", "wifi.ko"]
        self.graph = {x: set() for x in self.first + self.batch + self.late}
        self.graph["wifi.ko"].add("cfg80211.ko")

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
