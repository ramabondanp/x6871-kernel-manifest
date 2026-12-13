# SPDX-License-Identifier: GPL-2.0-only
"""Regression tests for the 7.3 full module audit."""
from graphlib import CycleError
from pathlib import Path
import runpy
import unittest

AUDIT = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                           "experiment/7.3/verify-full.py"))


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
