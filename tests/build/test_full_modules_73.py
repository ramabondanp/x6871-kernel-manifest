# SPDX-License-Identifier: GPL-2.0-only
"""Regression tests for the 7.3 full module audit."""
from graphlib import CycleError
from pathlib import Path
import runpy
import tempfile
import unittest

AUDIT = runpy.run_path(str(Path(__file__).resolve().parents[2] /
                           "experiment/7.3/tools/build/verify-full.py"))


class FullModuleTest(unittest.TestCase):
    def test_transitive_order_preserves_seed_priority(self):
        graph = {"codec": {"vip"}, "vip": {"turbo"}, "turbo": set(), "hiber": set()}
        self.assertEqual(AUDIT["order"](graph, ["codec", "hiber", "turbo"]),
                         ["turbo", "vip", "codec", "hiber"])

    def test_missing_provider_and_cycle(self):
        with self.assertRaises(ValueError):
            AUDIT["order"]({"a": {"b"}}, ["a"])
        with self.assertRaises(CycleError):
            AUDIT["order"]({"a": {"b"}, "b": {"a"}}, ["a"])

    def test_abi_delta(self):
        a = {"old": (1, "vmlinux"), "change": (2, "vmlinux")}
        b = {"new": (1, "vmlinux"), "change": (3, "vmlinux")}
        self.assertEqual(AUDIT["changed"](a, b),
                         {"removed": ["old"], "added": ["new"], "crc_changed": ["change"]})

    def test_stock_delta_optional(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "Module.symvers"
            full = {"cur": (4, "vmlinux")}
            release = f"7.3.5-android18-0-g{AUDIT['COMMON_PIN'][:12]}-x6871-rama982-4k"
            self.assertIsNone(AUDIT["stock_delta"](path, full, release))
            path.write_text("0x00000002\told\tvmlinux\tEXPORT_SYMBOL\n"
                            "0x00000003\tcur\tvmlinux\tEXPORT_SYMBOL\n")
            stock = path.parent / "include/config/kernel.release"
            stock.parent.mkdir(parents=True)
            stock.write_text("7.3.2-android18-0-g3859d07ba248-4k\n")
            self.assertIsNone(AUDIT["stock_delta"](path, full, release))
            stock.write_text(release.replace("-x6871-rama982", "") + "\n")
            self.assertIsNone(AUDIT["stock_delta"](path, full, release))
            stock.write_text(f"7.3.5-android18-0-g{AUDIT['AOSP_PIN'][:12]}-4k\n")
            self.assertEqual(AUDIT["stock_delta"](path, full, release),
                             {"removed": ["old"], "added": [],
                              "crc_changed": ["cur"]})
