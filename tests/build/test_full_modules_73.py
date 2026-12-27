# SPDX-License-Identifier: GPL-2.0-only
"""Regression tests for the 7.3 full module audit."""
import csv
from graphlib import CycleError
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

AUDIT = runpy.run_path(str(Path(__file__).resolve().parents[2] /
                           "profiles/7.3/tools/build/verify-full.py"))


class BinderKcfiTest(unittest.TestCase):
    def test_full_and_staged_cover_reviewed_imports(self):
        prefix = "__tracepoint_android_vh_rust_binder_"
        with (AUDIT["PROFILE"] / "abi/x6871/consumers.tsv").open() as table:
            expected = {(module, row["symbol"].removeprefix("__tracepoint_"))
                        for row in csv.DictReader(table, delimiter="\t")
                        if row["symbol"].startswith(prefix)
                        for module in row["consumers"].split(",")}
        self.assertEqual(len(expected), 9)
        wrapper = AUDIT["wrapper_hashes"]
        for staged in (False, True):
            with self.subTest(staged=staged), patch.dict(
                    wrapper.__globals__, check_probe_hashes=lambda kernel, files, probes: probes):
                probes = wrapper("vmlinux", {}, staged=staged)
                actual = {(module, hook) for module, hooks in probes.items()
                          for hook in hooks if hook.startswith("android_vh_rust_binder_")}
                self.assertEqual(actual, expected)
                self.assertIn("android_rvh_set_task_comm", probes["task_turbo.ko"])
                self.assertEqual("met.ko" in probes, not staged)

    def test_callback_must_have_one_matching_hash(self):
        module, hook = "trans_sched.ko", "android_vh_rust_binder_oneway"
        callback = "ux_oneway"
        probes = {module: {hook: callback}}
        files = {module: Path(module)}
        check = AUDIT["check_probe_hashes"]
        functions = {(1, 4): (42, callback)}
        scanner = {
            "Elf": str,
            "build_expected_hashes": lambda elf, table: table.update({hook: 42}),
            "build_func_hashes": lambda elf: functions,
        }
        with patch.object(runpy, "run_path", return_value=scanner):
            self.assertEqual(check("vmlinux", files, probes), {f"{module}/{hook}": "0000002a"})
            for values in ([], [43], [42, 42]):
                with self.subTest(values=values), self.assertRaisesRegex(ValueError, "ux_oneway"):
                    functions = {(1, i * 4): (value, callback)
                                 for i, value in enumerate(values, 1)}
                    check("vmlinux", files, probes)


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
            self.assertIsNone(AUDIT["stock_delta"](None, full, release))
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
