# SPDX-License-Identifier: GPL-2.0-only
"""Single Boot KernelSU layout, packing and provenance checks."""
import hashlib
from pathlib import Path
import runpy
import struct
import subprocess
import tempfile
import unittest

TOOLS = Path(__file__).resolve().parents[2] / "experiment/7.3/tools/single-boot"
ksu = runpy.run_path(str(TOOLS / "kernelsu.py"))
btf = runpy.run_path(str(TOOLS / "lkm_layout.py"))


def blob(offset=32, size=8, width=0, kind=4, label=b"demo", anonymous=False, member_size=4):
    strings = b"\0" + label + b"\0field\0"
    name = len(label) + 2
    types = struct.pack("<IIII", 0, 1 << 24, member_size, member_size * 8)
    flags = (1 << 31 if width else 0) | kind << 24 | 1
    types += struct.pack("<6I", 0 if anonymous else 1, flags, size, name, 1, width << 24 | offset)
    if anonymous:
        types += struct.pack("<6I", 1, 4 << 24 | 1, size, 0, 2, 0)
    return struct.pack("<HBB5I", 0xeb9f, 1, 0, 24, 0, len(types), len(types), len(strings)) + types + strings


class Layout(unittest.TestCase):
    def compare(self, left, right):
        return btf["compare"](btf["layouts"](left), btf["layouts"](right))

    def test_same_layout_and_module_only(self):
        module = btf["layouts"](blob())
        module.update(btf["layouts"](blob(label=b"internal")))
        self.assertEqual(btf["compare"](btf["layouts"](blob()), module), 1)

    def test_size_offset_and_bitfields(self):
        for changed in (blob(size=12), blob(offset=0), blob(width=3), blob(member_size=2)):
            with self.assertRaisesRegex(ValueError, "demo"):
                self.compare(blob(), changed)

    def test_anonymous_union(self):
        with self.assertRaisesRegex(ValueError, "demo"):
            self.compare(blob(kind=5, anonymous=True), blob(kind=5, anonymous=True, offset=0))

    def test_unrelated_or_truncated(self):
        with self.assertRaisesRegex(ValueError, "Tidak ada"):
            self.compare(blob(), blob(label=b"other"))
        with self.assertRaises(ValueError):
            self.compare(blob(), blob()[:-1])


class Ramdisk(unittest.TestCase):
    def setUp(self):
        template = TOOLS.parents[1] / "ramdisk/kernelsu-ramdisk-7.3.lz4"
        self.data = subprocess.check_output(["lz4", "-dc", template])

    def test_preserve_init_and_alignment(self):
        for n in range(1, 5):
            new = ksu["replace_module"](self.data, b"x" * n)
            (_, a, b), (_, c, d) = ksu["ramdisk_parts"](new)
            self.assertEqual(new[a:b], self.data[a:b])
            self.assertEqual(new[c:d], b"x" * n)
            self.assertEqual(len(new) % 512, 0)

    def test_reject_unexpected_archive(self):
        with self.assertRaises(ValueError):
            ksu["replace_module"](self.data + b"extra", b"new")

    def test_installed_module(self):
        module = b"\0vermagic=7.3.6-test SMP\0"
        raw = ksu["replace_module"](self.data, module)
        rd = subprocess.check_output(["lz4", "-l", "-c"], input=raw)
        info = dict(kernel_release="7.3.6-test", kernelsu_commit=ksu["PIN"], kernelsu_layouts="2",
                    kernelsu_module_sha256=hashlib.sha256(module).hexdigest(),
                    kernelsu_ramdisk_bytes=str(len(rd)), kernelsu_ramdisk_sha256=hashlib.sha256(rd).hexdigest())
        with tempfile.TemporaryDirectory() as tmp:
            image = Path(tmp) / "boot.img"
            image.write_bytes(struct.pack("<8sII", b"ANDROID!", 17, len(rd)).ljust(8192, b"\0") + rd)
            ksu["verify_boot"](image, info)
            for key in ("kernel_release", "kernelsu_commit", "kernelsu_layouts",
                        "kernelsu_module_sha256", "kernelsu_ramdisk_sha256"):
                with self.subTest(key=key), self.assertRaises(ValueError):
                    ksu["verify_boot"](image, {**info, key: "0"})
