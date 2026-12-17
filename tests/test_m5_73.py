# SPDX-License-Identifier: GPL-2.0-only
"""Verify the scope of the provisional X6871 ABI comparison."""
from pathlib import Path
import runpy
import tempfile
import unittest

M5 = runpy.run_path(str(Path(__file__).resolve().parents[1] / "experiment/7.3/tools/abi/verify-m5.py"))


class Comparison(unittest.TestCase):
    def setUp(self):
        self.providers = {"present": (1, "vmlinux"), "extra": (2, "vmlinux"), "peer": (3, "provider.ko")}
        self.imports = {"consumer.ko": ({"optional"}, {"present": 1, "extra": 2, "peer": 3, "optional": 4})}

    def compare(self, protected=()):
        return M5["compare"](self.imports, self.providers, protected, {"present": 5}, {"present"})

    def test_local_match_is_not_a_reference_match(self):
        result = self.compare()
        self.assertEqual(result["crc"], {"consumer.ko": {"present": ["0x1", "0x5"]}})

    def test_trim_only_counts_vmlinux_providers(self):
        result = self.compare()
        self.assertEqual(result["non_kmi"], {"consumer.ko": ["extra"]})
        self.assertEqual(result["outside_by_provider"]["provider.ko"]["consumer.ko"], ["peer"])

    def test_protected_exemption_does_not_hide_crc(self):
        result = self.compare({"consumer.ko"})
        self.assertFalse(result["non_kmi"])
        self.assertTrue(result["crc"])

    def test_local_mismatch_stops_review(self):
        self.providers["present"] = (5, "vmlinux")
        with self.assertRaisesRegex(ValueError, "CRC lokal"):
            self.compare()


class BootClosure(unittest.TestCase):
    def test_recovery_cannot_depend_on_normal_boot(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / "modules.load").write_text("a.ko\n")
            (path / "modules.load.recovery").write_text("b.ko\n")
            (path / "modules.dep").write_text("a.ko:\nb.ko:\n")
            graph = {"a.ko": set(), "b.ko": set()}
            imports = {"a.ko": (set(), {}), "b.ko": (set(), {"a": 1})}
            providers = {"a": (1, "a.ko")}
            with self.assertRaises(ValueError):
                M5["check_boot"](path, imports, providers, graph)
            graph["b.ko"].add("a.ko")
            (path / "modules.dep").write_text("a.ko:\nb.ko: a.ko\n")
            self.assertEqual(M5["check_boot"](path, imports, providers, graph),
                             {"modules.load": 1, "modules.load.recovery": 2})
