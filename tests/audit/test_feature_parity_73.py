# SPDX-License-Identifier: GPL-2.0-only
import runpy
import unittest
from pathlib import Path

PROFILE = Path(__file__).resolve().parents[2] / "experiment/7.3"
inventory = runpy.run_path(str(PROFILE / "tools/audit/verify-feature-parity.py"))["inventory"]


class InventoryTest(unittest.TestCase):
    def test_historical(self):
        items = inventory("", set())
        self.assertEqual(len(items), 17)
        shared = items["__tracepoint_android_vh_binder_set_priority"]
        self.assertEqual(shared["reference"], "task_turbo,vip_engine")
        self.assertFalse(shared["minimal"])

    def test_active(self):
        key = "__tracepoint_android_rvh_find_new_ilb"
        imports = f"a.o: U {key}\nb.o: U {key}\nb.o: U task_is_blocked"
        items = inventory(imports, {key})
        self.assertEqual(items[key]["minimal"], ["a.o", "b.o"])
        self.assertTrue(items[key]["stock_export"])
        self.assertFalse(items["task_is_blocked"]["stock_export"])


class LayoutTest(unittest.TestCase):
    parse = staticmethod(runpy.run_path(str(PROFILE / "tools/audit/check-rq-layout.py"))["layout"])
    field = 'DW_TAG_member\n DW_AT_name ("clock")\n DW_AT_data_member_location (0x1050)'

    def test_duplicate_layout(self):
        self.assertEqual(self.parse(self.field + "\n\n" + self.field), {"clock": 0x1050})

    def test_inconsistent_layout(self):
        with self.assertRaises(ValueError):
            self.parse(self.field + "\n\n" + self.field.replace("1050", "1058"))


class FullParityTest(unittest.TestCase):
    features = runpy.run_path(str(PROFILE / "tools/audit/verify-feature-parity.py"))
    binder = "__tracepoint_android_vh_rust_binder_"
    consumers = {
        "task_turbo": ("inherit_priority", "release_priority"),
        "vip_engine": ("inherit_priority", "release_priority"),
        "hiber": ("alloc", "pending", "trans", "reply"),
    }

    def setUp(self):
        self.old = inventory("a.o: U __tracepoint_android_vh_scheduler_tick", set())
        # Model the module imports independently of the verifier's replacement map.
        self.required = {(name, owner) for name, row in inventory("", set()).items()
                         if not name.startswith("__tracepoint_android_vh_binder_")
                         for owner in row["reference"].split(",")}
        self.required.update((self.binder + hook, owner)
                             for owner, hooks in self.consumers.items() for hook in hooks)
        self.edges = self.required | {("__tracepoint_android_vh_scheduler_tick", "a")}

    def compare(self, missing=None, *, edges=None):
        if edges is None:
            edges = self.edges
        imports = "\n".join(f"{owner}.ko: U {name}" for name, owner in edges)
        exports = {name: "vmlinux" for name, _ in edges if name != missing}
        return self.features["compare"](self.old, imports, exports)

    def test_rust_binder(self):
        result = self.compare()
        self.assertEqual(result["errors"], [])
        self.assertEqual(len(result["required"]), 18)
        self.assertEqual(set(result["required"]), self.required)

    def test_binder_replacements_preserve_direction(self):
        for old, new in (("set_priority", "inherit_priority"),
                         ("restore_priority", "release_priority"),
                         ("alloc_new_buf_locked", "alloc"), ("preset", "pending"),
                         ("trans", "trans"), ("reply", "reply")):
            with self.subTest(old=old):
                symbol = "__tracepoint_android_vh_binder_" + old
                self.assertEqual(self.features["replacement"](symbol), self.binder + new)

    def test_each_binder_consumer_is_required(self):
        for owner, hooks in self.consumers.items():
            for hook in hooks:
                with self.subTest(owner=owner, hook=hook):
                    name = self.binder + hook
                    result = self.compare(edges=self.edges - {(name, owner)})
                    self.assertEqual(result["errors"], [f"{owner} tidak mengimpor {name}"])

    def test_legacy_priority_registration_rejected(self):
        for owner in ("task_turbo", "vip_engine"):
            for suffix in ("set_priority", "restore_priority", "transaction_init"):
                with self.subTest(owner=owner, suffix=suffix):
                    name = self.binder + suffix
                    result = self.compare(edges=self.edges | {(name, owner)})
                    self.assertEqual(result["errors"], [f"{owner} masih mengimpor {name}"])

    def test_legacy_c_binder_hook_rejected(self):
        for name, row in inventory("", set()).items():
            if not name.startswith("__tracepoint_android_vh_binder_"):
                continue
            for owner in row["reference"].split(","):
                with self.subTest(owner=owner, name=name):
                    result = self.compare(edges=self.edges | {(name, owner)})
                    self.assertEqual(result["errors"], [f"{owner} masih mengimpor {name}"])

    def test_missing_key_export(self):
        self.assertIn("task_is_blocked", self.compare("task_is_blocked")["errors"][0])

    def test_task_turbo_uses_cgroup_attach_tracepoint(self):
        lookup = ("for_each_kernel_tracepoint", "task_turbo")
        self.assertIn(lookup, self.required)
        self.assertNotIn(("__tracepoint_android_vh_cgroup_set_task", "task_turbo"), self.required)
        result = self.compare(edges=self.edges - {lookup})
        self.assertEqual(result["errors"], ["task_turbo tidak mengimpor for_each_kernel_tracepoint"])

    def test_lost_minimal_consumer(self):
        self.edges.remove(("__tracepoint_android_vh_scheduler_tick", "a"))
        self.assertTrue(self.compare()["errors"])

    def test_restricted_hook_limit(self):
        self.edges.add(("__tracepoint_android_rvh_set_user_nice", "b"))
        self.edges.add(("__tracepoint_android_rvh_set_user_nice", "c"))
        self.assertTrue(self.compare()["errors"])
