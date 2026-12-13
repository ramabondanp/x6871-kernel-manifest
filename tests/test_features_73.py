# SPDX-License-Identifier: GPL-2.0-only
import runpy
import unittest
from pathlib import Path

PROFILE = Path(__file__).resolve().parents[1] / "experiment/7.3"
inventory = runpy.run_path(str(PROFILE / "verify-feature-parity.py"))["inventory"]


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
    parse = staticmethod(runpy.run_path(str(PROFILE / "check-rq-layout.py"))["layout"])
    field = 'DW_TAG_member\n DW_AT_name ("clock")\n DW_AT_data_member_location (0x1050)'

    def test_duplicate_layout(self):
        self.assertEqual(self.parse(self.field + "\n\n" + self.field), {"clock": 0x1050})

    def test_inconsistent_layout(self):
        with self.assertRaises(ValueError):
            self.parse(self.field + "\n\n" + self.field.replace("1050", "1058"))
