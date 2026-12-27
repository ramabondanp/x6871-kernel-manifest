# SPDX-License-Identifier: GPL-2.0-only
"""Scheduler checks for the X6871 Single Boot candidate."""
import runpy
import unittest
from pathlib import Path
from unittest.mock import patch

PROFILE = Path(__file__).resolve().parents[2] / "profiles/7.3"
check = runpy.run_path(str(PROFILE / "tools/audit/verify-m5.py"))["rq_layouts"]
rq = runpy.run_path(str(PROFILE / "tools/audit/check-rq-layout.py"))
fields = rq["CLOCKS"]


def dump(mult=4168):
    entries = ['DW_TAG_structure_type\nDW_AT_name ("rq")\nDW_AT_byte_size (5312)']
    for i, name in enumerate(fields):
        offset = mult if name == "clock_task_mult" else 4160 + 8 * i
        entries.append(f'DW_TAG_member\nDW_AT_name ("{name}")\nDW_AT_data_member_location ({offset})')
    return "\n\n".join(entries)


class RunqueueTest(unittest.TestCase):
    def run_check(self, *outputs):
        imports = {name: (set(), {"runqueues": 1}) for name in ("scheduler.ko", "protected.ko")}
        imports["other.ko"] = (set(), {})
        with patch("subprocess.check_output", side_effect=outputs):
            return check(Path("lab"), Path("work"), Path("stage"), imports, {"protected.ko"})

    def test_match(self):
        result = self.run_check(dump(), "Build ID: abc", "Build ID: abc", dump())
        self.assertEqual(result["consumers"], ["scheduler.ko"])

    def test_reject_other_build(self):
        with self.assertRaisesRegex(ValueError, "Build ID berbeda"):
            self.run_check(dump(), "Build ID: abc", "Build ID: xyz")

    def test_reject_missing_or_shifted_clock(self):
        for body in (dump(4176), ""):
            with self.subTest(body=body), self.assertRaisesRegex(ValueError, "Layout rq"):
                self.run_check(dump(), "Build ID: abc", "Build ID: abc", body)


class SchedulerDiagnostic(unittest.TestCase):
    field = 'DW_TAG_member\n DW_AT_name ("clock")\n DW_AT_data_member_location (0x1050)'

    def test_duplicate_layout(self):
        self.assertEqual(rq["layout"](self.field + "\n\n" + self.field), {"clock": 0x1050})
        with self.assertRaises(ValueError):
            rq["layout"](self.field + "\n\n" + self.field.replace("1050", "1058"))

    def test_kernel_and_module_objects(self):
        with patch("subprocess.check_output", return_value=dump()) as run:
            rq["check"](Path("lab"), "llvm-dwarfdump")
        obj = Path("lab/modules/obj")
        self.assertEqual([call.args[0][-1] for call in run.call_args_list],
                         [Path("lab/kernel/kernel/sched/core.o"), obj / "scheduler/scheduler.o",
                          obj / "cpufreq_sugov_ext/cpufreq_sugov_ext.o",
                          obj / "mtk_core_ctl/mtk_core_ctl.o"])

    def test_reject_changed_oot_layout(self):
        with patch("subprocess.check_output", side_effect=[dump(), dump(4176)]):
            with self.assertRaisesRegex(ValueError, "scheduler.o"):
                rq["check"](Path("lab"), "llvm-dwarfdump")
