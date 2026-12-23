# SPDX-License-Identifier: GPL-2.0-only
"""Host tests for local ABI criteria against the active full build."""
import contextlib
import io
import os
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

PROFILE = Path(__file__).resolve().parents[2] / "experiment/7.3"
M5 = runpy.run_path(str(PROFILE / "tools/abi/verify-m5.py"))


class LocalMode(unittest.TestCase):
    common = "--lab lab --work work --single-boot-dir modules --report report".split()

    def test_explicit_modes(self):
        parse = M5["arguments"]
        local = parse(self.common + ["--local"])
        self.assertTrue(local.local)
        self.assertIsNone(local.provisional)
        self.assertFalse(local.with_stg)
        self.assertTrue(parse(self.common + ["--local", "--with-stg"]).with_stg)
        diagnostic = parse(self.common + ["--local", "--previous-stg", "previous.stg"])
        self.assertTrue(diagnostic.with_stg)
        self.assertEqual(diagnostic.previous_stg, Path("previous.stg"))
        old = ["--provisional", "ps6", "--local-stg", "m4"]
        self.assertEqual(parse(self.common + old).provisional, Path("ps6"))
        for extra in ([], old[:2], old + ["--local"], old + ["--with-stg"],
                      old + ["--previous-stg", "previous.stg"],
                      ["--local", "--local-stg", "m4"],
                      ["--local", "--provisional", "ps6", "--local-stg", "m4"]):
            with self.subTest(extra=extra), contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                parse(self.common + extra)

    def test_allowlist_cannot_supply_own_checksums(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            with self.assertRaisesRegex(ValueError, "hilang"):
                M5["reviewed_scope"](folder)
            (folder / "x6871.raw").write_text("addition\n")
            (folder / "consumers.tsv").write_text("symbol\tprovider\n")
            sums = "".join(f"{M5['digest'](folder / name)}  {name}\n"
                           for name in ("x6871.raw", "consumers.tsv"))
            (folder / "SHA256SUMS").write_text(sums)
            with self.assertRaisesRegex(ValueError, "x6871.raw"):
                M5["reviewed_scope"](folder)
        self.assertEqual(len(M5["reviewed_scope"]()), 1080)

    def test_local_scope_and_stg_consistency(self):
        kmi = {"monitored", "missing_kmi"}
        x6871 = {"monitored", "extra"}
        exports = {"monitored": 1, "extra": 2, "other": 3}
        allowed, names, missing_kmi = M5["local_scope"](kmi, x6871, set(exports))
        self.assertEqual(allowed, {"monitored", "missing_kmi", "extra"})
        self.assertEqual(names, ["extra", "monitored"])
        self.assertEqual(missing_kmi, ["missing_kmi"])
        local = {"extra": 2, "monitored": 1}
        self.assertFalse(M5["stg_consistent"](exports, exports, local, names, missing_kmi))

        allowed, names, missing_kmi = M5["local_scope"]({"monitored", "extra"}, set(), set(exports))
        self.assertEqual(allowed, {"monitored", "extra"})
        self.assertTrue(M5["stg_consistent"](exports, exports, local, names, missing_kmi))
        changed = dict(exports, monitored=9)
        self.assertFalse(M5["stg_consistent"](changed, exports, local, names, missing_kmi))
        self.assertFalse(M5["stg_consistent"](exports, exports, {"monitored": 1}, names, missing_kmi))
        self.assertFalse(M5["stg_consistent"]({}, {}, {}, names, missing_kmi))

    def test_local_scope(self):
        ref = {"monitored": 1}
        imports = {"a.ko": (set(), {"monitored": 1, "new": 3, "peer": 4})}
        providers = {"monitored": (1, "vmlinux"), "new": (3, "vmlinux"), "peer": (4, "b.ko")}
        result = M5["compare"](imports, providers, set(), ref, set(ref))
        self.assertEqual(result["non_kmi"], {"a.ko": ["new"]})
        self.assertEqual(M5["local_checks"](True, result),
                         {"local_abi": True, "local_imports": False})
        protected = M5["compare"](imports, providers, {"a.ko"}, ref, set(ref))
        self.assertTrue(all(M5["local_checks"](True, protected).values()))

    def test_mismatch_even_with_consistent_candidate(self):
        ref = {"monitored": 1}
        imports = {"a.ko": (set(), {"monitored": 2})}
        result = M5["compare"](imports, {"monitored": (2, "vmlinux")}, set(), ref, set(ref))
        self.assertFalse(M5["local_checks"](True, result)["local_abi"])
        clean = {"crc": {}, "non_kmi": {}}
        self.assertTrue(all(M5["local_checks"](True, clean).values()))
        self.assertFalse(M5["local_checks"](False, clean)["local_abi"])

    def test_diff_tool_error_is_fatal(self):
        with patch.dict(os.environ, STGDIFF="stgdiff"), patch("subprocess.run") as run:
            run.return_value = subprocess.CompletedProcess(["stgdiff"], 2)
            with self.assertRaises(subprocess.CalledProcessError):
                M5["compare_stg"]("a", "b", "out")

    def test_diagnostic_difference_is_not_fatal(self):
        with patch.dict(os.environ, STGDIFF="stgdiff"), patch("subprocess.run") as run:
            run.return_value = subprocess.CompletedProcess(["stgdiff"], 4)
            self.assertFalse(M5["compare_stg"]("a", "b", "out"))


class ElfExports(unittest.TestCase):
    def elf(self, base=0):
        data = b"head" + bytes.fromhex("ef cd ab 89")
        section = SimpleNamespace(name="__kcrctab", addr=base, type=1)
        symbols = [SimpleNamespace(name="__ksymtab_sample"),
                   SimpleNamespace(name="__crc_sample", value=base + 4, shndx=1)]
        return SimpleNamespace(symbols=symbols, sections=[None, section],
                               section_bytes_at=lambda sec, pos, size: data[pos:pos + size])

    def test_relative_linked_and_absolute(self):
        for base in (0, 0xffffffc081c7c000):
            self.assertEqual(M5["elf_crcs"](self.elf(base), "file"), {"sample": 0x89abcdef})
        elf = self.elf()
        elf.symbols[1].shndx = 0xfff1
        self.assertEqual(M5["elf_crcs"](elf, "file"), {"sample": 4})

    def test_reject_missing_duplicate_and_invalid_crc(self):
        for index in (0, 1):
            elf = self.elf()
            del elf.symbols[index]
            with self.assertRaisesRegex(ValueError, "berbeda"):
                M5["elf_crcs"](elf, "file")
        elf = self.elf()
        elf.symbols.append(elf.symbols[1])
        with self.assertRaisesRegex(ValueError, "ganda"):
            M5["elf_crcs"](elf, "file")
        for index, value in ((1, 6), (0, 0), (2, 0), (0xfff1, 2**32)):
            elf = self.elf()
            elf.symbols[1].shndx, elf.symbols[1].value = index, value
            with self.assertRaisesRegex(ValueError, "tidak valid"):
                M5["elf_crcs"](elf, "file")

    def test_reject_duplicate_provider(self):
        with patch("runpy.run_path", return_value={"Elf": lambda path: self.elf()}):
            with self.assertRaisesRegex(ValueError, "Ekspor ganda"):
                M5["elf_exports"]([Path("vmlinux"), Path("other.ko")])

    def test_compare_all_exports_and_providers(self):
        expected = {"foo": (1, "vmlinux"), "bar": (2, "driver"), "gone": (0, "old")}
        actual = {"foo": (1, "driver"), "bar": (0, "driver"), "new": (1, "driver")}
        diff = M5["elf_differences"]
        self.assertFalse(any(diff(expected, expected).values()))
        self.assertEqual(diff(actual, expected), dict(changed={"bar": ["0x0", "0x2"]},
                                                    wrong_owner=["foo"], extra=["new"], elf_missing=["gone"]))
