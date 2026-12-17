# SPDX-License-Identifier: GPL-2.0-only
import runpy
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

PROFILE = Path(__file__).resolve().parents[1] / "experiment/7.3"
audit = runpy.run_path(str(PROFILE / "tools/historical/check-m5-baseline.py"))


class BaselineTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.m4 = self.root / "m4"
        self.m4.mkdir()
        for name in ("abi-full.stg", "abi.stg"):
            (self.m4 / name).write_text('elf_symbol {\n name: "f"\n crc: 1\n}\n')
        for name in ("Module.symvers", "vmlinux.symvers"):
            (self.m4 / name).write_text("0x1 f vmlinux EXPORT_SYMBOL\n")
        (self.m4 / "abi_symbollist.raw").write_text("f\n")

    def test_consistent(self):
        self.assertEqual(audit["check_dump"](self.m4), ({"f": 1}, {"f": 1}))

    def test_missing_or_modified(self):
        with self.assertRaises(FileNotFoundError):
            audit["check_hashes"](self.root)
        (self.root / "m1").mkdir()
        (self.root / "m1/.config").write_text("changed")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            audit["check_hashes"](self.root)

    def test_wrong_crc_or_coverage(self):
        for name, contents in (("abi_symbollist.raw", "f g"),
                               ("abi.stg", ""),
                               ("Module.symvers", "0x2 f vmlinux"),
                               ("vmlinux.symvers", "0x2 f vmlinux")):
            path = self.m4 / name
            original = path.read_text()
            with self.subTest(name=name), self.assertRaises(ValueError):
                path.write_text(contents)
                audit["check_dump"](self.m4)
            path.write_text(original)
