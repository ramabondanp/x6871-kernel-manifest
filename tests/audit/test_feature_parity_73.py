# SPDX-License-Identifier: GPL-2.0-only
import runpy
import unittest
from pathlib import Path

PROFILE = Path(__file__).resolve().parents[2] / "experiment/7.3"
inventory = runpy.run_path(str(PROFILE / "tools/checks/verify-feature-parity.py"))["inventory"]


class InventoryTest(unittest.TestCase):
    def test_historical(self):
        items = inventory("", set())
        self.assertEqual(len(items), 17)
        shared = items["__tracepoint_android_vh_binder_set_priority"]
        self.assertEqual(shared["reference"], "task_turbo,vip_engine")
        self.assertFalse(shared["minimal"])

    def test_active(self):
        key = "__tracepoint_android_rvh_find_new_ilb"
        imports = f"a.o: U {key}\nb.o: U {key}\nb.o: U __sched_proxy_exec"
        items = inventory(imports, {key})
        self.assertEqual(items[key]["minimal"], ["a.o", "b.o"])
        self.assertTrue(items[key]["stock_export"])
        self.assertFalse(items["__sched_proxy_exec"]["stock_export"])


class LayoutTest(unittest.TestCase):
    parse = staticmethod(runpy.run_path(str(PROFILE / "tools/abi/check-rq-layout.py"))["layout"])
    field = 'DW_TAG_member\n DW_AT_name ("clock")\n DW_AT_data_member_location (0x1050)'

    def test_duplicate_layout(self):
        self.assertEqual(self.parse(self.field + "\n\n" + self.field), {"clock": 0x1050})

    def test_inconsistent_layout(self):
        with self.assertRaises(ValueError):
            self.parse(self.field + "\n\n" + self.field.replace("1050", "1058"))


class FullParityTest(unittest.TestCase):
    features = runpy.run_path(str(PROFILE / "tools/checks/verify-feature-parity.py"))

    def setUp(self):
        self.old = inventory("a.o: U __tracepoint_android_vh_scheduler_tick", set())
        self.edges = {("__tracepoint_android_vh_scheduler_tick", "a")}
        for name, row in inventory("", set()).items():
            if name == "__tracepoint_android_vh_binder_transaction_init":
                continue
            for owner in row["reference"].split(","):
                self.edges.add((self.features["replacement"](name), owner))

    def compare(self, missing=None):
        imports = "\n".join(f"{owner}.ko: U {name}" for name, owner in self.edges)
        exports = {name: "vmlinux" for name, _ in self.edges if name != missing}
        return self.features["compare"](self.old, imports, exports)

    def test_rust_binder(self):
        result = self.compare()
        self.assertEqual(result["errors"], [])
        self.assertEqual(len(result["required"]), 18)
        for name in ("pending", "alloc"):
            self.assertIn(("__tracepoint_android_vh_rust_binder_" + name, "hiber"), self.edges)

    def test_shared_hook_requires_both_consumers(self):
        self.edges.remove(("__tracepoint_android_vh_rust_binder_inherit_priority", "vip_engine"))
        self.assertIn("vip_engine", self.compare()["errors"][0])

    def test_legacy_priority_registration_rejected(self):
        for suffix in ("set_priority", "restore_priority", "transaction_init"):
            with self.subTest(suffix=suffix):
                edge = ("__tracepoint_android_vh_rust_binder_" + suffix, "task_turbo")
                self.edges.add(edge)
                self.assertTrue(self.compare()["errors"])
                self.edges.remove(edge)

    def test_missing_key_export(self):
        self.assertIn("__sched_proxy_exec", self.compare("__sched_proxy_exec")["errors"][0])

    def test_lost_minimal_consumer(self):
        self.edges.remove(("__tracepoint_android_vh_scheduler_tick", "a"))
        self.assertTrue(self.compare()["errors"])

    def test_restricted_hook_limit(self):
        self.edges.add(("__tracepoint_android_rvh_set_user_nice", "b"))
        self.edges.add(("__tracepoint_android_rvh_set_user_nice", "c"))
        self.assertTrue(self.compare()["errors"])
